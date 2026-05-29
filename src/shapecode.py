#!/usr/bin/env python3
"""
shapecode.py — pour source into a shape mask without breaking symbols.

This version uses token flow mode by default: tokens are wrapped through the
silhouette as a continuous stream, rather than trying to solve each mask run
independently.
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path


TOKEN_RE = re.compile(
    r'''
    "(?:\\.|[^"\\])*"        | # double quoted strings
    '(?:\\.|[^'\\])*'        | # single quoted strings / chars
    [A-Za-z_*\-+/<>=!?$%&~:^][A-Za-z0-9_*\-+/<>=!?$%&~:^]* | # symbols
    \d+(?:\.\d+)?            | # numbers
    [^\s]                      # punctuation
    ''',
    re.VERBOSE,
)

LISP_TOKEN_RE = re.compile(
    r'''
    "(?:\\.|[^"\\])*"        | # double quoted strings
    [A-Za-z0-9_*\-+/<>=!?$%&~:^.]+ | # lisp symbols and numbers
    [^\s]                      # punctuation, including quote
    ''',
    re.VERBOSE,
)


@dataclass
class RenderStats:
    tokens_total: int = 0
    next_token_index: int = 0
    used_real_tokens: int = 0
    repeated_tokens: int = 0
    blocked_runs: int = 0
    unplaced_tokens: list[str] | None = None


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def tokenize(source: str, syntax: str = "plain") -> list[str]:
    if syntax == "lisp":
        return LISP_TOKEN_RE.findall(source)

    return TOKEN_RE.findall(source)


def coalesce_tokens(tokens: list[str]) -> list[str]:
    """
    Make source-art tokens less dumb.

    The lexer sees Lisp as "(" "defparameter" "*seed*" ...
    If we flow those raw tokens, tiny mask runs happily consume a lone "(".
    For visual source art, an opener belongs to the token after it, and a
    closer usually belongs to the token before it.

    Example:
        ["(", "defparameter", "*seed*", ")"]
    becomes:
        ["(defparameter", "*seed*)"]
    """
    out: list[str] = []
    pending_prefix = ""

    openers = {"(", "[", "{"}
    closers = {")", "]", "}"}

    for tok in tokens:
        if tok in openers:
            pending_prefix += tok
            continue

        if tok in closers:
            if out:
                out[-1] += tok
            else:
                pending_prefix += tok
            continue

        if pending_prefix:
            tok = pending_prefix + tok
            pending_prefix = ""

        out.append(tok)

    if pending_prefix:
        if out:
            out[-1] += pending_prefix
        else:
            out.append(pending_prefix)

    return out


def is_filled(ch: str, pixel: str | None) -> bool:
    return (ch == pixel) if pixel else (not ch.isspace())


def mask_runs(line: str, pixel: str | None) -> list[tuple[int, int]]:
    runs: list[tuple[int, int]] = []
    start: int | None = None

    for i, ch in enumerate(line):
        filled = is_filled(ch, pixel)

        if filled and start is None:
            start = i
        elif not filled and start is not None:
            runs.append((start, i))
            start = None

    if start is not None:
        runs.append((start, len(line)))

    return runs


def max_mask_run_width(mask: list[str], pixel: str | None) -> int:
    return max(
        (end - start for line in mask for start, end in mask_runs(line, pixel)),
        default=0,
    )


def take_token(tokens: list[str], stats: RenderStats, underflow: str, fill: str) -> tuple[str, bool]:
    """Return (token, is_real_source_token)."""
    if stats.next_token_index < len(tokens):
        tok = tokens[stats.next_token_index]
        stats.next_token_index += 1
        stats.used_real_tokens += 1
        return tok, True

    if underflow == "repeat" and tokens:
        stats.next_token_index = 0
        tok = tokens[stats.next_token_index]
        stats.next_token_index += 1
        stats.repeated_tokens += 1
        return tok, False

    if underflow == "blank":
        return "", False

    if underflow == "error":
        raise RuntimeError("Mask is larger than source.")

    return fill, False


def untake_real_token(stats: RenderStats, before_index: int, before_used: int) -> None:
    stats.next_token_index = before_index
    stats.used_real_tokens = before_used


def token_separator(left: str, right: str, syntax: str) -> str:
    if syntax == "lisp":
        if left in {"(", "'", "`", ",", "#"}:
            return ""
        if right in {")", "]", "}", ","}:
            return ""
        if right in {"(", "[", "{"}:
            return " "

    return " "


def append_token(chunk: str, tok: str, syntax: str) -> str:
    if not chunk:
        return tok

    return chunk + token_separator(chunk[-1], tok, syntax) + tok


def render_token_flow(
    mask: list[str],
    tokens: list[str],
    stats: RenderStats,
    underflow: str,
    fill: str,
    pixel: str | None,
    blocked_run: str,
    syntax: str,
) -> str:
    """
    Flow whole tokens through mask runs.

    Important behavior:
    - A token is never split.
    - If the next real token is too wide for a tiny run, the run is left blank
      or filled with filler, and the token is tried again on the next run.
    - This avoids cat ears producing only '(' and then stalling on defparameter.
    """
    output: list[str] = []
    max_run_width = max_mask_run_width(mask, pixel)
    stats.unplaced_tokens = []

    for line in mask:
        row = [" "] * len(line)

        for start, end in mask_runs(line, pixel):
            width = end - start
            chunk = ""

            while True:
                before_index = stats.next_token_index
                before_used = stats.used_real_tokens
                tok, is_real = take_token(tokens, stats, underflow, fill)

                if tok == "":
                    break

                if is_real and len(tok) > max_run_width:
                    stats.unplaced_tokens.append(tok)
                    continue

                candidate = append_token(chunk, tok, syntax)

                if len(candidate) <= width:
                    chunk = candidate
                    continue

                # The candidate does not fit.
                # If we already have content, put the token back and finish run.
                if chunk:
                    if is_real:
                        untake_real_token(stats, before_index, before_used)
                    break

                # Empty run and token is too large.
                # Put back real source tokens and leave/fill this run.
                if is_real:
                    untake_real_token(stats, before_index, before_used)
                    stats.blocked_runs += 1
                    if blocked_run == "fill":
                        chunk = (fill * ((width // len(fill)) + 1))[:width] if fill else ""
                    break

                # Filler/repeated token too large: clip filler, but never real tokens.
                chunk = tok[:width]
                break

            row[start:start + len(chunk)] = chunk

        output.append("".join(row).rstrip())

    return "\n".join(output) + "\n"


def render_chars(
    mask: list[str],
    source: str,
    underflow: str,
    fill: str,
    pixel: str | None,
) -> str:
    chars = list(source)
    i = 0
    output = []

    for line in mask:
        row = []

        for ch in line:
            if not is_filled(ch, pixel):
                row.append(" ")
                continue

            if i < len(chars):
                row.append(chars[i])
                i += 1
            elif underflow == "repeat" and chars:
                i = 0
                row.append(chars[i])
                i += 1
            elif underflow == "blank":
                row.append(" ")
            elif underflow == "error":
                raise RuntimeError("Mask is larger than source.")
            else:
                row.append(fill[0] if fill else " ")

        output.append("".join(row).rstrip())

    return "\n".join(output) + "\n"


def append_token_block(
    result: str,
    tokens: list[str],
    title: str,
    comment_prefix: str = ";;",
    syntax: str = "plain",
) -> str:
    if not tokens:
        return result

    result += "\n\n"
    result += f"{comment_prefix} --- {title} ---\n"

    line = ""
    for tok in tokens:
        candidate = append_token(line, tok, syntax)

        if len(candidate) > 80:
            result += line + "\n"
            line = tok
        else:
            line = candidate

    if line:
        result += line + "\n"

    return result


def append_overflow(
    result: str,
    leftovers: list[str],
    comment_prefix: str = ";;",
    syntax: str = "plain",
) -> str:
    return append_token_block(result, leftovers, "overflow", comment_prefix, syntax)


def infer_comment_style(source_path: Path) -> str:
    suffix = source_path.suffix.lower()

    if suffix in {".lisp", ".lsp", ".cl", ".el", ".scm", ".rkt"}:
        return "lisp"

    if suffix in {
        ".c",
        ".h",
        ".cc",
        ".cpp",
        ".cxx",
        ".hpp",
        ".java",
        ".js",
        ".ts",
        ".css",
        ".go",
        ".rs",
    }:
        return "c"

    if suffix in {".py", ".sh", ".rb", ".pl", ".r"}:
        return "hash"

    return "hash"


def infer_syntax(source_path: Path) -> str:
    suffix = source_path.suffix.lower()

    if suffix in {".lisp", ".lsp", ".cl", ".el", ".scm", ".rkt"}:
        return "lisp"

    return "plain"


def sanitize_block_comment(
    text: str,
    end_marker: str,
    start_marker: str | None = None,
) -> str:
    if start_marker and len(start_marker) == 2:
        text = text.replace(start_marker, start_marker[0] + " ")
    elif start_marker:
        text = text.replace(start_marker, " ")

    if len(end_marker) == 2:
        return text.replace(end_marker, end_marker[0] + " ")

    return text.replace(end_marker, " ")


def wrap_runnable_art(art: str, source: str, comment_style: str) -> str:
    if comment_style == "auto":
        raise ValueError("comment_style must be resolved before wrapping.")

    source = source if source.endswith("\n") else source + "\n"
    art = art.rstrip("\n")

    if comment_style == "c":
        art = sanitize_block_comment(art, "*/")
        return f"/*\n{art}\n*/\n\n{source}"

    if comment_style == "lisp":
        art = sanitize_block_comment(art, "|#", "#|")
        return f"#|\n{art}\n|#\n\n{source}"

    if comment_style == "semicolon":
        commented = "\n".join(f"; {line}" for line in art.splitlines())
        return f"{commented}\n\n{source}"

    if comment_style == "hash":
        commented = "\n".join(f"# {line}" for line in art.splitlines())
        return f"{commented}\n\n{source}"

    raise ValueError(f"Unknown comment style: {comment_style}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Pour source code into an ASCII mask.")
    parser.add_argument("mask", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--mode", choices=["tokens", "chars"], default="tokens")
    parser.add_argument(
        "--syntax",
        choices=["auto", "plain", "lisp"],
        default="auto",
        help="Token spacing rules. Default: infer from source extension.",
    )
    parser.add_argument("--pixel", help="Only this mask character counts as filled. Default: any non-whitespace.")
    parser.add_argument("--repeat", action="store_true", help="Alias for --underflow repeat.")
    parser.add_argument("--fill", default=";")
    parser.add_argument(
        "--runnable",
        action="store_true",
        help="Emit runnable source by commenting the shaped art and appending the original source unchanged.",
    )
    parser.add_argument(
        "--comment-style",
        choices=["auto", "c", "lisp", "hash", "semicolon"],
        default="auto",
        help="Comment syntax used by --runnable.",
    )
    parser.add_argument(
        "--blocked-run",
        choices=["blank", "fill"],
        default="blank",
        help="What to do when the next token is too large for the current mask run.",
    )
    parser.add_argument(
        "--overflow",
        choices=["truncate", "error", "append"],
        default="truncate",
        help="What to do when source is larger than the mask.",
    )
    parser.add_argument(
        "--underflow",
        choices=["fill", "repeat", "blank", "error"],
        default="fill",
        help="What to do when mask is larger than the source.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Equivalent to --underflow error --overflow error.",
    )

    args = parser.parse_args()

    if args.strict:
        args.underflow = "error"
        args.overflow = "error"

    if args.repeat:
        args.underflow = "repeat"

    mask = read(args.mask).splitlines()
    source = read(args.source)
    syntax = infer_syntax(args.source) if args.syntax == "auto" else args.syntax

    if args.mode == "tokens":
        tokens = tokenize(source, syntax)
        stats = RenderStats(tokens_total=len(tokens))

        result = render_token_flow(
            mask=mask,
            tokens=tokens,
            stats=stats,
            underflow=args.underflow,
            fill=args.fill,
            pixel=args.pixel,
            blocked_run=args.blocked_run,
            syntax=syntax,
        )

        unplaced_tokens = stats.unplaced_tokens or []
        leftovers = tokens[stats.next_token_index:]

        if (unplaced_tokens or leftovers) and args.underflow != "repeat" and not args.runnable:
            if args.overflow == "error":
                raise RuntimeError(
                    "Source does not fit mask. "
                    f"{len(unplaced_tokens)} tokens are too wide and "
                    f"{len(leftovers)} tokens remain."
                )
            if args.overflow == "append":
                result = append_token_block(
                    result,
                    unplaced_tokens,
                    "too wide for mask",
                    syntax=syntax,
                )
                result = append_overflow(result, leftovers, syntax=syntax)

    else:
        result = render_chars(
            mask=mask,
            source=source,
            underflow=args.underflow,
            fill=args.fill,
            pixel=args.pixel,
        )

        capacity = sum(
            1
            for line in mask
            for ch in line
            if is_filled(ch, args.pixel)
        )
        if len(source) > capacity and not args.runnable:
            remaining = len(source) - capacity
            if args.overflow == "error":
                raise RuntimeError(
                    f"Source does not fit mask. {remaining} characters remain."
                )
            if args.overflow == "append":
                result += "\n\n;; --- overflow ---\n"
                result += source[capacity:] + "\n"

    if args.runnable:
        comment_style = args.comment_style
        if comment_style == "auto":
            comment_style = infer_comment_style(args.source)

        result = wrap_runnable_art(result, source, comment_style)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result, end="")


if __name__ == "__main__":
    main()

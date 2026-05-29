# ShapeCode

Turn source code into ASCII art.

ShapeCode takes two inputs:

1. A source file
2. A shape mask

It then flows the source text into the shape and emits ASCII source art.

The goal is to create code that visually resembles cats, skulls, satellites, lambda symbols, ghosts, or any other silhouette while preserving as much of the original source text as possible.

Inspired by:

* IOCCC
* ANSI art
* NFO files
* Lisp source aesthetics
* Code golf
* Hacker zines

## Example

Input source:

```lisp
(defun hello ()
  (format t "Hello, world!"))
```

Input mask:

```text
    XX      XX
   XXXX    XXXX
  XXXXXXXXXXXXXX
 XXXXXXXXXXXXXXXX
  XXXXXXXXXXXXXX
    XXXXXXXX
```

Output:

```text
    (d      ef
   unhe    llo(
  ))(formatt"Hel
 loworld!"));;;;
    ;;;;;;;;
```

## Mask Format

Any non-whitespace character is considered a drawable pixel.

Example:

```text
    XX      XX
   XXXX    XXXX
  XXXXXXXXXXXXXX
```

The actual character does not matter.

These are equivalent:

```text
    ##      ##
   ####    ####
```

```text
    @@      @@
   @@@@    @@@@
```

## Algorithm

1. Read source as a character stream.
2. Read mask.
3. For every drawable pixel:

   * Consume one source character.
   * Place it into the output.
4. Preserve whitespace from the mask.
5. If source runs out:

   * Pad with spaces.
   * Or optionally repeat.
6. Emit text.

## Modes

### Token mode

Default. Preserves whole tokens. Original whitespace is ignored, and adjacent
tokens placed in the same mask run are separated by one space. Tokens are never
split; if a token is too wide for every run in the mask, `--overflow append`
reports it under `too wide for mask`.

Good for source code.

```bash
python src/shapecode.py masks/cat.txt examples/hello.lisp
```

For the profile-site style output, use the larger cat mask with the Lisp examples
tuned for readable source art:

```bash
python src/shapecode.py masks/cat-wide.txt examples/hello.lisp \
    --mode tokens \
    --repeat \
    --overflow truncate \
    -o output/hello-cat.lisp
```

```bash
python src/shapecode.py masks/cat-wide.txt examples/quine.lisp \
    --mode tokens \
    --repeat \
    --overflow truncate \
    -o output/quine-cat.lisp
```

These are visual source-art pieces. They are meant to look like silly recursive
Lisp, not to be compiled as-is.
### Character mode

Fills the mask one character at a time.

Good for prose, dense texture, or previewing shapes.

```bash
python src/shapecode.py masks/cat.txt examples/hello.lisp --mode chars
```

### Runnable comment mode

Runnable comment mode is the safest fallback when the output must execute. It
renders the shape as a comment and appends the original source unchanged. This
does not make the shaped region itself executable; it preserves execution while
showing the attempted shape above the real program.

```bash
python src/shapecode.py masks/cat.txt examples/hello.lisp \
    --mode chars \
    --repeat \
    --runnable \
    -o output/cat-runnable.lisp
```

For C-like source files, `--runnable` uses `/* ... */`. For Lisp source files,
it uses `#| ... |#`. Use `--comment-style` to override the automatic choice.


Next feature should be `--preview`, which fills the mask with `█` or `@` before you pour source into it.

# Examples

Generate all example source-art outputs:

```bash
mkdir -p output
```

## Cat

Recursive hello-loop shaped into a cat.

```bash
python src/shapecode.py masks/cat.txt examples/hello.lisp \
    -o output/cat-hello.lisp
```

## Sputnik

Transmission beacon shaped into Sputnik.

```bash
python src/shapecode.py masks/sputnik.txt examples/sputnik.lisp \
    --repeat \
    -o output/sputnik-transmission.lisp
```

## Lambda

Y-combinator shaped into a lowercase lambda.

```bash
python src/shapecode.py masks/lambda.txt examples/yc.lisp \
    --repeat \
    -o output/lambda-yc.lisp
```

## Ghost

Lisp familiar shaped into a ghost.

```bash
python src/shapecode.py masks/ghost.txt examples/familiar.lisp \
    --repeat \
    -o output/ghost-familiar.lisp
```

## CRT

Unix scripture / Bell Labs tribute rendered as a CRT terminal.

```bash
python src/shapecode.py masks/CRT.txt examples/c.c \
    --repeat \
    -o output/crt-unix.c
```

## Character Mode

For dense textures, prose, ANSI experiments, or weird art:

```bash
python src/shapecode.py masks/skull.txt examples/c.c \
    --mode chars \
    --repeat \
    -o output/skull-charmode.c
```

## Preview a Mask

Useful when designing new masks.

```bash
python src/shapecode.py masks/cat.txt examples/hello.lisp \
    --mode chars \
    --fill @ \
    -o output/preview.txt
```

````

Expected repository structure:

```text
.
├── cat.py
├── README.md
├── masks
│   ├── cat.mask
│   ├── ghost.mask
│   ├── lambda.mask
│   ├── sputnik.mask
│   ├── skull.mask
│   └── CRT.mask
├── examples
│   ├── hello.lisp
│   ├── familiar.lisp
│   ├── yc.lisp
│   ├── sputnik.lisp
│   └── c.c
└── output
    ├── cat-hello.lisp
    ├── ghost-familiar.lisp
    ├── lambda-yc.lisp
    ├── sputnik-transmission.lisp
    └── crt-unix.c
````

One thing I'd add immediately before you commit:

```bash
python src/shapecode.py masks/cat.txt examples/hello.lisp \
    --repeat \
    --fill ";" \
    -o output/cat-hello.lisp
```

Make `--repeat` the default.

Almost every mask is larger than the source, and repeated symbols actually make the result look *more* intentional. The source becomes texture instead of running out halfway through the cat's face. That feels very much in the spirit of old ANSI art and source-code art.

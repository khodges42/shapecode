#include <stdio.h>

int main(void) {
    const char *verses[] = {
        "In the beginning there was ed.",
        "And ed was good.",
        "Then came C.",
        "And C was portable.",
        "Then came Unix.",
        "And Unix spread.",
        "Long live Dennis Ritchie.",
        "Long live Ken Thompson."
    };

    for (size_t i = 0; i < sizeof(verses)/sizeof(verses[0]); ++i)
        puts(verses[i]);

    return 0;
}
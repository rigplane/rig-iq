/* Only for a bare GCC without target libc headers. ch32fun supplies the code. */
#ifndef RIGIQ_FREESTANDING_STDIO_H
#define RIGIQ_FREESTANDING_STDIO_H
#include <stddef.h>
int printf(const char *, ...);
int snprintf(char *, size_t, const char *, ...);
int putchar(int);
#endif

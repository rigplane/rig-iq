/* Only for a bare GCC without target libc headers. ch32fun supplies the code. */
#ifndef RIGIQ_FREESTANDING_STRING_H
#define RIGIQ_FREESTANDING_STRING_H
#include <stddef.h>
void *memcpy(void *, const void *, size_t);
void *memset(void *, int, size_t);
void *memmove(void *, const void *, size_t);
int memcmp(const void *, const void *, size_t);
size_t strlen(const char *);
void *memchr(const void *, int, size_t);
#endif

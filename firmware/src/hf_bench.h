/* Switch HF bench only. All foreground USB state transitions run with
 * interrupts masked. The sticky trip survives a complete reset/resume cycle. */
#ifndef RIGIQ_HF_BENCH_H
#define RIGIQ_HF_BENCH_H
#include <stdint.h>
#include <stdbool.h>
#include "rigiq_logic.h"

#define HF_CLOCK_HZ 48000000u
#define HF_CYCLES (HF_CLOCK_HZ / RIGIQ_TICK_HZ)
typedef struct {
    uint32_t boundary;
    uint16_t ticks;
} hf_clock_t;

/* Poll more often than one low-word rollover. Preserve the fractional tick. */
static inline uint16_t hf_time(hf_clock_t *c, uint32_t count)
{
    uint32_t elapsed = (count - c->boundary) / HF_CYCLES;
    c->boundary += elapsed * HF_CYCLES;
    c->ticks += elapsed;
    return c->ticks;
}

void hf_isolate(void);
void hf_usb_irq(bool entering);
bool hf_usb_begin(void);
void hf_usb_ready(void);
bool hf_usb_fresh(void);

#endif

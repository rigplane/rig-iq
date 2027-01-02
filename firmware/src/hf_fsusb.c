/* Adapter for the pinned ch32fun fsusb.c. Its two profiling calls bracket
 * the original interrupt body. Use them as entry/exit hooks, without a GPIO
 * or a second interrupt prologue. Keep these macros local to this unit. */
#include "fsusb.h"
#include "hf_bench.h"
#undef FUSB_IO_PROFILE
#define FUSB_IO_PROFILE 1
/* DEBUG_PIN is PB12 on X035. Never drive the CLR_FB input at setup. */
#undef funPinMode
#define funPinMode(pin, mode) ((void)0)
#undef funDigitalWrite
#define funDigitalWrite(pin, level) hf_usb_irq((level) != 0)

/* No split 64-bit read in the suspend ISR, even at CNTL rollover. */
static void hf_delay_us(uint32_t us)
{
    uint32_t start = funSysTick32();
    while ((uint32_t)(funSysTick32() - start) < us * (HF_CLOCK_HZ / 1000000u)) { }
}
#undef Delay_Us
#define Delay_Us(us) hf_delay_us(us)
#include "fsusb.c"

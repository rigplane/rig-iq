/* Switch HF RC1-E bench. U201 CH32X035F7P6. Use terminated bench ports. */
#include "ch32fun.h"
#include "hal.h"
#include "hf_bench.h"
#include "rc1c.h"
#include "usb_cdc.h"
#include <string.h>

#define ARM  (1u << 3)  /* PA3, pad 9 */
#define GAIN (1u << 7)  /* PA7, pad 13 */
#define BIAS (1u << 1)  /* PB1, pad 14 */

static void init_requests(void)
{
    RCC->APB2PCENR |= RCC_APB2Periph_GPIOA | RCC_APB2Periph_GPIOB | RCC_AFIOEN;
    GPIOA->BCR = ARM | GAIN;
    GPIOB->BCR = BIAS;
    hal_outputs_init_low(); /* PA1, PA2 */
    GPIOA->CFGLR = (GPIOA->CFGLR & ~((15u << 12) | (15u << 28))) |
                   ((uint32_t)GPIO_CFGLR_OUT_2Mhz_PP << 12) |
                   ((uint32_t)GPIO_CFGLR_OUT_2Mhz_PP << 28);
    GPIOB->CFGLR = (GPIOB->CFGLR & ~(15u << 4)) | (GPIO_CFGLR_OUT_2Mhz_PP << 4);
    hal_inputs_init(); /* PA0 floating, no pull-up through R707 */

    /* RC1-E monitor taps are passive. PC14/15 stay in GPIO mode.
     * Hold USBPD in reset with its clock off, even on warm handover.
     * PC16/17 use a different USB FS peripheral. CH32X035RM 3.4.9. */
    RCC->AHBRSTR |= RCC_USBPDRST;
    RCC->AHBPCENR &= ~RCC_USBPD;
    AFIO->CTLR &= ~AFIO_CTLR_USBPD_IN_HVT;
    GPIOA->CFGLR = (GPIOA->CFGLR & ~(15u << 24)) | (GPIO_CFGLR_IN_FLOAT << 24);
    GPIOB->CFGHR = (GPIOB->CFGHR & ~(15u << 16)) | (GPIO_CFGLR_IN_FLOAT << 16);
    GPIOC->CFGHR = (GPIOC->CFGHR & ~(255u << 24))
                 | (GPIO_CFGLR_IN_FLOAT << 24) | ((uint32_t)GPIO_CFGLR_IN_FLOAT << 28);

    /* Poll EXTI pending bits. Leave the corresponding PFIC vectors masked. */
    AFIO->EXTICR1 = (AFIO->EXTICR1 & ~(AFIO_EXTICR1_EXTI0 | AFIO_EXTICR1_EXTI6
                      | AFIO_EXTICR1_EXTI12 | AFIO_EXTICR1_EXTI14 | AFIO_EXTICR1_EXTI15))
                   | AFIO_EXTICR1_EXTI12_PB | AFIO_EXTICR1_EXTI14_PC | AFIO_EXTICR1_EXTI15_PC;
    EXTI->RTENR &= ~RC1_ALL;
    EXTI->FTENR |= RC1_ALL;
    EXTI->INTFR = RC1_ALL;
    EXTI->INTENR |= RC1_ALL;
}

/* Recheck after USB configuration and on every pass. A failed readback
 * must not be interpreted as valid permission from the RF monitors. */
static bool monitor_gpio_valid(void)
{
    _Static_assert(RC1_HOLD == (1u << 14) && RC1_RF == (1u << 15), "PC14/15");
    return (RCC->AHBRSTR & RCC_USBPDRST) && !(RCC->AHBPCENR & RCC_USBPD)
        && !(AFIO->CTLR & AFIO_CTLR_USBPD_IN_HVT)
        && (GPIOC->CFGHR >> 24) == 0x44u;
}

static uint16_t sample_inputs(void)
{
    uint16_t pins = GPIOA->INDR & (RC1_CMP | RC1_SEND);
    pins |= GPIOB->INDR & RC1_CLR;
    pins |= GPIOC->INDR & (RC1_HOLD | RC1_RF);
    return pins;
}

static uint16_t falling_edges(void)
{
    uint16_t edges = EXTI->INTFR & RC1_ALL;
    if (edges) EXTI->INTFR = edges;
    return edges;
}

/* Called directly at the USB interrupt boundary, before the suspend delay. */
void hf_isolate(void)
{
    hal_write_sel(RIGIQ_SEL_NONE);
    GPIOB->BCR = BIAS;
    GPIOA->BCR = ARM | GAIN;
}

static void apply(const rc1_t *s)
{
    /* On a trip, zero CTL first, then remove bias before both relay requests. */
    if (s->sel == RIGIQ_SEL_NONE) hal_write_sel(RIGIQ_SEL_NONE);
    if (!s->bias) GPIOB->BCR = BIAS;
    uint32_t set = (s->arm ? ARM : 0u) | (s->gain ? GAIN : 0u);
    GPIOA->BSHR = set | (((ARM | GAIN) & ~set) << 16);
    if (s->bias) GPIOB->BSHR = BIAS;
    if (s->sel != RIGIQ_SEL_NONE) hal_write_sel(s->sel);
}

/* Latest PA4 code, or -1 until a conversion completes or on timeout. */
static int adc_poll(uint16_t now)
{
    static uint16_t start;
    static bool busy;
    static int sample = -1;
    uint16_t raw;
    if (busy && hal_adc_read(&raw)) {
        sample = raw;
        busy = false;
    } else if (busy && (uint16_t)(now - start) >= 4u) {
        sample = -1;
        busy = false;
    } else if (!busy && (uint16_t)(now - start) >= 2u) {
        start = now;
        hal_adc_start();
        busy = true;
    }
    return sample;
}

int main(void)
{
    SystemInit();
    init_requests();
    hal_adc_init();
    usb_cdc_init();
    /* Keep SystemInit's free-running SysTick. USB uses the same counter. */
    _Static_assert(FUNCONF_SYSTEM_CORE_CLOCK == HF_CLOCK_HZ, "check HF clock");
    hf_clock_t clock = {funSysTick32(), 0};
    hal_iwdg_start();

    rc1_t s;
    rc1_init(&s, 0, hal_cfg_rx_ant());
    static rc1_parser_t parser;
    bool report = true;
    uint16_t last = 0;
    for (;;) {
        /* Single consumer. Mask only the byte/state/GPIO transaction, never
         * ADC, formatting, delay or a wait for the host. */
        __disable_irq();
        __asm__ volatile("" ::: "memory");
        bool online = hf_usb_begin() && monitor_gpio_valid();
        rc1_phase_t before = s.phase;
        bool tx_before = s.swtx;
        uint8_t byte;
        rc1_command_t cmd = CMD_NONE;
        if (online && usb_cdc_read(&byte, 1))
            cmd = rc1_feed(&parser, byte, hf_usb_fresh() && s.phase == C_READY);

        uint16_t now = hf_time(&clock, funSysTick32());
        uint16_t pins = sample_inputs();
        const char *reply = rc1_step(&s, now, online, pins, falling_edges(), cmd);
        if (s.phase == C_READY && before != C_READY) hf_usb_ready();

        /* Check again immediately before committing. Reject a stale monitor sample.
         * A SEND edge during the manual test restarts the affected debounce. */
        uint16_t latest = sample_inputs();
        uint16_t changed = pins ^ latest;
        uint16_t edges = falling_edges();
        /* A normal release between samples is safe to observe on the next
         * pass while both CTL and BIAS remain off. Never mask a falling edge. */
        if (before == C_RISE && s.phase == C_RISE && (latest & RC1_CMP))
            changed &= ~RC1_CMP;
        if (s.phase == C_SHUNT && (latest & RC1_HOLD))
            changed &= ~RC1_HOLD;
        if (s.phase >= C_CLOSE && s.phase <= C_OPENED && ((changed | edges) & RC1_SEND)) {
            s.phase = s.phase >= C_OPEN ? C_OPEN : C_CLOSE;
            s.since = now;
            changed &= ~RC1_SEND;
            edges &= ~RC1_SEND;
        }
        if (!online || !usb_cdc_configured() || changed || edges) {
            if (online) {
                s.swtx |= tx_before;
                rc1_step(&s, now, false, 0, 0, CMD_NONE);
            }
            parser.len = 0;
            parser.discard = parser.arm_allowed = false;
            report = true;
            reply = NULL;
            online = false;
            hf_isolate();
        } else {
            if (s.phase != C_READY) parser.arm_allowed = false;
            apply(&s);
        }
        __asm__ volatile("" ::: "memory");
        __enable_irq();
        int sample = adc_poll(now);
        if (reply) (void)usb_cdc_write(reply, strlen(reply));
        if (cmd == CMD_GET || before != s.phase || (uint16_t)(now - last) >= RIGIQ_TICK_HZ)
            report = true;
        if (online && report) {
            char line[RC1_STATUS_MAX];
            size_t n = rc1_status(line, &s, pins, sample);
            if (usb_cdc_write(line, n)) {
                report = false;
                last = now;
            }
        }
        __disable_irq();
        __asm__ volatile("" ::: "memory");
        if (online && usb_cdc_configured()) usb_cdc_poll();
        __asm__ volatile("" ::: "memory");
        __enable_irq();
        hal_iwdg_feed();
    }
}

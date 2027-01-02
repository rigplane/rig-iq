/* Switch HF RC1-C only. U201 CH32X035F7P6. Use terminated bench ports. */
#include "ch32fun.h"
#include "hal.h"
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

    /* Poll the pending flag as well as the pin. Leave EXTI7_0 masked at
     * the interrupt controller so the main loop owns every GPIO write. */
    AFIO->EXTICR1 &= ~AFIO_EXTICR1_EXTI0;
    EXTI->RTENR &= ~EXTI_RTENR_TR0;
    EXTI->FTENR |= EXTI_FTENR_TR0;
    EXTI->INTFR = EXTI_INTF_INTF0;
    EXTI->INTENR |= EXTI_INTENR_MR0;
}

static bool falling_edge(void)
{
    if (!(EXTI->INTFR & EXTI_INTF_INTF0)) return false;
    EXTI->INTFR = EXTI_INTF_INTF0;
    return true;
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
    hal_tick_start();
    hal_iwdg_start();

    rc1_t s;
    rc1_init(&s, hal_tick(), hal_cfg_rx_ant());
    static rc1_parser_t parser;
    bool report = true;
    uint16_t last = hal_tick();
    for (;;) {
        bool online = usb_cdc_configured();
        rc1_phase_t before = s.phase;
        if (!online) {
            parser.len = 0;
            parser.discard = parser.arm_allowed = false;
            report = true;
        }
        /* Bound work between samples. No command batch can hide TX 1. */
        uint8_t byte;
        rc1_command_t cmd = CMD_NONE;
        if (online && usb_cdc_read(&byte, 1))
            cmd = rc1_feed(&parser, byte, s.phase == C_READY);

        uint16_t now = hal_tick();
        bool high = !hal_tx_active(); /* combined CMP_N, includes disarm */
        bool fell = falling_edge();
        const char *reply = rc1_step(&s, now, online, high, fell, cmd);
        if (s.phase != C_READY) parser.arm_allowed = false;
        apply(&s);
        int sample = adc_poll(now);
        if (reply) (void)usb_cdc_write(reply, strlen(reply));
        if (cmd == CMD_GET || before != s.phase || (uint16_t)(now - last) >= RIGIQ_TICK_HZ)
            report = true;
        if (online && report) {
            char line[RC1_STATUS_MAX];
            size_t n = rc1_status(line, &s, high, sample);
            if (usb_cdc_write(line, n)) {
                report = false;
                last = now;
            }
        }
        usb_cdc_poll();
        hal_iwdg_feed();
    }
}

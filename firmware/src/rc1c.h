/* rig-iq Switch HF RC1-C bench controller. No contact or direct rail inputs. */
#ifndef RIGIQ_RC1C_H
#define RIGIQ_RC1C_H

#include <stddef.h>
#include "rigiq_logic.h"

/* [EST] Trial minimum waits. Add a tick to cover a transition just before
 * the tick edge. Measure the contacts, hold circuit and bias on hardware. */
#define RC1_WAIT(ms) (RIGIQ_MS_TO_TICKS(ms) + 1u)
#define RC1_LOW     RC1_WAIT(350)
#define RC1_RISE    RC1_WAIT(5)
#define RC1_SHUNT   RC1_WAIT(50)
#define RC1_MUTE    RC1_WAIT(2)
#define RC1_DRAIN   RC1_WAIT(10)
#define RC1_CONTACT RC1_WAIT(30)
#define RC1_BIAS    RC1_WAIT(20)

typedef enum {
    C_LOW, C_READY, C_RISE, C_SHUNT, C_RX, C_MUTE, C_DRAIN, C_CONTACT, C_BIAS, C_SOURCE
} rc1_phase_t;

typedef enum {
    CMD_NONE, CMD_BAD, CMD_VER, CMD_GET, CMD_ARM, CMD_DISARM, CMD_TX, CMD_CLEAR_TX,
    CMD_GAIN, CMD_BYPASS, CMD_TAP, CMD_RXANT
} rc1_command_t;

typedef struct {
    rc1_phase_t phase;
    uint16_t since;
    rigiq_sel_t source, sel; /* preference and current CTL request */
    bool arm, gain, bias;   /* commanded GPIO levels */
    bool want_gain, swtx;
} rc1_t;

typedef struct {
    char line[16];
    unsigned len;
    bool discard, arm_allowed;
} rc1_parser_t;

void rc1_init(rc1_t *s, uint16_t now, bool rx_ant);
rc1_command_t rc1_feed(rc1_parser_t *p, uint8_t ch, bool ready);
/* Call every pass, including with CMD_NONE. Returns a reply or NULL.
 * Apply the new outputs before sending any reply. GET uses rc1_status. */
const char *rc1_step(rc1_t *s, uint16_t now, bool online, bool cmp_high, bool fell,
                     rc1_command_t cmd);
#define RC1_STATUS_MAX 144
size_t rc1_status(char line[RC1_STATUS_MAX], const rc1_t *s, bool cmp_high, int raw);

#endif

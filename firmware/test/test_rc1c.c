#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "rc1c.h"

static void off(const rc1_t *s)
{
    assert(s->phase == C_LOW || s->phase == C_READY);
    assert(!s->arm && !s->gain && !s->want_gain && !s->bias && s->sel == RIGIQ_SEL_NONE);
}

static const char *step(rc1_t *s, unsigned t, bool high, rc1_command_t c)
{
    return rc1_step(s, (uint16_t)t, true, high, false, c);
}

static void check_trips(rc1_t start)
{
    unsigned t = start.since;
    assert(start.arm);
    for (int trip = 0; trip < 5; ++trip) {
        rc1_t s = start;
        switch (trip) {
        case 0: /* PA0 low, including timeout with no initial rising response */
            step(&s, t + RC1_RISE, false, CMD_ARM);
            break;
        case 1: /* pulse already ended at sample */
            rc1_step(&s, t, true, true, true, CMD_GAIN);
            break;
        case 2:
            rc1_step(&s, t, false, true, false, CMD_ARM);
            break;
        case 3:
            step(&s, t, true, CMD_DISARM);
            break;
        case 4:
            step(&s, t, true, CMD_TX);
            assert(s.swtx);
            step(&s, t, true, CMD_CLEAR_TX);
            break;
        }
        off(&s);
        t = s.since;
        step(&s, t + RC1_LOW - 1, false, CMD_ARM);
        off(&s);
        step(&s, t + RC1_LOW, false, CMD_NONE);
        assert(s.phase == C_READY);
        step(&s, t + 2000, false, CMD_GAIN);
        off(&s);
        step(&s, t + 2001, true, CMD_ARM); /* stuck-high PA0 */
        off(&s);
        step(&s, t + 2001 + RC1_LOW, false, CMD_NONE);
        off(&s);
        step(&s, t + 2002 + RC1_LOW, false, CMD_ARM);
        assert(s.phase == C_RISE && s.arm && !s.gain && !s.bias);
        t = start.since;
    }
}

static void wait_phase(rc1_t *s, unsigned ticks, rc1_phase_t next)
{
    unsigned t = s->since;
    rc1_t before = *s;
    check_trips(before);
    step(s, t + ticks - 1, true, CMD_NONE);
    assert(s->phase == before.phase && s->gain == before.gain && s->bias == before.bias);
    assert(s->sel == RIGIQ_SEL_NONE);
    step(s, t + ticks, true, CMD_NONE);
    assert(s->phase == next);
    assert(s->sel == (next == C_RX ? s->source : RIGIQ_SEL_NONE));
}

static void sequence(unsigned t, bool ant)
{
    rc1_t s;
    rc1_init(&s, t, ant);
    off(&s);
    assert(s.source == (ant ? RIGIQ_SEL_RXANT : RIGIQ_SEL_TAP));
    assert(!strcmp(step(&s, t, false, CMD_ARM), "ERR inhibit\n"));
    step(&s, t + RC1_LOW - 1, false, CMD_NONE);
    assert(s.phase == C_LOW);
    t += RC1_LOW;
    step(&s, t, false, CMD_NONE);
    assert(s.phase == C_READY);
    step(&s, t, false, CMD_ARM);
    check_trips(s);
    assert(s.phase == C_RISE && s.arm && s.sel == RIGIQ_SEL_NONE);
    assert(!strcmp(step(&s, t, false, CMD_ARM), "ERR inhibit\n"));
    step(&s, t + 1, true, CMD_GAIN);
    assert(s.phase == C_SHUNT && !s.gain && !s.bias && !s.want_gain);
    wait_phase(&s, RC1_SHUNT, C_RX);
    check_trips(s);
    step(&s, s.since, true, CMD_GAIN);
    assert(s.phase == C_MUTE && !s.gain && !s.bias && s.sel == RIGIQ_SEL_NONE);
    wait_phase(&s, RC1_MUTE, C_DRAIN);
    assert(!s.gain && !s.bias);
    wait_phase(&s, RC1_DRAIN, C_CONTACT);
    assert(s.gain && !s.bias);
    assert(!strcmp(step(&s, s.since, true, CMD_BYPASS), "ERR state\n"));
    wait_phase(&s, RC1_CONTACT, C_BIAS);
    assert(s.gain && s.bias);
    wait_phase(&s, RC1_BIAS, C_RX);
    check_trips(s);
    step(&s, s.since, true, CMD_GAIN);
    assert(s.phase == C_RX && s.bias && s.gain);
    step(&s, s.since, true, ant ? CMD_TAP : CMD_RXANT);
    assert(s.phase == C_SOURCE && s.sel == RIGIQ_SEL_NONE && s.bias);
    wait_phase(&s, RC1_MUTE, C_RX);
    assert(s.sel == (ant ? RIGIQ_SEL_TAP : RIGIQ_SEL_RXANT));
    char status[RC1_STATUS_MAX];
    size_t n = rc1_status(status, &s, true, 4095);
    assert(n == strlen(status) && n < sizeof status && status[n-1] == '\n');
    assert(strstr(status, "arm_req=1 gain_req=1 bias_req=1"));
    assert(strstr(status, ant ? "ctl=10 source=TAP" : "ctl=01 source=RXANT"));
    assert(strstr(status, "adc4=4095"));
    step(&s, s.since, true, CMD_BYPASS);
    assert(s.phase == C_MUTE && s.sel == RIGIQ_SEL_NONE && s.bias && s.gain);
    wait_phase(&s, RC1_MUTE, C_DRAIN);
    assert(!s.bias && s.gain);
    wait_phase(&s, RC1_DRAIN, C_CONTACT);
    assert(!s.bias && !s.gain);
    wait_phase(&s, RC1_CONTACT, C_RX);
    assert(!s.bias && !s.gain);
    step(&s, s.since, true, CMD_GAIN);
    step(&s, s.since + 200, true, CMD_NONE); /* no skipped phases */
    assert(s.phase == C_DRAIN && !s.bias && !s.gain);
    rc1_init(&s, s.since, ant); /* watchdog restart */
    off(&s);
}

static rc1_command_t line(rc1_parser_t *p, const char *text, bool ready)
{
    while (*text) assert(rc1_feed(p, *text++, ready) == CMD_NONE);
    return rc1_feed(p, '\n', ready);
}

static void inhibit_priority(void)
{
    rc1_t s;
    rc1_init(&s, 0, false);
    step(&s, RC1_LOW, false, CMD_NONE);
    assert(s.phase == C_READY);
    rc1_step(&s, RC1_LOW, true, false, true, CMD_ARM);
    off(&s); /* falling flag wins even on the command pass */
    step(&s, 2 * RC1_LOW, false, CMD_NONE);
    step(&s, 2 * RC1_LOW, false, CMD_ARM);
    assert(s.arm);
    step(&s, 2 * RC1_LOW + RC1_RISE, true, CMD_NONE);
    off(&s); /* a late high cannot rescue an expired attempt */

    step(&s, 1000, false, CMD_TX);
    for (unsigned t = 1000; t < 150000; t += 100) {
        step(&s, t, false, CMD_ARM);
        assert(s.swtx);
        off(&s);
    }
    step(&s, 150000, false, CMD_CLEAR_TX);
    assert(!s.swtx);
    step(&s, 150000 + RC1_LOW, false, CMD_NONE);
    assert(s.phase == C_READY);
    char status[RC1_STATUS_MAX];
    assert(rc1_status(status, &s, false, -1) > 0);
    assert(!strcmp(status, "ST phase=READY cmp_n=0 swtx=0 arm_req=0 gain_req=0 "
                           "bias_req=0 ctl=00 source=TAP adc4=-1\n"));
}

static void protocol(void)
{
    rc1_parser_t p = {0};
    assert(line(&p, "ARM 1", true) == CMD_ARM);
    assert(line(&p, "ARM 1", false) == CMD_BAD);
    assert(line(&p, "ARM 0", false) == CMD_DISARM);
    assert(line(&p, "TX 1", true) == CMD_TX);
    assert(line(&p, "TX 0", true) == CMD_CLEAR_TX);
    assert(line(&p, "GAIN 1", false) == CMD_GAIN);
    assert(line(&p, "GAIN 0", false) == CMD_BYPASS);
    assert(line(&p, "RX TAP", false) == CMD_TAP);
    assert(line(&p, "RX RXANT", true) == CMD_RXANT);
    assert(line(&p, "GET", false) == CMD_GET);
    assert(line(&p, "VER", true) == CMD_VER);
    assert(line(&p, "", false) == CMD_NONE);
    assert(line(&p, "ARM 1 extra", true) == CMD_BAD);
    assert(line(&p, "ARM 1                ", true) == CMD_BAD);
    assert(rc1_feed(&p, 0, true) == CMD_NONE);
    assert(line(&p, "ARM 1", true) == CMD_BAD);
    assert(rc1_feed(&p, 'A', false) == CMD_NONE);
    assert(line(&p, "RM 1", true) == CMD_BAD);
    assert(rc1_feed(&p, '\r', true) == CMD_NONE);
    assert(line(&p, "ARM 1", true) == CMD_ARM);
}

int main(void)
{
    protocol();
    inhibit_priority();
    /* Cross a 16-bit tick rollover at every point in the sequence. */
    for (unsigned t = 64500; t <= 65536; ++t) sequence(t, t & 1);
    puts("RC1-C bench protocol, timing, inhibit and restart tests passed");
}

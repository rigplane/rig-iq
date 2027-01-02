#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "rc1c.h"

static void off(const rc1_t *s)
{
    assert(s->phase <= C_READY);
    assert(!s->arm && !s->gain && !s->want_gain && !s->bias && s->sel == RIGIQ_SEL_NONE);
}

#define IDLE (RC1_CLR | RC1_RF | RC1_SEND)
#define RISING (IDLE | RC1_CMP)

static const char *step(rc1_t *s, unsigned t, bool high, rc1_command_t c)
{
    uint16_t pins = high ? (s->phase == C_RISE ? RISING : RC1_ALL) : IDLE;
    return rc1_step(s, (uint16_t)t, true, pins, 0, c);
}

static unsigned send_test(rc1_t *s, unsigned t)
{
    step(s, t, false, CMD_NONE);
    assert(s->phase == C_CLOSE);
    rc1_step(s, t, true, IDLE & ~RC1_SEND, RC1_SEND, CMD_ARM);
    assert(s->phase == C_CLOSED);
    t += RC1_DEBOUNCE;
    rc1_step(s, t, true, IDLE & ~RC1_SEND, 0, CMD_ARM);
    assert(s->phase == C_OPEN);
    step(s, t, false, CMD_NONE);
    assert(s->phase == C_OPENED);
    t += RC1_DEBOUNCE;
    step(s, t, false, CMD_NONE);
    assert(s->phase == C_READY);
    return t;
}

static void check_trips(rc1_t start)
{
    unsigned t = start.since;
    assert(start.arm);
    for (int trip = 0; trip < 9; ++trip) {
        rc1_t s = start;
        switch (trip) {
        case 0: /* PA0 low, including timeout with no initial rising response */
            step(&s, t + RC1_RISE, false, CMD_ARM);
            break;
        case 1: /* pulse already ended at sample */
            rc1_step(&s, t, true, RC1_ALL, RC1_CMP, CMD_GAIN);
            break;
        case 2:
            rc1_step(&s, t, false, true, false, CMD_ARM);
            break;
        case 3:
            step(&s, t, true, CMD_DISARM);
            break;
        case 5:
        case 6:
        case 7:
        case 8: {
            const uint16_t bit[] = {RC1_CLR, RC1_SEND, RC1_RF, RC1_HOLD};
            uint16_t missing = bit[trip - 5];
            rc1_step(&s, t, true, RC1_ALL & ~missing, missing == RC1_HOLD ? missing : 0, CMD_NONE);
            break;
        }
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
        send_test(&s, t + RC1_LOW);
        step(&s, t + 2000, false, CMD_GAIN);
        off(&s);
        step(&s, t + 2001, true, CMD_ARM); /* stuck-high PA0 */
        off(&s);
        t = send_test(&s, t + 2001 + RC1_LOW);
        off(&s);
        step(&s, t, false, CMD_ARM);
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
    t = send_test(&s, t + RC1_LOW);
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
    size_t n = rc1_status(status, &s, RC1_ALL, 4095);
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
    unsigned t = send_test(&s, RC1_LOW);
    rc1_step(&s, t, true, IDLE, RC1_CLR, CMD_ARM);
    off(&s); /* falling flag wins even on the command pass */
    t = send_test(&s, t + RC1_LOW);
    step(&s, t, false, CMD_ARM);
    assert(s.arm);
    step(&s, t + RC1_RISE, true, CMD_NONE);
    off(&s); /* a late high cannot rescue an expired attempt */

    step(&s, 1000, false, CMD_TX);
    for (unsigned t = 1000; t < 150000; t += 100) {
        step(&s, t, false, CMD_ARM);
        assert(s.swtx);
        off(&s);
    }
    step(&s, 150000, false, CMD_CLEAR_TX);
    assert(!s.swtx);
    send_test(&s, 150000 + RC1_LOW);
    assert(s.phase == C_READY);
    char status[RC1_STATUS_MAX];
    assert(rc1_status(status, &s, IDLE, -1) > 0);
    assert(!strcmp(status, "ST phase=READY cmp_n=0 clr_fb=1 send_fb=1 hold_fb=0 rf_fb=1 swtx=0 arm_req=0 gain_req=0 "
                           "bias_req=0 ctl=00 source=TAP adc4=-1\n"));
}

static void monitors(void)
{
    rc1_t s;
    rc1_init(&s, 0, false);
    for (unsigned t = 0; t <= 2000; ++t) step(&s, t, false, CMD_ARM);
    assert(s.phase == C_CLOSE); /* open cable */
    rc1_step(&s, 2001, true, IDLE & ~RC1_SEND, RC1_SEND, CMD_NONE);
    step(&s, 2001 + RC1_DEBOUNCE - 1, false, CMD_NONE);
    assert(s.phase == C_CLOSE); /* short closure rejected */
    unsigned t = send_test(&s, 2100);
    rc1_t ready = s;
    for (uint16_t mask = 0; mask < 32; mask++) {
        uint16_t pins = (mask & 1 ? RC1_CLR : 0) | (mask & 2 ? RC1_SEND : 0)
                      | (mask & 4 ? RC1_RF : 0) | (mask & 8 ? RC1_HOLD : 0)
                      | (mask & 16 ? RC1_CMP : 0);
        s = ready;
        rc1_step(&s, t, true, pins, 0, CMD_ARM);
        assert(s.arm == (pins == IDLE));
    }

    s = ready;
    step(&s, t, false, CMD_ARM);
    step(&s, t + 1, true, CMD_NONE);
    rc1_step(&s, t + 1 + RC1_SHUNT, true, RISING, 0, CMD_NONE);
    off(&s); /* delayed hardware hold never released */
    s = ready;
    t = 65000;
    step(&s, t, false, CMD_ARM);
    step(&s, t + 1, true, CMD_NONE);
    step(&s, t + 1 + RC1_SHUNT, true, CMD_NONE);
    assert(s.phase == C_RX);
    rc1_t armed = s;
    rc1_step(&s, t + 100, true, RISING, 0, CMD_NONE);
    off(&s);
    s = armed;
    step(&s, t += RC1_LEASE - 1, true, CMD_GET);
    assert(s.arm);
    step(&s, t += RC1_LEASE - 1, true, CMD_PING);
    assert(s.arm);
    step(&s, t += RC1_LEASE, true, CMD_PING);
    off(&s);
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
    assert(line(&p, "PING", true) == CMD_PING);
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
    monitors();
    inhibit_priority();
    /* Cross a 16-bit tick rollover at every point in the sequence. */
    for (unsigned t = 64500; t <= 65536; ++t) sequence(t, t & 1);
    puts("RC1-E bench protocol, timing, inhibit and restart tests passed");
}

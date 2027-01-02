#include "rc1c.h"

#include <stdio.h>
#include <string.h>

static void enter(rc1_t *s, rc1_phase_t phase, uint16_t now)
{
    s->phase = phase;
    s->since = now;
}

static void drop(rc1_t *s, uint16_t now)
{
    s->sel = RIGIQ_SEL_NONE;
    s->arm = s->gain = s->bias = s->want_gain = s->hold_seen = false;
    enter(s, C_LOW, now);
}

void rc1_init(rc1_t *s, uint16_t now, bool rx_ant)
{
    s->source = rx_ant ? RIGIQ_SEL_RXANT : RIGIQ_SEL_TAP;
    s->swtx = false;
    s->heartbeat = now;
    drop(s, now);
}

static void receive(rc1_t *s, uint16_t now)
{
    enter(s, C_RX, now);
    s->sel = s->source;
}

/* Advance at most one phase per pass. A delayed loop must never consume
 * a settling interval before the corresponding GPIO write. */
static void advance(rc1_t *s, uint16_t now, uint16_t pins, uint16_t fell)
{
    uint16_t dt = (uint16_t)(now - s->since);
    bool high = pins & RC1_CMP;
    bool hold = pins & RC1_HOLD;
    bool send_open = pins & RC1_SEND;
    bool checking_send = s->phase >= C_CLOSE && s->phase <= C_OPENED;
    bool send_edge = fell & RC1_SEND;
    if (checking_send) fell &= ~RC1_SEND;

    if (s->swtx || fell || !(pins & RC1_CLR) || !(pins & RC1_RF)
        || (!s->arm && (high || hold))
        || ((s->arm || s->phase == C_READY) && !send_open)
        || (s->arm && ((s->phase != C_RISE && !high) || (s->hold_seen && !hold)
                       || (uint16_t)(now - s->heartbeat) >= RC1_LEASE))) {
        drop(s, now);
        return;
    }
    switch (s->phase) {
    case C_LOW:
        if (dt >= RC1_LOW) enter(s, C_CLOSE, now);
        break;
    case C_CLOSE:
        if (!send_open) enter(s, C_CLOSED, now);
        break;
    case C_CLOSED:
        if (send_open) enter(s, C_CLOSE, now);
        else if (send_edge) enter(s, C_CLOSED, now);
        else if (dt >= RC1_DEBOUNCE) enter(s, C_OPEN, now);
        break;
    case C_OPEN:
        if (send_open) enter(s, C_OPENED, now);
        break;
    case C_OPENED:
        if (!send_open || send_edge) enter(s, C_OPEN, now);
        else if (dt >= RC1_DEBOUNCE) enter(s, C_READY, now);
        break;
    case C_READY:
        break;
    case C_RISE:
        /* One edge only. Never retry a missed clock or a stuck inhibit. */
        if (dt >= RC1_RISE || hold) drop(s, now);
        else if (high) enter(s, C_SHUNT, now);
        break;
    case C_SHUNT:
        if (hold) s->hold_seen = true;
        if (dt >= RC1_SHUNT) {
            if (hold) receive(s, now);
            else drop(s, now);
        }
        break;
    case C_RX:
        break;
    case C_SOURCE:
        if (dt >= RC1_MUTE) receive(s, now);
        break;
    case C_MUTE:
        if (dt >= RC1_MUTE) {
            s->bias = false;
            enter(s, C_DRAIN, now);
        }
        break;
    case C_DRAIN:
        if (dt >= RC1_DRAIN) {
            s->gain = s->want_gain;
            enter(s, C_CONTACT, now);
        }
        break;
    case C_CONTACT:
        if (dt >= RC1_CONTACT) {
            if (s->gain) {
                s->bias = true;
                enter(s, C_BIAS, now);
            } else {
                receive(s, now);
            }
        }
        break;
    case C_BIAS:
        if (dt >= RC1_BIAS) receive(s, now);
        break;
    default:
        drop(s, now);
    }
}

const char *rc1_step(rc1_t *s, uint16_t now, bool online, uint16_t pins, uint16_t fell,
                     rc1_command_t cmd)
{
    if (!online) {
        drop(s, now);
        return NULL;
    }
    if (cmd == CMD_DISARM || cmd == CMD_TX) {
        if (cmd == CMD_TX) s->swtx = true;
        drop(s, now);
        return cmd == CMD_TX ? "OK TX 1\n" : "OK ARM 0\n";
    }

    advance(s, now, pins, fell);
    /* Expiry wins even over a heartbeat processed on the deadline. */
    if (s->arm && (cmd == CMD_GET || cmd == CMD_PING)) s->heartbeat = now;
    switch (cmd) {
    case CMD_NONE:
    case CMD_GET:
        return NULL;
    case CMD_PING:
        return s->arm ? "OK PING\n" : "ERR disarmed\n";
    case CMD_VER:
        return "OK rig-iq switch-hf-rc1d bench 2\n";
    case CMD_CLEAR_TX:
        s->swtx = false;
        return "OK TX 0\n";
    case CMD_ARM:
        if (s->phase != C_READY) return "ERR inhibit\n";
        s->arm = true;
        s->heartbeat = now;
        enter(s, C_RISE, now);
        return "OK ARM 1\n";
    case CMD_GAIN:
    case CMD_BYPASS:
        if (s->phase != C_RX) return "ERR state\n";
        s->want_gain = cmd == CMD_GAIN;
        if (s->want_gain != s->gain) {
            s->sel = RIGIQ_SEL_NONE;
            enter(s, C_MUTE, now);
        }
        return s->want_gain ? "OK GAIN 1\n" : "OK GAIN 0\n";
    case CMD_TAP:
    case CMD_RXANT:
        if (s->arm && s->phase != C_RX) return "ERR state\n";
        s->source = cmd == CMD_TAP ? RIGIQ_SEL_TAP : RIGIQ_SEL_RXANT;
        if (s->arm && s->source != s->sel) {
            s->sel = RIGIQ_SEL_NONE;
            enter(s, C_SOURCE, now);
        }
        return cmd == CMD_TAP ? "OK RX TAP\n" : "OK RX RXANT\n";
    default:
        return "ERR command\n";
    }
}

rc1_command_t rc1_feed(rc1_parser_t *p, uint8_t ch, bool ready)
{
    static const struct { const char *line; rc1_command_t cmd; } commands[] = {
        {"ARM 0", CMD_DISARM}, {"ARM 1", CMD_ARM}, {"TX 0", CMD_CLEAR_TX},
        {"TX 1", CMD_TX}, {"GAIN 0", CMD_BYPASS}, {"GAIN 1", CMD_GAIN},
        {"RX TAP", CMD_TAP}, {"RX RXANT", CMD_RXANT}, {"VER", CMD_VER}, {"GET", CMD_GET},
        {"PING", CMD_PING}
    };
    if (ch != '\r' && ch != '\n') {
        if (p->len == 0) p->arm_allowed = ready;
        if (!ready) p->arm_allowed = false;
        /* A NUL denotes an RX ring gap. Reject the entire line. */
        if (ch < 32 || ch > 126 || p->len >= sizeof p->line - 1) p->discard = true;
        if (!p->discard) p->line[p->len++] = (char)ch;
        return CMD_NONE;
    }
    unsigned n = p->len;
    p->len = 0;
    if (p->discard) {
        p->discard = false;
        return CMD_BAD;
    }
    if (!n) return CMD_NONE;
    for (unsigned i = 0; i < sizeof commands / sizeof commands[0]; ++i) {
        if (n == strlen(commands[i].line) && !memcmp(p->line, commands[i].line, n)) {
            if (commands[i].cmd == CMD_ARM && !(p->arm_allowed && ready)) return CMD_BAD;
            return commands[i].cmd;
        }
    }
    return CMD_BAD;
}

size_t rc1_status(char line[RC1_STATUS_MAX], const rc1_t *s, uint16_t pins, int raw)
{
    static const char *const phase[] = {
        "LOW", "CLOSE", "CLOSED", "OPEN", "OPENED", "READY", "RISE", "SHUNT", "RX", "MUTE", "DRAIN", "CONTACT", "BIAS", "SOURCE"
    };
    int n = snprintf(line, RC1_STATUS_MAX,
                     "ST phase=%s cmp_n=%d clr_fb=%d send_fb=%d hold_fb=%d rf_fb=%d "
                     "swtx=%d arm_req=%d gain_req=%d bias_req=%d "
                     "ctl=%s source=%s adc4=%d\n",
                     phase[s->phase], !!(pins & RC1_CMP), !!(pins & RC1_CLR),
                     !!(pins & RC1_SEND), !!(pins & RC1_HOLD), !!(pins & RC1_RF),
                     s->swtx, s->arm, s->gain, s->bias,
                     s->sel == RIGIQ_SEL_TAP ? "10" : s->sel == RIGIQ_SEL_RXANT ? "01" : "00",
                     s->source == RIGIQ_SEL_TAP ? "TAP" : "RXANT", raw);
    return n > 0 && n < RC1_STATUS_MAX ? (size_t)n : 0;
}

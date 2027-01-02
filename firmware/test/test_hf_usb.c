/* Exercise the production queues and bus-event hooks with in-memory registers. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "rc1c.h"
#include "../src/usb_cdc.c"

static bool off;
void hf_isolate(void) { off = true; }

static void packet(const char *line)
{
    rx_push_packet((const uint8_t *)line, (unsigned)strlen(line));
}

static rc1_command_t drain(rc1_parser_t *p)
{
    uint8_t byte;
    rc1_command_t cmd = CMD_NONE;
    while (usb_cdc_read(&byte, 1))
        cmd = rc1_feed(p, byte, hf_usb_fresh());
    return cmd;
}

static void event(uint8_t flag)
{
    hw.INT_FG = flag;
    hw.INT_ST = 0xb0;
    hw.bRequest = USB_SET_CONFIGURATION;
    assert(!usb_cdc_configured()); /* flag pending before GPIO commit */
    hf_usb_irq(true);
    assert(off && length[3] == 0 && !USBFSCTX.endpoints[3].busy);
    hw.INT_FG = 0;
    hf_usb_irq(false);
}

int main(void)
{
    hf_clock_t clock = {UINT32_MAX - 17, UINT16_MAX};
    uint32_t start = clock.boundary;
    for (uint32_t i = 0; i <= 3 * HF_CYCLES; ++i)
        assert(hf_time(&clock, start + i) == (uint16_t)(UINT16_MAX + i / HF_CYCLES));
    assert(hf_time(&clock, start + 111 * HF_CYCLES + 8) == 110);

    USBFSCTX.USBFS_DevConfig = 1;
    assert(!hf_usb_begin() && hf_usb_begin());
    for (uint8_t flag = 1; flag <= 4; flag *= 2) {
        off = false;
        packet("TX 0\nARM 1\n");
        assert(usb_cdc_write("old", 3));
        length[3] = 16;
        USBFSCTX.endpoints[3].busy = 1;
        event(flag);
        event(flag); /* back online before foreground runs */
        assert(!hf_usb_begin());
        assert(tx_tail == tx_head && rx_tail == rx_head && !rx_gap);
        assert(hf_usb_begin());
    }
    USBFSCTX.USBFS_DevSleepStatus = 2;
    assert(!hf_usb_begin());
    USBFSCTX.USBFS_DevSleepStatus = 0;
    hw.MIS_ST = USBFS_UMS_SUSPEND;
    assert(!hf_usb_begin());
    hw.MIS_ST = 0;
    USBFSCTX.USBFS_DevConfig = 0;
    assert(!hf_usb_begin());
    USBFSCTX.USBFS_DevConfig = 1;
    assert(hf_usb_begin());

    rc1_parser_t p = {0};
    packet("ARM 1\n");
    hf_usb_ready();
    assert(drain(&p) == CMD_BAD);
    hw.INT_FG = CRB_UIF_TRANSFER;
    hw.INT_ST = EP_CDC_OUT;
    hf_usb_ready();
    packet("ARM");
    hw.INT_FG = 0;
    packet(" 1\n");
    assert(drain(&p) == CMD_BAD);
    packet("ARM 1\n");
    assert(drain(&p) == CMD_ARM);

    /* A pending zero-length packet or retry must not consume the next ARM. */
    for (int retry = 0; retry < 2; ++retry) {
        hw.INT_FG = CRB_UIF_TRANSFER;
        hw.INT_ST = EP_CDC_OUT | (retry ? 0 : 0x40);
        hf_usb_ready();
        HandleDataOut(&USBFSCTX, EP_CDC_OUT, (uint8_t *)"X", retry);
        hw.INT_FG = 0;
        packet("ARM 1\n");
        assert(drain(&p) == CMD_ARM);
    }

    /* Model fsusb's unconditional OUT-toggle update on a retried packet. */
    hw.INT_ST = EP_CDC_OUT | 0x40;
    ctrl[EP_CDC_OUT] = USBFS_UEP_R_TOG;
    HandleDataOut(&USBFSCTX, EP_CDC_OUT, (uint8_t *)"TX ", 3);
    ctrl[EP_CDC_OUT] ^= USBFS_UEP_R_TOG;
    hw.INT_ST = EP_CDC_OUT;
    HandleDataOut(&USBFSCTX, EP_CDC_OUT, (uint8_t *)"TX ", 3);
    assert(ctrl[EP_CDC_OUT] == USBFS_UEP_R_TOG);
    packet("1\n");
    assert(drain(&p) == CMD_TX);

    off = false;
    uint8_t block[64] = {0};
    for (int i = 0; i < 5; ++i) rx_push_packet(block, sizeof block);
    assert(off && !hf_usb_begin() && hf_usb_begin());
    packet("TX 1\n");
    assert(drain(&p) == CMD_TX);
    puts("HF bench clock, USB events, queue flush and READY barrier passed");
}

/* Register stand-ins for the CDC transport only. */
#include <stdint.h>
struct mock_part {
    uint32_t UID0, UID1, UID2, APB1PCENR, CTLR;
    uint8_t INT_FG, INT_ST, MIS_ST, bmRequestType, bRequest;
};
static struct mock_part hw;
#define ESIG (&hw)
#define RCC (&hw)
#define PWR (&hw)
#define RCC_APB1Periph_PWR 1
#define PWR_CTLR_PVDE 1

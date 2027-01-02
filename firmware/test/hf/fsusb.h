/* Minimal bus model. No USB stack, interrupt timing or PHY simulation. */
#define USBFS (&hw)
#define pUSBFS_SetupReqPak (&hw)
#define CRB_UIF_BUS_RST 1
#define CRB_UIF_TRANSFER 2
#define CRB_UIF_SUSPEND 4
#define USBFS_UMS_SUSPEND 4
#define USB_SET_CONFIGURATION 9
#define USB_SERIAL_DESC_LEN 50
#define USB_REQ_TYP_CLASS 32
#define CDC_SET_LINE_CODING 32
#define CDC_GET_LINE_CODING 33
#define CDC_SET_LINE_CTLSTE 34
#define CDC_SEND_BREAK 35
#define USBFS_UEP_T_RES_MASK 3
#define USBFS_UEP_T_RES_NAK 2
static uint8_t ctrl[4], length[4];
#define UEP_CTRL_TX(i) ctrl[i]
#define UEP_CTRL_LEN(i) length[i]
static struct _USBState {
    uint8_t USBFS_DevConfig, USBFS_DevSleepStatus;
    uint8_t USBFS_SetupReqCode, USBFS_SetupReqLen, USBFS_SetupReqType;
    uint8_t *pCtrlPayloadPtr;
    struct { int busy; } endpoints[4];
} USBFSCTX;
#define USBFSSetup() ((void)0)
#define USBFS_GetEPBufferIfAvailable(i) ((uint8_t *)0)
#define USBFS_SendEndpoint(i,n) (-1)
#define CRB_UIS_TOG_OK (1u << 14)
#define USBFS_UEP_R_TOG 0x80

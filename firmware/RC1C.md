# rig-iq Switch HF RC1-E bench firmware

**Keep the SDR disconnected. Use protected instruments and terminated ports.
Fabrication and high-power tests remain on hold.** This image exercises the
[controller](../kicad/switch-hf-rc1/control.kicad_sch) and the
[interlock](../docs/reviews/hf-inhibit.md). It has no field or QSK mode.

## Build separately

Use the [ch32fun checkout and GCC setup](README.md#build) from the original image.
The project pins ch32fun to `84799bb3ae73cf7c7e54a7126dbb21b12de6eab2`.
Run from the repository root. Host tests need a C99 compiler only.

```sh
make -C firmware test test-hf-bench
make -C firmware test-hf-bench SAN='-fsanitize=address,undefined'
make -C firmware fw-hf-bench
# Alternative for Homebrew riscv64-elf-gcc and riscv64-elf-binutils
make -B -C firmware fw-hf-bench PREFIX=riscv64-elf
```

[PUB] Use a bare-metal GCC with RV32IMAC/Zicsr, ILP32, libgcc and binutils.
The RC1-E target uses target libc headers where available, with declaration-only
fallbacks under `freestanding/` for a compiler without them. ch32fun supplies
the runtime. Set `CH32FUN` to override the checkout. Rebuild with `-B` when
changing toolchains or flags. The output is `firmware/build/hf-bench/switch-hf-bench.bin`
with matching ELF and map. **Do not use `make flash`** here. Both `fw` and
`flash` still target rev 0.6. RC1-E has no programming target.

The earlier `fw-rc1c` and `test-rc1c` names now run these same HF bench targets.
Check `VER` for the revision. An old RC1-C binary lacks the USB event handling below.

## USB session and timer

[PUB] The [USB adapter](src/hf_fsusb.c) uses the two FUSB_IO_PROFILE calls in
the pinned fsusb interrupt handler as entry and exit hooks. Recheck those
calls and the X03x bulk OUT toggle update before changing that dependency.
SysTick stays free-running at 48 MHz. The USB delay uses unsigned differences
of the low counter word, including across rollover. The foreground accumulates
whole ticks and retains the fractional remainder. The watchdog bounds the
interval between foreground samples.

[EST] Reset, SET_CONFIGURATION (including a repeated value), suspend, resume
and RX overflow trip the controller. The interrupt path drops GPIO requests
and cancels pending EP3 data. A sticky flag forces an offline pass even when
the bus has already recovered. That pass flushes both rings, pending gap and
partial parser state. Software TX remains latched. Always start a new line
after recovery and confirm fresh status before sending commands. Discard old
replies already delivered to the host. Bytes queued before READY cannot arm
the board. A duplicate EP2 OUT with a failed toggle check is ignored.
Verify these behaviors with a USB analyzer, including a retry and suspend
during each transition. Confirm the actual GPIO edges and contact motion.

## What the controller can observe

**Requires the RC1-E feedback taps. Do not load on RC1-B or RC1-C.** These
earlier boards have unused pads where this image expects driven levels.
[DS] [WCH CH32X035 datasheet, table 2-1](https://files.seeedstudio.com/wiki/XIAO-CH32X035/downloads/getting-started/CH32X035DS0.PDF)
lists the TSSOP-20 assignments. All feedback pins are floating digital
inputs. Do not enable USB PD on the PC14/PC15 alternate CC functions.
The USB adapter also suppresses debug pin initialization on PB12.

[PUB] The [U201 pin list](../kicad/switch-hf-rc1/design.py) and
[layout](../kicad/switch-hf-rc1/switch-hf-rc1.kicad_pcb) must agree with this mapping.

| Pad | GPIO | Firmware use |
|---|---|---|
| 1 | PB12 | CLR_FB samples CLR_N. Low clears permission. |
| 2 | PC14 | HOLD_FB samples TX_HOLD_N, low during inhibit or delayed release. |
| 3 | PC15 | RF_FB samples CMP_HF_N. Low indicates detected RF even while disarmed. |
| 5, 11 | PC1, PA5 | CFG_RX closed requests RX ANT at boot. CFG_CW has no timing effect in bench mode. |
| 6 | PA0 | CMP_N_MCU floating input through R707. Low includes disarm, SEND and detected RF. |
| 7, 8 | PA1, PA2 | CTL1_MCU, CTL2_MCU. In this order, 00 requests termination, 10 tap and 01 RX ANT. |
| 9 | PA3 | ARM_REQ clocks the latch and gates permission for K1001. |
| 10 | PA4 | Buffered FWD_HF_ADC. Latest raw code only, −1 when unavailable. |
| 12 | PA6 | SEND_FB samples SEND_N. Low indicates a closed SEND contact. |
| 13, 14 | PA7, PB1 | GAIN_REQ for K901 and separate BIAS_REQ. |
| 17–20 | PC16–PC19 | USB and SWD retain their original functions. |

Hardware gates handle fast inhibit. Firmware polls the five levels and
their falling-edge flags before committing requests. **Any detected SEND
or RF event during RX can release both relays.** Firmware cannot guarantee
capture of every short pulse or RF below the detection threshold.

[EST] An accepted ARM starts a 5 s lease. Send `GET` or `PING` at least once
per second while armed. Only those host commands refresh the lease. Expiry
wins over a command on the same tick. Status reports do not extend the lease.
Always disarm before closing the terminal. After any disarm, watchdog reset,
USB interruption or fault, repeat the contact test and issue a fresh ARM.

## Bench procedure and commands

[EST] First verify the supplies, TP107 and CLR_N independently. Keep SEND
open and RF absent. Check all requests low through reset. Confirm the USB
power budget before use. The development CDC descriptor requests 500 mA
after configuration. Verify attachment current, inrush and suspend behavior
on the actual assembly.

Use exact uppercase ASCII lines with CR, LF or CRLF. Send one command at a
time. Replies can be dropped under backpressure. Read `GET` to verify current
requests and never automatically retry an ARM command.

| Command | Effect |
|---|---|
| `VER`, `GET` | Identify `rig-iq switch-hf-rc1e bench 3` or read current status. |
| `PING` | Refresh an active lease. Returns `ERR disarmed` while disarmed. |
| `ARM 1` | One attempt, accepted only in READY. Rejected attempts are discarded. |
| `ARM 0` | Immediately request termination, remove bias and drop both relay requests. |
| `TX 1`, `TX 0` | Disarm and latch software inhibit, or clear that inhibit. No expiry. Clearing an active inhibit leaves the board disarmed. A redundant TX 0 during RX leaves RX unchanged. |
| `RX TAP`, `RX RXANT` | Set source while disarmed or in RX. A live change passes through 00. |
| `GAIN 1`, `GAIN 0` | Change gain only in RX. Every fresh arm starts in bypass. |

[EST] The minimum trial waits below use a 1024 Hz tick rounded up with one
extra tick for sampling phase. These are firmware settings pending measurement.

1. Wait for CLOSE. USB must be active, CLR_FB and RF_FB high, PA0 and
   HOLD_FB low for 350 ms. With RF absent, close the SEND dry contact. Keep
   it closed through CLOSED until OPEN appears. Release it and wait through
   OPENED for READY. Each level must persist for 30 ms. An open or shorted
   cable alone cannot complete this sequence. The test does not continuously
   supervise cable integrity. Check the actual supplies before arming.
2. Send `ARM 1` with SEND_FB, RF_FB and CLR_FB high. Firmware raises PA3
   once while CTL stays at 00 and bias stays off. PA0 must rise within the
   RISE window (about 6 ms). HOLD_FB must start low and rise by the end of
   the 50 ms SHUNT interval. A missing response or lost release drops PA3.
   Verify actual K1001 motion separately.
3. For a gain change, hold 00 for 2 ms, drop bias and wait 10 ms. Change PA7
   and wait 30 ms for K901. When enabling gain, assert PB1 and wait another
   20 ms before restoring the source. A source-only change holds 00 for 2 ms.
4. Interrupt each phase and observe CTL, bias, actual contacts, TP707, TP705
   and output leakage. Check that recovery, including a rail dip with PA3 held
   high, produces no new arm edge. Verify reset, USB recovery and short pulses
   separately. Follow the [bench hold](../docs/spec/switch-hf-rc1.md).

Example status after a bypass request, also sent on phase changes and periodically.

```
ST phase=RX cmp_n=1 clr_fb=1 send_fb=1 hold_fb=1 rf_fb=1 swtx=0 arm_req=1 gain_req=0 bias_req=0 ctl=10 source=TAP adc4=37
```

`OK` acknowledges a request. `phase` describes software sequencing, `cmp_n`
is the sampled PA0 level and `source` is the preference. The four `*_fb` fields are sampled logic levels.
The `*_req` and `ctl` fields report requests only. There is no direct
telemetry for individual rail voltages, ARMED, HOLD_OK, bias
current, relay contacts or RF isolation. ADC calibration and physical timing
remain open. Host tests cover state transitions, parser, timer rollover and mocked CDC events. They do not exercise physical USB or board timing.

### GPIO readback for RC1-E

[PUB] PC14 and PC15 are digital monitors. The HF target holds USBPD in reset, disables its clock and clears the elevated input threshold. USB FS uses a separate block. The main loop reads back the reset, clock, threshold and both floating-input fields after USB initialization on every pass. Invalid configuration takes the offline path and clears requests. This check does not prove electrical loading, signal levels or contact position. Confirm the reset bit stays readable with the PD clock gated. If it does not, keep the board disarmed and investigate before changing the guard.

# rig-iq Switch HF RC1-C bench firmware

**Keep the SDR disconnected. Use protected instruments and terminated ports.
Fabrication and high-power tests remain on hold.** This image exercises the
[controller](../kicad/switch-hf-rc1/control.kicad_sch) and the
[interlock](../docs/reviews/hf-inhibit.md). It has no field or QSK mode.

## Build separately

Use the [ch32fun checkout and GCC setup](README.md#build) from the original image.
The project pins ch32fun to `84799bb3ae73cf7c7e54a7126dbb21b12de6eab2`.
Run from the repository root. Host tests need a C99 compiler only.

```sh
make -C firmware test test-rc1c
make -C firmware test-rc1c SAN='-fsanitize=address,undefined'
make -C firmware fw-rc1c
# Alternative for Homebrew riscv64-elf-gcc and riscv64-elf-binutils
make -B -C firmware fw-rc1c PREFIX=riscv64-elf
```

[PUB] Use a bare-metal GCC with RV32IMAC/Zicsr, ILP32, libgcc and binutils.
The RC1-C target uses target libc headers where available, with declaration-only
fallbacks under `freestanding/` for a compiler without them. ch32fun supplies
the runtime. Set `CH32FUN` to override the checkout. Rebuild with `-B` when
changing toolchains or flags. The output is `firmware/build/rc1c/switch-hf-rc1c.bin`
with matching ELF and map. **Do not use `make flash`** here. Both `fw` and
`flash` still target rev 0.6. RC1-C has no programming target.

## What the controller can observe

[PUB] The [U201 pin list](../kicad/switch-hf-rc1/design.py) and
[saved layout](../kicad/switch-hf-rc1/switch-hf-rc1.kicad_pcb) retain these
CH32X035F7P6 connections.

| Pad | GPIO | Firmware use |
|---|---|---|
| 5, 11 | PC1, PA5 | CFG_RX closed requests RX ANT at boot. CFG_CW has no timing effect in bench mode. |
| 6 | PA0 | CMP_N_MCU floating input through R707. Low includes disarm, SEND and detected RF. |
| 7, 8 | PA1, PA2 | CTL1_MCU, CTL2_MCU. In this order, 00 requests termination, 10 tap and 01 RX ANT. |
| 9 | PA3 | ARM_REQ clocks the latch and gates permission for K1001. |
| 10 | PA4 | Buffered FWD_HF_ADC. Latest raw code only, −1 when unavailable. |
| 13, 14 | PA7, PB1 | GAIN_REQ for K901 and separate BIAS_REQ. |
| 17–20 | PC16–PC19 | USB and SWD retain their original functions. |

Hardware gates handle fast inhibit. Firmware polls PA0 and its falling-edge
pending bit before writing requests. A sampled low after the initial response,
a captured falling edge, USB deconfiguration, watchdog restart or software
TX leaves all requests low. **Any detected SEND or RF event can therefore
release both relays.** This conservative policy also covers loss of the
hardware latch, which PA0 cannot distinguish from SEND. It does not detect
every short pulse. A host process exiting can leave USB configured. Explicitly
disarm before closing a session. No host heartbeat is implied.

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
| `VER`, `GET` | Identify `rig-iq switch-hf-rc1c bench 1` or read current status. |
| `ARM 1` | One attempt, accepted only in READY. Rejected attempts are discarded. |
| `ARM 0` | Immediately request termination, remove bias and drop both relay requests. |
| `TX 1`, `TX 0` | Disarm and latch software inhibit, or clear that inhibit. Clearing leaves the board disarmed. No expiry. |
| `RX TAP`, `RX RXANT` | Set source while disarmed or in RX. A live change passes through 00. |
| `GAIN 1`, `GAIN 0` | Change gain only in RX. Every fresh arm starts in bypass. |

[EST] The minimum trial waits below use a 1024 Hz tick rounded up with one
extra tick for sampling phase. These are firmware settings pending measurement.

1. READY requires USB configuration and PA0 low for 350 ms. READY conveys
   no rail measurement. Check actual rails before each manual `ARM 1`.
2. With CTL at 00 and gain and bias off, raise PA3 once. Expect PA0 high
   within the RISE window (about 6 ms). Timeout drops PA3. After a response,
   wait 50 ms in SHUNT for K1001 and hardware hold release before requesting RX.
3. For a gain change, hold 00 for 2 ms, drop bias and wait 10 ms. Change PA7
   and wait 30 ms for K901. When enabling gain, assert PB1 and wait another
   20 ms before restoring the source. A source-only change holds 00 for 2 ms.
4. Interrupt each phase and observe CTL, bias, actual contacts, TP707, TP705
   and output leakage. Check that recovery, including a rail dip with PA3 held
   high, produces no new arm edge. Verify reset, USB recovery and short pulses
   separately. Follow the [bench hold](../docs/spec/switch-hf-rc1.md).

Example status after a bypass request, also sent on phase changes and periodically.

```
ST phase=RX cmp_n=1 swtx=0 arm_req=1 gain_req=0 bias_req=0 ctl=10 source=TAP adc4=37
```

`OK` acknowledges a request. `phase` describes software sequencing, `cmp_n`
is the sampled PA0 level and `source` is the preference. The GPIO fields report
requests only. There is no direct telemetry for rails, ARMED, HOLD_OK, bias
current, relay contacts or RF isolation. ADC calibration and physical timing
remain open. Host tests exercise state transitions and parser behavior only.

# rig-iq Switch HF RC1-D · independent review and disposition

**Hold for qualification.** [PUB] The independent review of the routed delta covered nets, selector, shunt, reserve, gain path and firmware inputs. The reviewer read a frozen source snapshot. Separate local checks regenerated exports, compared position data, reran host tests and added trace sensitivity. The late metadata change labels the job and removes probe-only J201 from the native placement export. None of this validates a physical relay or RF rating.

## Control specimen

[MEAS] Keep the [working single-core pair](../bringup-rev06.md) in its original board. At 54 MHz the powered run before the J4 modification gave −21.05 dB ANT to SDR, −52.97 dB RADIO to SDR and about 0.16 dB through loss. The difference is 31.92 dB. Record the limiter state on every [new sweep](../../sim/switch_hf_rc1/VNA.md). The wanted path includes the switch and board. It cannot be used as a winding-only insertion loss. A new double-stack, permanent-carrier pair still needs fit, polarity, balance and heating checks. Maintain electrical insulation under T302 and check RF pickup on both supply traces below the winding.

## Assembly witnesses

[SIM] Coordinates below use the populated side, lower-left origin and positive Y up. The polarity test in [test_design.py](../../kicad/switch-hf-rc1/test_design.py) derives them from the saved pad geometry. Compare the actual assembler preview against the marked pad, independent of the catalogue rotation.

| Part | Mark on pad 1 | X / Y in mm | KiCad angle | Other end |
|---|---|---:|---:|---|
| D1002 | cathode stripe on RLY_COIL | 70.25 / 27.80 | 270° | anode to ground |
| C121 | positive stripe on 3V3_SAFE | 13.95 / 40.38 | 180° | negative to ground |

[EST] Reversed or shorted D1002 can energize K1001 without a request. Verify on every unit, first de-energized, then using a current-limited source, with no arm. Confirm FS_NODE is grounded and the drain rises to the coil supply. C1003 blocks the external DC path. A correct MOSFET gate reading does not prove contact closure. Check the actual shunt state on all faults. Assess single-fault coverage and contact diagnostics before field use. D1002 now clamps the drain to ground, D901 remains the gain-relay flyback. Check peak drain voltage, clamp energy and bounce on the actual assembly.

## Supply reserve

[DS] The [TPS7A20](https://www.ti.com/lit/ds/symlink/tps7a20.pdf) recommended output range is 0.47–200 µF with ESR below 100 mΩ. The [KEMET T520B107M010ATE070](https://content.kemet.com/datasheets/kem_t2076_t52x-530.pdf) is 100 µF ±20%, 10 V, 70 mΩ maximum at 100 kHz and 25 °C, leakage up to 100 µA at the stated test conditions. [EST] C121 and C118 plus local decoupling fit the nominal range. Temperature, cable drop, regulator stability and startup sequence still need scope checks. Do not short VIN_SAFE. The P variant has active discharge at UVLO. TI warns about reverse current during collapse. Check the actual direction and current. A shorted local input is outside the reserve calculation.

[SIM] The [output-only screen](../../sim/switch_hf_rc1/inhibit_timing.py) starts at 3.2505 V with 80 µF, subtracts the ESR step and stops at the [PE42540 minimum operating voltage](https://psemi.com/pdf/datasheets/pe42540ds.pdf) of 3.0 V [DS]. Total load scenarios include all current paths, including R107, possible R211 injection, reset sinks and leakage. At 1.90 / 2.54 / 4.00 / 6.00 / 15.00 mA the respective times are 10.54 / 7.88 / 5.00 / 3.33 / 1.33 ms. No lower bound follows. Do not add the input-reserve estimate. Check USB insertion, interrupted startup, sleep current and loss of +5 V, 3V3D and safe supply separately. Capture VIN_SAFE, 3V3_SAFE, both selector controls and actual K1001 continuity. Require stable grounding before loss of selector validity including bounce. Check an already energized relay and repeated dips.

## Firmware and instrument checks

[DS] [CH32X035 reference manual](https://ch32-riscv-ug.github.io/CH32X035/datasheet_en/CH32X035RM.PDF), RCC_AHBRSTR bit 17 and AFIO_CTLR bit 9. [PUB] After review, the [bench target](../../firmware/src/main_rc1c.c) holds USBPD in reset, gates its clock and explicitly selects normal GPIO thresholds. USB FS remains separate. [EST] Check PC14 and PC15 for loading at the real pins. A high level at one input proves nothing about the other. Check backfeed with 3V3D absent.

[SIM] The host interrupt harness exercised 93,750 timer phases each on suspend and resume without timeouts, 120 input edge cases and 72 USB transitions. A falling edge after the final firmware sample can allow a single-loop relay request during a terminated transition. Verify hardware priority and contact timing independently. The pre-arm dry-contact check reaches PA6. To test the separate gate, use terminated instruments, no RF and an armed receive state. Trigger on SEND_N at R213, observe TP702 and TP705 relative to ARM_REQ at R725. Confirm isolation with a small test signal separately. Cable interruption after arming is not covered by the preflight. No autonomous transmit clearance follows.

## RF disposition

[SIM] In [RC1-D](../../sim/switch_hf_rc1/coupled.md) the sampled 4 W cold weak-coupling trough is 86.20 mV against 90.94 mV. A conducting bypass at a selected 100 W fault can deliver +4.85 dBm into the model load. Advance SEND and a defined receiver limit remain mandatory. The [trace sensitivity](../../sim/switch_hf_rc1/tap_route.csv) supersedes the single-node peak as the more adverse example. Recheck the pad before freezing it. Never test a full-power open or short. Verify preamp stability up to at least 6 GHz [EST], around contact movement, on supply ramps and under mismatched receive loads. Keep real receivers disconnected.

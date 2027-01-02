# rig-iq Switch HF RC1 · hardware inhibit

**Historical calculation.** See the [revised board review](hf-rc1d.md) and [latest assembly](../../kicad/switch-hf-rc1/README.md) before using these values.

[EST] The following is the RC1-B design analysis. Recheck duration, rail collapse and contacts with the [bench firmware](../../firmware/RC1C.md) and the [current board](../../kicad/switch-hf-rc1/README.md).

**Engineering review. Keep fabrication, high-power tests and SDR connection on hold.** The [circuit changes](../../kicad/switch-hf-rc1/inhibit.py) address input slew, stale permission, pulse extension and short-term power loss. The open checks below concern the physical board, including the very first RF transient. No protection or power rating follows from these calculations.

## Permission and timing

- [EST] J701 accepts a dry contact to ground only. U708 conditions PTT_N, RAILS_OK and ARM_REQ separately. R715 is now 10 kΩ. With R716 and C708, the nominal open-contact charging time constant is 1.1 µs before cable and pin capacitance. The raw node can still violate the [U703](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf) [DS] 10 ns/V input limit. Only the Schmitt output drives U703.6.
- [DS] [Nexperia 74LVC3G17DP](https://assets.nexperia.com/documents/data-sheet/74LVC3G17.pdf), tables 3 and 8, gives a falling threshold of at least 0.60 V and rising threshold of at most 2.40 V at 3.0 V over the full rated range. [SIM] With 1% resistors, an ideal contact and ±25 µA aggregate leakage, closed and open levels are 0.301 V and 2.748 V at that supply. Verify the real ground offset, leakage, RF pickup and bounce. [DS] The local [SOT505-2](../../kicad/switch-hf-rc1/rc1.pretty/SOT505-2.kicad_mod) follows [Nexperia Fig. 2](https://assets.nexperia.com/documents/package-information/SOT505-2.pdf#page=3), including wider outer lands, 0.05 mm mask expansion and 0.05 mm paste reduction per side.
- [EST] U709 clocks a permanent high from ARM_CLK. The Schmitt-conditioned rail signal drives its asynchronous clear. U706 gates the stored Q with the live request. A falling ARM_REQ disarms immediately. A recognized fault clears Q even if PA3 stays high. Recovery with PA3 still high leaves Q low. Only another rising request can set it. Rail recovery never clocks the latch. SEND and RF operate the electronic inhibit without cycling the relays.
- [DS] [SN74LVC1G74](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf), sections 5 and 6.6, assigns Q to pin 5, complementary Q to pin 3. At 3.3 V, clock high, clock low and clear low each require at least 2.7 ns. Clear must be inactive at least 1.2 ns before the clock. [EST] Hold PA3 low through startup and any commanded recovery. Allow at least 1 µs low after CLR_N is stably high before a fresh rising edge. Keep selector requests at 00 and bias off until measured shunt and gain contacts settle. A GPIO transition coincident with clear release is indeterminate. Check real GPIO defaults and transition order on reset. There is no direct rail status input to the MCU.

## Direct inhibit and timed release

[EST] U703 makes CMP_N low on detected RF, closed SEND, or disarm. [DS] [U704](https://www.ti.com/lit/ds/symlink/sn74lvc1g97.pdf), tables 4-1 and 7-1, selects grounded pin 1 when pin 6 is low and HOLD_OK on pin 3 otherwise. This preserves a direct path to both [U705](https://www.ti.com/lit/ds/symlink/sn74lvc2g08.pdf) gates and U707. [DS/EST] Summing individual maxima at 3.3 V and up to 85 °C gives 4.9 + 6.3 + 4.7 = 15.9 ns from a valid U703 input to a selector control under the specified test loads. Add U708 for SEND, or detector and comparator time for RF. Check actual slew and capacitive loads. [DS] The [PE42540](https://psemi.com/pdf/datasheets/pe42540ds.pdf), tables 2 and 3, needs 3.0–3.55 V. Its 8 µs maximum switching interval ends at 10% or 90% RF. Falling-edge settling to 0.05 dB can take 45 µs. Neither endpoint establishes safe leakage. With pin 31 grounded, observe the 25 kHz switching-rate limit, including firmware changes.

[DS] The [TPS3808G33](https://www.ti.com/lit/ds/symlink/tps3808.pdf) monitors its own reserve supply at 3.07 V nominal. Its active-low manual reset receives CMP_N. An accepted low holds RESET low through the event. Leaving CT open gives 12–28 ms of delay from release with valid SENSE. R722 now matches the 100 kΩ test pull-up. The 50 pF test load gives a 5 µs output time constant after release. The receiving mux has Schmitt inputs. [EST] At 3.25 V, 5.3 µA combined input and reset leakage through 101 kΩ still leaves about 2.71 V high.

**Capture limit.** [DS] TI SBVS050N section 6.6 gives only typical values for MR pulse recognition (0.001 µs) and MR-to-RESET propagation (150 ns). The 12 ms minimum delay applies after reset was actually recognized. [SIM] With those typical parameters, a 3 µs low produces continuous inhibit through at least 12 ms after release. A second accepted pulse renews the interval. A 100 ns low can leave a 50 ns gap between the direct and delayed paths in the ideal mux model. A missed pulse gets only direct inhibit. [EST] Qualify the minimum continuous low width at U710.3 over load, supply and temperature. Reject any exposure at TP705, the selector or RF output between paths. Do not equate comparator pulse length with RF burst length.

## Power loss

[DS] [TLV803EA43 and EA30](https://www.ti.com/lit/ds/symlink/tlv803e.pdf), sections 7.5, 7.6 and 12, monitor +5V (U103), 3V3D (U104) and 3V3_SAFE (U106). Nominal falling thresholds are 4.38 V and 3.08 V with ±2% accuracy. Minima are 4.2924 V and 3.0184 V. The 50 µs maximum assertion delay uses the specified overdrive step. It cannot bound arbitrary ramps. Option A reset release takes 130–270 ms under the stated conditions. Short glitches can escape detection. A supervisor powered below its reset-valid range may stop sinking its output.

[EST] R106 limits charging into D103, C117 and C120. D103 prevents normal discharge into the relays or USB. At 5.25 V and 67.32 Ω the added branch draws at most 78.0 mA initially and dissipates at most 0.410 W in [R106](https://www.vishay.com/docs/20115/crcwhp.pdf) before derating. Measure total USB attachment current and VBUS disturbance with the rest of the board fitted. [DS] [U105](https://www.ti.com/lit/ds/symlink/tps7a20.pdf) specifies ±1.5% regulation for its 3.3 V DBV part with at least 3.6 V input and 1 mA load. [EST] R107 alone draws at least 1.07 mA in regulation. U106, U704, U705, U710 and U801 use 3V3_SAFE. R105 pulls up the wired reset from this rail. The TX LED uses digital power and a series gate resistor.

[SIM] Steady examples are 1.568 mA for both CTL high and 1.427 mA for inhibit. The [model](../../sim/switch_hf_rc1/inhibit_timing.py) includes R107, R712/R713, R729, reset loading, a 160 µA selector allowance at the published condition, and quiescent and leakage estimates. R728 takes its normal high current from U703 on 3V3D. Transition currents, temperature effects, gate charge and mixed-domain input bias need measurement. [DS] U704 and U705 each specify up to 500 µA additional supply current for one input at VCC minus 0.6 V.

[EST] After settling at the lowest U103 threshold, assume instantaneous source loss. Count C117 and C120 together down to U105 input of 3.6 V. For pre-fault current I in A and effective capacitance in F, the time in seconds is Ceff × max(0, 4.2924 V − Vf − 68.68 Ω × I − 3.6 V) / (I + 0.00034 A). Charge the R105 sink allowance throughout the discharge. The [BAT54WS](https://www.diodes.com/datasheet/download/BAT54WS.pdf) [DS] 0.40 V limit at 10 mA applies at 25 °C. Effective capacitance under bias and cold forward drop are unverified. [EST] Screen against 96 µs for a recognized fault under the data-sheet step, including 50 µs detection, 1 µs logic allowance and 45 µs settling.

| C117 + C120 effective [EST] | Initial load [EST] | D103 drop [EST] | Time to 3.6 V [SIM] | 96 µs screen [SIM] |
|---|---|---|---|---|
| 8 µF | 1.7 mA | 0.40 V | 689 µs | Pass |
| 8 µF | 2.2 mA | 0.40 V | 445 µs | Pass |
| 8 µF | 2.2 mA | 0.50 V | 130 µs | Pass |
| 4 µF | 1.7 mA | 0.50 V | 148 µs | Pass |
| 4 µF | 2.2 mA | 0.50 V | 65 µs | Fail |
| 8 µF | 3.0 mA | 0.50 V | 0 µs | Fail |

**Reject inadequate hold-up.** [SIM/EST] At 2.2 mA and 0.50 V the 96 µs screen requires at least 5.91 µF effective. Target at least 8 µF combined after bias, aging, tolerance and temperature. At 3 mA and 0.50 V the starting voltage already falls outside the model's regulation range. Measure the actual current, drop, reserve voltage and RF settling together. A slow ramp or partially charged reservoir requires a separate check. Two nominal 10 µF parts behind R106 also require USB inrush and reconnect qualification.

[EST] When 3V3D alone collapses, the independent reserve remains fed from +5V. [SIM] Once U703 is high impedance, allowing 25 µA sourced leakage, the 70 kΩ minimum MR pull-up and R728 at 2.222 kΩ give CMP_N about 0.157 V. A 50 pF load falls below 0.8 V in about 0.173 µs **after** high impedance. This assumes a passive MCU monitor through R707. [EST] Keep that GPIO as an input without pull-up. The transition into high impedance, partial-power input currents and slow CTL inputs during MCU reset need direct observation. Power-off leakage limits apply at zero supply. They do not define logic at intermediate voltage.

[EST] If only 3V3_SAFE fails, R729 pulls TX_HOLD_N down when U704 becomes high impedance. At an assumed 25 µA combined source leakage, 22.22 kΩ gives 0.556 V. Check reverse feed through MR, logic inputs, Q701 and instrumentation with each domain separately off. U710 holds off RX on reserve recovery. U106 separately clears ARM_Q through RAILS_OK for a recognized reserve undervoltage. Loss of selector power before the mechanical shunt closes remains an open exposure.

**Missing rail.** [DS] TLV803E sections 7.5 and 8.4 specify an undefined output below VPOR. The 0.7 V maximum VPOR test uses only 15 µA sink current. At 1.7 V, a 500 µA sink is specified with 0.3 V maximum low level. [EST] R105 can demand up to 339 µA at 3.35 V with 9.9 kΩ, so the VPOR test alone cannot prove a low at this load. R105 now returns to 3V3_SAFE. If this rail falls to zero without backfeed, the pull-up source disappears even when U106 stops sinking. At an assumed 25 µA source leakage, 10.1 kΩ and 3.03 kΩ to ground give 0.329 V maximum. Validate leakage, discharge through R107 and the Schmitt input across partial collapse. During a short loss of +5V with the other rails powered U103 may still leave a false high. A prior valid low clears Q, but a new ARM edge during a false high can energize K1001. No ARM assertion is safe solely on the strength of an undriven open-drain bus. Reject a failure to clear on the specified fault profiles and test an already missing supply separately.

## Reproduction and bench gates

Run from the repository root.

```sh
python3 -B sim/switch_hf_rc1/inhibit_timing.py
python3 -B -m unittest discover -s kicad/switch-hf-rc1 -p test_inhibit.py
```

[SIM] The tests check physical pin assignments, the SOT505-2 lands, 1,024 Boolean combinations including stored permission, and settled arm histories. They exercise successful and failing timing examples. They exclude analog sensor behavior, metastability, actual trace loads, isolation and relay motion.

[EST] Use protected test equipment and terminations only. Capture both raw rails, VIN_SAFE, 3V3_SAFE, TP107, CLR_N, ARM_CLK, TP707, TP702, TP706, TP705, CTL pins, bias and the output envelope across synchronized runs. Probe the real shunt contacts and check bias during contact motion. Sweep short and repeated RF and SEND events, ramp rate, cable loading, rail order, independent dips, hot reconnects and GPIO reset. With PA3 held high, check for any re-arm after a recognized +5V, 3V3D or 3V3_SAFE fault. Exercise coincidence with clear release separately. Keep the SDR disconnected pending the [protection bench review](2027-01-01-switch-hf-rc1-protection.md).

# Skyworks / Infineon replacements for the HSMS-285x/286x positions (rig-iq rev 0.7)

Scope: re-run of the VU/HF detector, the RF3 clamp and the fail-safe SDR-port clamp with SMS7630, SMS7621, BAT15 and BAT62 in place of HSMS-2850/2860/286x.
[SIM] The 2027-01-01 refresh uses ngspice 47 for transient and AC analysis, including estimated package parasitics. The earlier run used ngspice 42. See the [previous study](../RESULTS.md) and [rev 0.7 specification](../../../docs/spec/rev07-main-schematic-spec.md). No hardware was measured in this study.

**Correction [SIM]**. Parallel diode currents and pair dissipation in the original report were low by the number of parallel pairs. The source and load waveforms were independent of that reporting error. Section 4 and T7 replace the original stress estimates. T10 extends the HF checks to the separate [architecture target](../../../docs/architecture.md). No continuous-power or receiver protection rating is established.

## 0. Summary

| Position (spec ref) | Was | Candidate | LCSC | Package / wiring | Value change |
|---|---|---|---|---|---|
| Detector rectifier D_HF1, D_VU1 (7.4) | HSMS-2850 | **SMS7630-079LF** (single, SC-79) or **SMS7630-005LF** (series pair, one junction used) | C4468530 / C2936884 | SC-79: anode at N, cathode to OUT. SOT-23 -005LF: pin 1 (anode) to N, pin 3 (centre) to OUT, pin 2 not connected | none with the SMS7621 clamp below: R_S 2.2 k, HF R2 510 ohm, V_REF 64.8 mV give VU trip 0.52 / 0.43 / 0.44 W (144 / 430 / 450) and HF 0.50 W |
| Detector clamp D_HC1+D_HC2, D_VC1+D_VC2 (7.4) | HSMS-2860 pair | **SMS7621-005LF** | C74287 | SOT-23 series pair, **pins 1 and 2 tied together = antiparallel pair** between that node and pin 3: pin 1+2 to N, pin 3 to GND | none (see above). Do **not** use SMS7630 here (see 3.2) |
| RF3 clamp D_RF3A/B (9.3) | HSMS-286x antiparallel | **2 antiparallel pairs of BAT15-03W** (4 x SOD-323, all in parallel from RF3_IN to GND) | C5310874 (BAT15-03W E6327) | SOD-323 singles, two in each antiparallel pair | none; output at +29 dBm in: +10.2 ... +12.8 dBm (nominal), +13.0 ... +14.5 dBm in the high-VF sensitivity case (port screen only) |
| Fail-safe clamp D_FS1/D_FS2 (10.1) | HSMS-286x antiparallel | same as RF3 clamp (2 antiparallel BAT15-03W pairs); alternative **3 x SMS7621-005LF** (each wired as above) | C5310874 / C74287 | as above | none; SDR-port level with the relay closed (unpowered) at 450 MHz/+27.5 dBm: +10.6 dBm (BAT15) / +12.8 dBm (SMS7621) vs +15.0 dBm for the HSMS pair |
| Rejected | | SMS7630 as clamp (+21.3 dBm out, fails), SMS7621 single pair (+20.2 ... +20.6, fails by 0.2-0.6 dB), BAT62 (Rs ~120 ohm: +27.5 dBm, no clamping; D1 6 mV: unusable) | | | |

Caveats that matter (details in section 7):
* **LCSC stock is 0 for every part below as of 2026-12-07** (product pages exist, schema.org availability = OutOfStock). See `data/lcsc_check_2026-12-07.json`. The "C150863" you listed is **SMS7630-061 in an 0201 package, not SOD-323**.
* BAT15 and BAT62 have **no SPICE table in the Infineon datasheets**; their parameters are my fits to datasheet VF/CT points (low confidence for BAT62, moderate for BAT15). SMS7630/SMS7621/HSMS rows use the published SPICE tables.
* The ngspice engine, with the datasheet package capacitance (CT 0.30 pF per HSMS junction in SOT-23), puts the **HSMS baseline VU level at 56 mV for 0.5 W, not 64 mV** as in the earlier quasi-static model: at V_REF = 64.8 mV the as-drawn HSMS VU detector trips at 0.61 / 0.57 / 0.58 W, not 0.50 / 0.42 / 0.43 W. The recommended SMS7630 + SMS7621 combination lands at 0.52 / 0.43 / 0.44 W. In either case V_REF needs the bench trim that the spec already plans.
* **HSMS-2850 abs max PIV is 2.0 V** (Broadcom datasheet, `ref/hsms285x.txt`); earlier notes used 3.8 V (that is the SPICE BV). D1 peak reverse is 0.53 / 0.66 V, so the baseline is still safe; SMS7630 (min VB 1 V @100 uA) sees 0.55 / 0.68 V: margin 1.5x.
* Temperature (section 3.5): the VU detector as drawn (HSMS or SMS) has a strong, non-monotonic temperature response (trip 1.25 W at -20 C, 0.5 W at 27 C, 1.4 W at 60 C for the HSMS baseline). The SMS7630 versions are worse above 45 C (0.87 W at 45 C, 2.4 W at 60 C). This is model-dependent (Is(T) and SPICE Cj(T) only), so treat it as a warning, not a number.


## 1. Sources of parameters (full table T1 below)

| Item | Source (files in `ref/`) |
|---|---|
| SMS7630 (IS 5e-6, RS 20, N 1.05, TT 1e-11, CJO 0.14 pF, M 0.4, EG 0.69, XTI 2, FC 0.5, BV 2, IBV 1e-4, VJ 0.34) | Skyworks SMS7630-061 data sheet 201295H Table 3 (`ref/sms7630_061.pdf`, from LCSC C150863 datasheet) and Skyworks 200041AB Table 5 (`ref/lcsc_sms7621.pdf`, LCSC datasheet of SMS7621-005LF); identical values. Min VB 1 V @100 uA, CT 0.3 pF @0.15 V, VF 135-240 mV @1 mA, abs max VR = rated VB, IF 50 mA, PD 75 mW |
| SMS7621 (IS 4e-8, RS 12, N 1.05, TT 1e-11, CJO 0.10 pF, M 0.35, VJ 0.51, BV 3, IBV 1e-5) | Skyworks 200041AB Table 5. Min VB 2 V @10 uA, CT 0.25 pF @0 V, VF 260-320 mV @1 mA |
| Package inductance | Skyworks 200041AB Table 1: SOT-23 LS 1.5 nH, SC-79 0.7 nH, SOD-882 0.45 nH; SMS7630-061 0201: CP < 0.05 pF, LS < 0.2 nH |
| HSMS-2850 (IS 3e-6, RS 25, N 1.06, CJO 0.18, VJ 0.35, M 0.5, BV 3.8, IBV 3e-4) | Avago/Broadcom HSMS-285x data sheet (`ref/hsms285x.txt`, rs-online mirror). CT 0.30 pF typ (SOT-23), PIV 2.0 V |
| HSMS-2860 (IS 5e-8, RS 6, N 1.08, CJO 0.18, VJ 0.65, M 0.5, BV 7, IBV 1e-5) | HSMS-286x data sheet, as fetched in the earlier study (`../ref/hsms.txt`). CT 0.30 pF (SOT-23/143), PIV 4 V, theta-jc 500 C/W. No IF or PD abs max is given |
| BAT15 | Infineon BAT15 data sheet (`ref/bat15.pdf`, `ref/d1.txt`): V(BR) 4 V @100 uA, VF 0.23 V typ / 0.16-0.32 @1 mA, 0.32 typ @10 mA, CT <= 0.35 pF @0 V, RF 5.5 ohm @10/50 mA, IF 100-110 mA, Ptot 100 mW, SOD-323 LS 1.8 nH. **No SPICE table published**: fit IS 2.4e-7, N 1.05, RS 3.5, CJO 0.25 pF (+0.05 pF package) |
| BAT62 | Infineon BAT62 data sheet (`ref/bat62.pdf`): VR 40 V, VF 0.58 V typ @2 mA, CT 0.35 pF @0 V, R0 225 kohm, IF 20 mA. **No SPICE table**: fit from the IF(VF) and CT(VR) curves: IS 1.5e-8, N 1.1, RS 120 ohm (low confidence; the curve says ~0.42 V at 1 mA) |

Package model used for every part: lead inductance in series with each junction (value above), a package capacitance across each junction chosen so that the total at 0 V equals the datasheet CT (HSMS 0.12 pF, SMS7630-005 0.15, SMS7621-005 0.15, SMS7630-061 0.08, BAT15 0.05), plus 0.3 nH board via to ground in the clamp branch. The HSMS baseline is run with the same package assumptions (HSMS lead L is my assumption: the SOT-23 value of the Skyworks table).
Antiparallel pair from a **series-pair SOT-23** (HSMS-2862, SMS7621-005, SMS7630-005): tie pins 1 and 2; the two junctions then conduct in opposite directions between that node and pin 3. (This also means HSMS-2862, which the spec called "wrong", would have worked.) Pin numbering assumed standard SOT-23 (1, 2 bottom, 3 top centre; datasheet Table 1 symbol shows anode of D1 at the left foot, common node at the top, cathode of D2 at the right foot); check against Skyworks Figure 10 at capture.

## 2. Method and validation

* `det.py`: detector solved in ngspice by the forced-hold-node method: the hold node is forced to a voltage v_o, the mean D1 current I1(v_o) is measured in transient steady state, and the equilibrium is I1(v_o) = v_o / R_L (R_L 100 k, same condition as `t3_detector.vout_dc`). Source = tap Thevenin voltage sqrt(2 * 50 * P * 10^(C/10)) with C = -30.0 dB @144, -21.56 @430, -21.28 @450 (coupler, `../data/t1_final.json`), -21 dB for the HF tap.
* `clamp.py`: 50 ohm source (EMF 2 Vt), shunt antiparallel pair(s), 50 ohm load; fundamental and total power, peak current, dissipation, H3; small-signal IL by .ac; IM3 with two tones 0.5 MHz apart, tight tolerances, spline resampled.
* **Validation.** (1) With all capacitances and inductances removed, the ngspice detector equals the earlier Lambert-W model to 0.2 % (0.5 W: 109.46 vs 109.28 mV). (2) The HSMS-2860 clamp reproduces the earlier result: +15.9 dBm out at +28 dBm in (earlier +15.9). (3) IM3 of the HSMS pair at -40 dBm/tone: -136 dBc; the earlier model gave -95 dBc at -20 dBm/tone, which scales (2 dB/dB) to -135 dBc at -40 dBm. (4) Differences from the earlier detector numbers come from the reactive part: here the node sees the datasheet CT of each junction plus the bias dependence of SPICE Cj (earlier: a fixed 0.64 pF with an RC factor on the Thevenin voltage), +1 dB on the output.
* Source/level assumptions kept from the earlier study: available powers up to +29 dBm at the RF3 and SDR nodes, 50 ohm source and load. The PE42540 port capacitance is not modelled.


## 3. (a) Detectors

### 3.1 What decides the trip point
At the node after R_S the diode path is: series R 2.2 k, antiparallel clamp (zero-bias shunt conductance 2 IS / (N VT)), D1 into 100 k. Two things matter: D1 sensitivity and **the clamp pair's zero-bias leakage**: SMS7630 has IS = 5 uA, so a pair is a 2.7 kohm shunt at zero signal and attenuates the node by about 5 dB (trip 3.5 W instead of 0.5 W at 144 MHz, configs S1 in T2/T4) and, because the loss is resistive while the coupler slope is not, it bends the frequency response (retuned S1: 0.50 W @144 but 0.12 W @430). So SMS7630 is good as D1 and unusable as a clamp. SMS7621 (IS 4e-8) and BAT15 (2.4e-7) are fine clamps; SMS7621 as D1 needs bias (its zero-bias output is about -7 dB, retune to R_S ~820 ohm gives 0.19 W @430, i.e. 4 dB frequency slope), BAT15 as D1 gives 36 mV at 0.5 W and a 2.2 dB slope after retune, BAT62 is dead (6 mV).

### 3.2 Recommended combination (S3 = SMS7630 D1 + SMS7621 clamp)
* **VU at drawn values (R_S 2.2 k):** Vout at 0.2 / 0.5 / 1 / 5 / 100 W, 144 MHz: 31 / 63 / 100 / 176 / 249 mV (spec table for HSMS, earlier model: 32 / 64 / 96 / 159 / 223). Trip at the schematic's V_REF 64.8 mV: **0.52 W @144, 0.43 W @430, 0.44 W @450**. With its own 0.5 W/144 level as threshold: 0.42 W at 430/450 (-0.8 dB spread 144 to 430/450, the HSMS baseline has -0.3 dB).
* **HF at drawn values (R1 2.2 k, R2 510):** 32 / 65 / 103 / 193 / 291 mV at 0.2 / 0.5 / 1 / 5 / 100 W (spec: 32 / 64 / 100 / 273 for HSMS), flat within 0.5 mV from 1.8 to 54 MHz (64.9 -> 64.4 mV). Trip at V_REF 64.8 mV: 0.50 W.
* **D1 reverse peak** at 100 W/144 and 75 W/450: 0.55 / 0.68 V (limit: SMS7630 min VB 1 V @100 uA). HF 100 W: 0.63 V. Clamp node swing +-0.30 V.
* So with the SMS7621 clamp **no resistor value changes** (R_S 2.2 k 1 %, R2 510 ohm, V_REF 64.8 mV). If V_REF is instead trimmed to give exactly 0.5 W at 144 MHz in this model, R_S = 2.45 k (2.4 k E24: 0.59 / 0.51 / 0.52 W at 64.8 mV) and HF R2 = 447 ohm (E24 470 ohm gives HF 0.57 W at V_REF 64.8 mV).
* Cost option S4 (SMS7630 D1 + BAT15-03W clamp pair): 54 mV at 0.5 W, trip 0.67 / 0.55 / 0.56 W at V_REF 64.8 mV with 2.2 k; R_S = 2.1 k restores 0.50 W (0.41 / 0.42 W at 430/450 with own threshold); HF R2 510: 0.53 W, R2 459 ohm for 0.50 W. D1 reverse 0.43 / 0.55 V.
* SMS7630-061 (0201) as D1 instead of the SOT-23 -005LF changes nothing (S1b vs S1: +0.7 mV); the SC-79 single is in between.

### 3.3 Retune table and detector tables
T2 (as drawn), T3 (R_S that restores the HSMS 56 mV level), T4 (trip at V_REF 64.8 mV for E24 R_S and R2) and T5 (HF) are at the end of this file.

### 3.4 Comparison with the HSMS baseline in the same engine
HSMS-2850 + HSMS-2860: 56 mV at 0.5 W (VU), 64.3 mV (HF); trip at V_REF 64.8 mV: VU 0.61 / 0.57 / 0.58 W, HF 0.51 W; own-threshold spread 430/450 = 0.47/0.48 W. The HF branch agrees with the earlier model (64 mV), the VU branch does not (reactive loading, see 2). Frequency flatness of S3 at fixed V_REF is 0.5 dB worse than HSMS (430 MHz trip / 144 MHz trip: 0.83 vs 0.93, i.e. -0.8 dB vs -0.3 dB).

### 3.5 Temperature (indicative, T6)
Is(T) from EG/XTI only, RS/BV fixed, SPICE depletion Cj(T). All variants have the same shape: the output peaks near 27 C. For the HSMS baseline the trip at a fixed V_REF is 1.25 / 0.72 / 0.50 / 0.68 / 1.40 W at -20 / 0 / 27 / 45 / 60 C (VU) and 1.33 / 0.76 / 0.50 / 0.60 / 0.91 W (HF, stiffer source). S3: VU 1.09 / 0.61 / 0.50 / 0.87 / 2.42 W, HF 1.17 / 0.66 / 0.50 / 0.67 / 1.21 W. S4 is worse hot (VU 0.99 W at 45 C, 3.3 W at 60 C). The reason is reverse saturation current: SMS7630 IS (5 uA) is 1.7x that of HSMS-2850 (3 uA) and IS rises roughly 15-20x from 27 to 60 C, comparable to the rectified current that the 2.2 k source can deliver. A larger R_L (330 k, 1 M) moves the cold end (trip at -20 C 0.82 / 0.63 W for S3) but not the hot end. This is a property of the circuit as drawn (the earlier study did not model temperature; its "a couple of dB" statement is optimistic over -20...+60 C), so: bench-characterise the VU detector at 0 / 25 / 45 C before freezing V_REF, and consider a temperature-compensated reference (a dummy detector branch) if the box will run warm. I did not model compensation.


## 4. (b) RF3 clamp (table T7, T8; plot `plots/s3_clamp.png`)

[SIM] The following verdicts compare power into a local 50 Ω load against the [rev 0.7 §9.3](../../../docs/spec/rev07-main-schematic-spec.md) screen of +20 dBm at +29 dBm available. Each entry includes harmonics. This comparison alone cannot establish input limits for every PE42540 state, hot switching, thermal survival or protection at the SDR connector.

| Clamp | 1.8 | 28 | 54 | 144 | 450 MHz | Port screen |
|---|---|---|---|---|---|---|
| HSMS-2860 pair (baseline) | 16.7 | 16.7 | 16.7 | 16.9 | 18.1 | pass (450 MHz only 1.9 dB margin) |
| SMS7630-005LF pair | 21.3 | 21.3 | 21.3 | 21.3 | 21.4 | **fail** |
| SMS7621-005LF pair | 20.2 | 20.2 | 20.2 | 20.3 | 20.6 | **fail by 0.2-0.6 dB** |
| SMS7621-005LF, 2 pairs parallel | 16.6 | 16.6 | 16.6 | 16.7 | 17.0 | pass, 3.0 dB |
| SMS7621-005LF, 3 pairs parallel | 14.4 | 14.4 | 14.4 | 14.5 | 14.8 | pass, 5.2 dB |
| BAT15-03W pair | 13.6 | 13.7 | 13.7 | 14.2 | 16.8 | pass (450 MHz limited by 1.8 nH lead L) |
| **BAT15-03W, 2 pairs parallel** | 10.2 | 10.2 | 10.2 | 10.5 | 12.8 | pass, 7.2 dB; with the high-VF sensitivity model at RS 5.5 ohm, 13.0 / 13.1 / 14.5 dBm at 1.8 / 144 / 450 |
| BAT62 pair | 27.5 | 27.5 | 27.5 | 27.5 | 27.5 | **no clamping** |

### Corrected stress and HF sensitivity

[SIM] The probes `i(Lca0)` and `i(Lcb0)` already read one pair. Each current includes displacement current. T7 uses the largest absolute lead current, the mean positive current of the first forward leg and the cycle mean of `v(n) × (ia + ib)` for one pair. Each maximum is taken separately over frequency. For identical pairs in steady state, multiplying pair power by the pair count recovers the bank power. The tests check the source, load, return and optional relay currents independently.

[SIM] At +29 dBm across the five T7 frequencies, two BAT15 pairs reach 159.8 mA peak, 50.4 mA positive mean and 79.2 mW per pair. Two SMS7621 pairs reach 137.2 mA, 42.9 mA and 144.4 mW per pair. Three SMS7621 pairs reach 98.0 mA, 30.7 mA and 80.0 mW per pair. Verify the package and junction limits before using the dual-diode parts. For two SMS7621 pairs the node peak of 2.19 V also exceeds the [DS] minimum breakdown voltage of 2 V. Check the voltage at the junction including series inductance.

[DS] [Infineon BAT15-03W v1.0, tables 2 and 3](https://www.infineon.com/assets/row/public/documents/24/49/infineon-bat15-03w-ds-en.pdf) lists 110 mA forward current and 100 mW per package for a solder point at or below 78 °C. It gives no applicable repetitive RF peak-current envelope. The older source in section 1 uses different typical values. The RF lead peaks require review with the manufacturer. A mean below the forward current limit cannot qualify the waveform.

[SIM] The [HF sweep](data/s3c_hf_sharing.csv) measures every leg separately at 1.8, 7, 14, 28, 50 and 54 MHz. It uses +24, +24.5, +29 and +30 dBm available at the clamp with a 50 Ω source and load. It integrates package power relative to the local return over the last 12 of 40 cycles. The net power at the input and summed package losses agree within 10 µW. The bank includes a shared [EST] 0.3 nH return divided by the pair count. RX loss comes from a separate small-signal AC run. Neither the switch nor the rest of the assembled board is included.

* [SIM] `nominal` keeps the legacy BAT15 fit. `high` applies the earlier high-VF sensitivity fit to every pair. `mixed` uses one nominal pair and the remaining pairs at high VF. At 54 MHz and +29 dBm with two pairs, the nominal and mixed results are respectively 159.8 and 199.4 mA peak, 39.6 and 57.7 mW in the hottest single package, and +10.22 and +11.44 dBm at the local load.
* [SIM] `lo25`, `typ25` and `hi25` fit IS and RS to the minimum, typical and maximum [DS] table 3 voltages at 1 and 10 mA, respectively, with [EST] ideality factor 1.05. `spread25` combines one low pair with higher-VF pairs. These 25 °C fits probe sensitivity. They extrapolate beyond the fitted currents and do not bound manufacturing spread, temperature, self-heating or mismatch within a pair.

[SIM] At +30 dBm available the nominal two-pair bank delivers +10.84 dBm at 54 MHz. The [architecture target](../../../docs/architecture.md) of at most +10 dBm is tighter than the rev 0.7 port screen. The highest sampled load levels across the seven cases are +13.66, +11.75, +10.53, +9.67 and +9.02 dBm for two through six pairs. Five pairs first meet that level in this sweep. Six bring the highest sampled lead peak down to 104.5 mA, with RX loss up to 0.288 dB in the low-VF fit. Those are independent maxima. The smaller fitted series resistance in `hi25` can make it clamp harder at high current than `typ25`.

[EST] Compare the two-pair reference against a configurable RF3 coupon before increasing the device count. Verify package currents, loss, harmonic and intermodulation response, pickup, layout inductance and steady-state temperature. The RF3 branch can see sustained energy during TX even if the switch has already deselected that port. These results do not select a production population for RF3, RXANT or FS_NODE.

Small-signal RX at -40 dBm (T8): insertion loss at 1.8 / 54 / 144 / 450 MHz: HSMS 0.001 / 0.001 / 0.002 / 0.009 dB; SMS7621 2 pairs 0.001 / 0.002 / 0.004 / 0.024 dB; 3 pairs 0.002 / 0.003 / 0.007 / 0.052 dB; BAT15 2 pairs 0.008 / 0.008 / 0.011 / 0.041 dB; SMS7630 0.079 flat (its zero-bias conductance) up to 0.089 dB at 450 MHz. IM3 at two tones of -40 dBm each (144 / 450 MHz): HSMS -138 / -136 dBc; SMS7621 2 pairs -132 / -130; BAT15 2 pairs -116 / -117; SMS7630 -97 / -96 dBc (still harmless: -140 dBm products). Numerical floor of the IM3 run is about -140 dBc.

## 5. (c) Fail-safe SDR-port clamp (T7-T9; same electrical problem as RF3)

The tables of section 4 apply unchanged (50 ohm source, shunt pair, 50 ohm SDR input), so the same ranking and the same parts. Additional items:
* **RX loss at 450 MHz from the pair's capacitance** (relay open contact 0.4 pF via 5 nH included, 0.0036 dB alone): HSMS 0.024 dB; SMS7621 1 pair 0.019, 2 pairs 0.045, 3 pairs 0.082 dB; BAT15 1 pair 0.027, 2 pairs 0.065 dB; SMS7630 0.102 dB. All negligible against the 1 dB budget; the SMS7630 figure is constant 0.08 dB at HF too.
* **Unpowered state** (NC relay closed, 5 nH + 50 mohm in parallel with the pair, T9) and the levels of spec 10.2 (HF +29, 144 MHz +20, 450 MHz +27.5 dBm available), level at the SMA, dBm (relay open / relay closed):

| Clamp | HF +29 (1.8 MHz) | HF +29 (54 MHz) | 144 MHz +20 | 450 MHz +27.5 |
|---|---|---|---|---|
| HSMS-2860 pair (baseline) | 16.7 / -21.4 | 16.7 / 5.5 | 10.3 / 4.6 | 16.8 / 15.0 |
| BAT15-03W 2 pairs | 10.2 / -21.4 | 10.2 / 4.9 | 5.8 / 3.4 | 11.7 / 10.6 |
| SMS7621-005LF 3 pairs | 14.4 / -21.4 | 14.4 / 5.4 | 8.5 / 4.3 | 13.6 / 12.8 |
| SMS7621-005LF 2 pairs | 16.6 / -21.4 | 16.6 / 5.5 | 10.0 / 4.5 | 15.8 / 14.6 |

[SIM] With the relay closed and +27.5 dBm applied to this local circuit at 450 MHz, the load receives +10.6 dBm with four BAT15s or +15.0 dBm with the HSMS baseline. The actual upstream drive, pickup and receiver limits remain open. See the [RC1 protection review](../../../docs/reviews/2027-01-01-switch-hf-rc1-protection.md).


## 6. Recommendation per position, with LCSC numbers

Verified on the LCSC product pages on 2026-12-07 (`data/lcsc_check_2026-12-07.json`; all **OutOfStock**, price per piece at qty 1-10 in USD in brackets):

| LCSC | MPN | Package (as listed) | Configuration | Note |
|---|---|---|---|---|
| C4468530 | SMS7630-079LF | SC-79 | single | $2.33. Preferred D1 if a single is wanted (LS 0.7 nH) |
| C2936884 | SMS7630-005LF | SOT-23 | series pair | $4.62. Use one junction (pin 1 anode, pin 3 cathode). Your listing |
| C150863 | SMS7630-061 | **0201** (not SOD-323) | single | $2.64. CP < 0.05 pF, LS < 0.2 nH; 0201 needs the right fab assembly line |
| C74287 | SMS7621-005LF | SOT-23 | series pair | $3.56 / $3.06 (10). Antiparallel pair with pins 1+2 tied. Your listing |
| C5310874 | BAT1503WE6327HTSA1 (BAT15-03W E6327) | SOD-323 | single | $0.54 / $0.43 (10). Two singles per antiparallel pair; no antiparallel BAT15-099 in SOT-143 found on LCSC |
| C5594985 | BAT62E6327 | SOT-143 | 2 independent | $0.32. Not recommended (see 4) |
| C4468492 | BAT15-099R | SOT-143-4 | listed as "2 pair common cathode"; Infineon's BAT15-099R is a cross-over ring | **not an antiparallel pair - do not use** |
| C150876 | SMS7621-079LF | SC-79 | single | $6.22; alternative for building clamp pairs from singles, expensive |

No LCSC listing for BAT15-099 / BAT15-098LRH (the antiparallel parts) turned up in my search; two singles are used instead. I did not check LCSC stock for BAT15-03W alternatives from other brands.

| Position | Part (LCSC) | Package | Value / wiring changes |
|---|---|---|---|
| **Detector D1** (D_HF1, D_VU1) | SMS7630-079LF (C4468530), or SMS7630-005LF (C2936884) | SC-79 / SOT-23 | Anode to N, cathode to OUT (verify SC-79 polarity against the Skyworks marking drawing). SOT-23 -005LF: pin 1 N, pin 3 OUT, pin 2 NC. No resistor change if the clamp below is used |
| **Detector clamp** (D_HC1/2, D_VC1/2) | SMS7621-005LF (C74287), one SOT-23 per detector | SOT-23 series pair | Tie pins 1 and 2 to N, pin 3 to GND (antiparallel). Not SMS7630 (zero-bias shunt), not BAT62. R_S 2.2 k, R2 510 ohm, V_REF 64.8 mV unchanged (trip 0.52/0.43/0.44 W VU, 0.50 W HF). Cheaper alternative: 2 x BAT15-03W (C5310874) antiparallel, with R_S 2.1 k and R2 about 460 ohm |
| **RF3 clamp** (D_RF3A/B) | 4 x BAT15-03W (C5310874) = 2 antiparallel pairs, at the PE42540 pin | 4 x SOD-323 | All four from RF3_IN to GND, two anode-up, two anode-down. Output <= +12.8 dBm (nominal) / +14.5 dBm (max-VF) at +29 dBm in; IL 0.04 dB @450. Alternative: 3 x SMS7621-005LF (pins 1+2 tied) = +14.8 dBm, package limits remain open. **Not** one SMS7621 pair (+20.2 ... +20.6 dBm) and not SMS7630 (+21.3 dBm) |
| **Fail-safe clamp** (D_FS1/D_FS2) | same as RF3 clamp | same | Same wiring at J_SDR. 450 MHz RX loss 0.065 dB (BAT15 x4 with relay contact); SDR-port level with the relay closed at 450 MHz, +27.5 dBm: +10.6 dBm |

Skyworks candidates pending current and package verification — D1 SMS7630-005LF (C2936884), detector clamp SMS7621-005LF (C74287), RF3 and fail-safe clamps 3 x SMS7621-005LF each (C74287; 6 packages for the two). BAT15 and BAT62 are backups only; BAT62 is rejected for every role.

Bench checks that would close the model gaps: (1) VF of BAT15-03W at 1 / 10 / 100 mA on a few pieces (the fit rests on typ VF 0.23 / 0.32 V); (2) VU/HF detector Vout at 0.2 / 0.5 / 1 W at 144 and 430 MHz and the 0 / 25 / 45 C drift with the chosen D1/clamp; (3) local limiting and thermal response on a protected, terminated fixture after establishing safe stimulus limits; (4) SC-79 and SOT-23 pinout of the actual purchased parts.

## 7. What is simulated, datasheet, assumed

* **Datasheet, read by me:** SMS7630 and SMS7621 SPICE tables, VB/VF/CT/abs max/LS; HSMS-285x SPICE table, CT, PIV 2.0 V; HSMS-286x (earlier fetch); BAT15 and BAT62 electrical tables and curves; LCSC product pages.
* **Fitted:** BAT15 and BAT62 SPICE parameters; fit script is not separate - the derivation is in `models.py` comments and section 1 (BAT15: VF 1 mA and 10 mA give IS and RS; BAT62: by eye from the curves).
* **Assumed:** HSMS lead inductance 1.5 nH; package capacitances above; 0.3 nH board via; thermal resistance 500 C/W (SOT-23, from the HSMS data sheet, used also for SMS) and 690 C/W (BAT15, old datasheet); 50 ohm source/load at +29 dBm available (worst-case reflection); PE42540 port capacitance ignored; temperature model Is(T) only.
* **Not done:** no measurement; no transient survival (thermal time constant) analysis; no ESD; no layout parasitics beyond the 0.3 nH via; no BAT15-098LRH/099 (not on LCSC); LCSC stock of non-listed alternatives; no check of JLC "consigned parts" availability.
* The SC-79 package was not simulated separately: its parasitics (0.7 nH) lie between the 0201 and SOT-23 cases, which gave identical detector results (S1 vs S1b).

## 8. Files

`models.py` parameters and package model; `det.py` detector engine; `clamp.py` clamp engine; `s2_detector.py`, `s2b_hf_temp.py`, `s2c_temp_RL.py`, `s2d_hf_temp.py`, `s2e_vref.py`, `s3_clamp.py`, `s7_fs_levels.py` runs; `s6_tables.py`, `s5_plots.py`; `run_all.sh`. Data: `data/*.json`, `data/tables.md`, `data/lcsc_check_2026-12-07.json`. Plots: `plots/s2_detector.png`, `plots/s3_clamp.png`. Datasheets and LCSC pages: `ref/`. run logs and the report fragments: `work/` (netlists are regenerated by `run_all.sh`); `s3b_bat15_maxvf.py` BAT15 high-VF sensitivity. See [HF sharing](s3c_hf_sharing.py) and [regression tests](test_clamp.py).

## Tables (generated by `s6_tables.py`)

### T1 SPICE parameters used (per junction)

| Part | IS [A] | N | RS [ohm] | CJO [pF] | VJ [V] | M | BV [V] | IBV [A] | TT [s] | Cpkg/junction [pF] | L pkg [nH] | Source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HSMS-2850 | 3e-06 | 1.06 | 25.0 | 0.18 | 0.35 | 0.5 | 3.8 | 3e-04 | 0e+00 | 0.12 | 1.5 | DS: Avago/Broadcom HSMS-285x datasheet (ref/hsms285x.pdf, SPICE table); abs max PIV = 2.0 V (!), SPICE BV 3.8 V |
| HSMS-2860 | 5e-08 | 1.08 | 6.0 | 0.18 | 0.65 | 0.5 | 7.0 | 1e-05 | 0e+00 | 0.12 | 1.5 | DS: Avago/Broadcom HSMS-286x datasheet (../../ref/hsms2.pdf, SPICE table); abs max PIV 4.0 V |
| SMS7630 | 5e-06 | 1.05 | 20.0 | 0.14 | 0.34 | 0.4 | 2.0 | 1e-04 | 1e-11 | 0.15 | 1.5 | DS: Skyworks SMS7630-061 DS 201295H Table 3 and 200041AB Table 5 (identical); min VB = 1 V @100 uA |
| SMS7621 | 4e-08 | 1.05 | 12.0 | 0.10 | 0.51 | 0.35 | 3.0 | 1e-05 | 1e-11 | 0.15 | 1.5 | DS: Skyworks 200041AB Table 5; min VB = 2 V @10 uA |
| BAT15 | 2.4e-07 | 1.05 | 3.5 | 0.25 | 0.35 | 0.4 | 4.0 | 1e-04 | 0e+00 | 0.05 | 1.8 | FIT: Infineon BAT15 DS has no SPICE table. Fit to VF 0.23 V@1 mA, 0.32 V@10 mA (typ), RF 5.5 ohm @10/50 mA, CT<=0.35 pF@0V incl. package; VJ/M assumed |
| BAT62 | 1.5e-08 | 1.1 | 120.0 | 0.25 | 0.5 | 0.2 | 40.0 | 1e-05 | 0e+00 | 0.10 | 2.0 | FIT (low confidence): Infineon BAT62 DS has no SPICE table. Fit to curve IF(VF) 25C (~0.42 V@1 mA, VF typ 0.58 V@2 mA) and CT curve 0.35 pF@0V -> 0.24 pF@3 V |

### T2 VU detector, drawn values (R_ser 2.2k, R_L 100k, 100 pF); ngspice with packages

| Config | Vout 0.5 W/144 [mV] | Vout 0.2/0.5/1/5/100 W @144 [mV] | trip with own 0.5 W/144 level: 430 / 450 MHz [W] | trip at V_REF = 64.8 mV: 144 / 430 / 450 [W] | D1 reverse peak 100 W/144, 75 W/450 [V] | node swing +/- [V] |
|---|---|---|---|---|---|---|
| B0 HSMS-2850 + HSMS-2860 (baseline) | 56.0 | 27 / 56 / 90 / 170 / 239 | 0.47 / 0.48 | 0.61 / 0.57 / 0.58 | 0.53 / 0.66 | 0.29 |
| S1 SMS7630-005LF + SMS7630-005LF clamp | 29.9 | 16 / 30 / 42 / 72 / 134 | 0.23 / 0.23 | 3.48 / 0.96 / 0.95 | 0.31 / 0.44 | 0.18 |
| S1b SMS7630-061 (0201) + SMS7630-005LF clamp | 30.6 | 17 / 31 / 43 / 72 / 135 | 0.21 / 0.21 | (not run) | 0.31 / 0.44 | 0.18 |
| S2 SMS7621-005LF + SMS7621-005LF clamp | 23.9 | 8 / 24 / 47 / 100 / 160 | 0.46 / 0.48 | 1.65 / 1.24 / 1.26 | 0.46 / 0.58 | 0.30 |
| S3 SMS7630-005LF + SMS7621-005LF clamp | 63.0 | 31 / 63 / 100 / 177 / 249 | 0.42 / 0.42 | 0.52 / 0.43 / 0.44 | 0.55 / 0.68 | 0.30 |
| S4 SMS7630-005LF + BAT15-03W clamp | 53.8 | 27 / 54 / 82 / 136 / 194 | 0.42 / 0.43 | 0.67 / 0.55 / 0.56 | 0.43 / 0.55 | 0.24 |
| I1 BAT15-03W + BAT15-03W clamp | 35.7 | 17 / 36 / 57 / 99 / 150 | 0.46 / 0.47 | 1.32 / 0.99 / 1.00 | 0.39 / 0.51 | 0.24 |
| I2 BAT62 + BAT15-03W clamp | 6.3 | 1 / 6 / 15 / 44 / 85 | 0.52 / 0.52 | (not run) | 0.32 / 0.42 | 0.24 |
| X1 HSMS-2850 + SMS7621 clamp (mixed, ref only) | 63.0 | 31 / 63 / 99 / 173 / 243 | 0.44 / 0.44 | (not run) | 0.54 / 0.67 | 0.30 |

### T3 R_ser retune so that Vout(0.5 W, 144) equals the HSMS baseline level (56 mV in this engine) - V_REF unchanged

| Config | R_ser [ohm] | trip 144 / 430 / 450 [W] | Vout 0.2/0.5/1/5/100 W @144 [mV] | @450 [mV] | D1 reverse peak [V] |
|---|---|---|---|---|---|
| S1 SMS7630-005LF + SMS7630-005LF clamp | 770 | 0.500 / 0.120 / 0.116 | 37 / 56 / 71 / 107 / 202 | 71 / 94 / 112 / 161 / 360 | 0.46 / 0.73 |
| S1b SMS7630-061 (0201) + SMS7630-005LF clamp | 779 | 0.498 / 0.113 / 0.110 | 37 / 56 / 71 / 106 / 200 | 71 / 94 / 112 / 160 / 355 | 0.45 / 0.72 |
| S2 SMS7621-005LF + SMS7621-005LF clamp | 819 | 0.503 / 0.188 / 0.190 | 23 / 56 / 84 / 129 / 202 | 59 / 104 / 127 / 174 / 334 | 0.55 / 0.80 |
| S3 SMS7630-005LF + SMS7621-005LF clamp | 2449 | 0.498 / 0.434 / 0.443 | 27 / 56 / 91 / 171 / 245 | 30 / 61 / 99 / 202 / 303 | 0.54 / 0.66 |
| S4 SMS7630-005LF + BAT15-03W clamp | 2104 | 0.498 / 0.411 / 0.419 | 28 / 56 / 85 / 137 / 196 | 32 / 64 / 100 / 166 / 250 | 0.44 / 0.56 |
| I1 BAT15-03W + BAT15-03W clamp | 1309 | 0.501 / 0.308 / 0.318 | 29 / 56 / 77 / 114 / 165 | 39 / 77 / 104 / 145 / 255 | 0.42 / 0.61 |
| I2 BAT62 + BAT15-03W clamp | no solution in 0.3-60 k | | | | |
| X1 HSMS-2850 + SMS7621 clamp (mixed, ref only) | 2472 | 0.503 / 0.466 / 0.475 | 27 / 56 / 90 / 167 / 239 | 29 / 58 / 95 / 197 / 296 | 0.53 / 0.65 |

### T4 trip at the fixed V_REF = 64.8 mV for E24 resistor choices

| Config | R_ser 2.2k: 144 / 430 / 450 W | R_ser 2.4k | R_ser 2.7k | HF R2 510 | HF R2 470 | HF R2 430 |
|---|---|---|---|---|---|---|
| B0 HSMS-2850 + HSMS-2860 (baseline) | 0.61 / 0.57 / 0.58 | 0.70 / 0.67 / 0.69 | 0.84 / 0.85 / 0.87 | 0.51 | 0.58 | 0.66 |
| I1 BAT15-03W + BAT15-03W clamp | 1.32 / 0.99 / 1.00 | 1.51 / 1.20 / 1.21 | 1.77 / 1.49 / 1.52 | 0.97 | 1.11 | 1.29 |
| S1 SMS7630-005LF + SMS7630-005LF clamp | 3.48 / 0.96 / 0.95 | 4.01 / 1.14 / 1.11 | 4.81 / 1.43 / 1.41 | 1.38 | 1.49 | 1.62 |
| S2 SMS7621-005LF + SMS7621-005LF clamp | 1.65 / 1.24 / 1.26 | 1.83 / 1.46 / 1.48 | 2.13 / 1.78 / 1.82 | 1.61 | 1.79 | 2.02 |
| S3 SMS7630-005LF + SMS7621-005LF clamp | 0.52 / 0.43 / 0.44 | 0.59 / 0.51 / 0.52 | 0.70 / 0.64 / 0.65 | 0.50 | 0.57 | 0.65 |
| S4 SMS7630-005LF + BAT15-03W clamp | 0.67 / 0.55 / 0.56 | 0.76 / 0.65 / 0.66 | 0.91 / 0.81 / 0.83 | 0.53 | 0.60 | 0.69 |

### T5 HF detector (R1 2.2k; as drawn R2 = 510 ohm), 1.8-54 MHz

| Config | Vout 0.2/0.5/1/5/100 W @14 MHz [mV] | 0.5 W at 1.8 / 14 / 28 / 54 MHz [mV] | R2 giving 56 mV (= HSMS VU level) | Vrev D1 100 W [V] |
|---|---|---|---|---|
| B0 HSMS-2850 + HSMS-2860 (baseline) | 32.4 / 64.3 / 101.0 / 188.3 / 273.0 | 64.4 / 64.3 / 64.1 / 63.7 | 451 | 0.60 |
| S1 SMS7630-005LF + SMS7630-005LF clamp | 23.2 / 41.2 / 57.5 / 97.1 / 193.2 | 41.2 / 41.2 / 41.2 / 41.1 | 1057 | 0.45 |
| S1b SMS7630-061 (0201) + SMS7630-005LF clamp | 23.2 / 41.2 / 57.5 / 97.1 / 193.2 | 41.2 / 41.2 / 41.2 / 41.1 | 1057 | 0.45 |
| S2 SMS7621-005LF + SMS7621-005LF clamp | 7.9 / 22.1 / 45.2 / 112.4 / 198.0 | 22.4 / 22.1 / 21.9 / 21.6 | 992 | 0.56 |
| S3 SMS7630-005LF + SMS7621-005LF clamp | 32.4 / 64.9 / 102.5 / 193.2 / 291.3 | 64.9 / 64.9 / 64.8 / 64.4 | 447 | 0.63 |
| S4 SMS7630-005LF + BAT15-03W clamp | 31.9 / 62.4 / 93.5 / 156.0 / 225.3 | 62.4 / 62.4 / 62.2 / 61.9 | 459 | 0.50 |
| I1 BAT15-03W + BAT15-03W clamp | 20.1 / 41.8 / 65.8 / 116.3 / 178.1 | 42.0 / 41.8 / 41.6 / 41.3 | 683 | 0.45 |
| X1 HSMS-2850 + SMS7621 clamp (mixed, ref only) | 32.4 / 64.4 / 101.2 / 189.0 / 285.5 | 64.4 / 64.4 / 64.3 / 63.9 | 450 | 0.63 |

### T6 temperature (indicative): trip power at fixed 27 C threshold, -20 / 0 / 27 / 45 / 60 C [W]

| Config | VU 100k | VU 330k | VU 1M | HF (R2 510, 100k) |
|---|---|---|---|---|
| B0 (R_ser 2200) | 1.25 / 0.72 / 0.50 / 0.68 / 1.40 | 0.94 / 0.55 / 0.50 / 0.72 / 1.50 | 0.72 / 0.47 / 0.50 / 0.73 / 1.54 | 1.33 / 0.76 / 0.50 / 0.60 / 0.91 |
| S3 (R_ser 2449) | 1.09 / 0.61 / 0.50 / 0.87 / 2.42 | 0.82 / 0.48 / 0.50 / 0.90 / 2.54 | 0.63 / 0.43 / 0.50 / 0.91 / 2.58 | 1.17 / 0.66 / 0.50 / 0.67 / 1.21 |
| S4 (R_ser 2104) | 0.94 / 0.55 / 0.50 / 0.99 / 3.34 | 0.70 / 0.44 / 0.50 / 1.05 / 3.57 | 0.54 / 0.39 / 0.50 / 1.07 / 3.64 | 1.14 / 0.64 / 0.50 / 0.76 / 1.64 |
| I1 (R_ser 1309) | 1.42 / 0.91 / 0.50 / 0.47 / 0.72 | 1.24 / 0.83 / 0.50 / 0.63 / 1.24 | 1.16 / 0.71 / 0.50 / 0.78 / 1.76 | 1.83 / 1.10 / 0.50 / 0.39 / 0.45 |

### T7 clamp: power into the 50 ohm load [dBm] (total incl. harmonics) for +20 / +26 / +29 dBm available (+20 dBm port screen only)

| Clamp (antiparallel) | 1.8 MHz | 28 MHz | 54 MHz | 144 MHz | 450 MHz | Vpk@+29 (max over f) [V] | Lead peak / positive mean @+29 [mA] | Dissipation per pair @+29 [mW] |
|---|---|---|---|---|---|---|---|---|
| HSMS-2860 pair (baseline) | 10.2 / 14.4 / 16.7 | 10.2 / 14.4 / 16.7 | 10.2 / 14.4 / 16.7 | 10.3 / 14.5 / 16.9 | 10.9 / 15.5 / 18.1 | 2.63 | 273.5 / 85.4 | 291.1 |
| SMS7630-005LF pair | 14.0 / 19.1 / 21.3 | 14.0 / 19.1 / 21.3 | 14.0 / 19.1 / 21.3 | 14.0 / 19.1 / 21.3 | 14.1 / 19.2 / 21.4 | 3.54 | 158.5 / 53.1 | 382.6 |
| SMS7630-061 0201 pair | 14.0 / 19.1 / 21.3 | 14.0 / 19.1 / 21.3 | 14.0 / 19.1 / 21.3 | 14.0 / 19.1 / 21.3 | 14.0 / 19.1 / 21.3 | 3.47 | 158.5 / 53.2 | 382.6 |
| SMS7621-005LF pair | 12.7 / 17.6 / 20.2 | 12.7 / 17.6 / 20.2 | 12.7 / 17.6 / 20.2 | 12.7 / 17.6 / 20.3 | 12.9 / 18.0 / 20.6 | 3.35 | 228.5 / 71.3 | 367.3 |
| SMS7621-005LF 2 pairs parallel | 10.0 / 14.2 / 16.6 | 10.0 / 14.2 / 16.6 | 10.0 / 14.2 / 16.6 | 10.0 / 14.3 / 16.7 | 10.2 / 14.6 / 17.0 | 2.19 | 137.2 / 42.9 | 144.4 |
| SMS7621-005LF 3 pairs parallel | 8.5 / 12.3 / 14.4 | 8.5 / 12.3 / 14.4 | 8.5 / 12.3 / 14.4 | 8.5 / 12.3 / 14.5 | 8.6 / 12.5 / 14.8 | 1.69 | 98.0 / 30.7 | 80.0 |
| BAT15-03W pair | 7.9 / 11.5 / 13.6 | 7.9 / 11.5 / 13.7 | 7.9 / 11.6 / 13.7 | 8.1 / 12.0 / 14.2 | 9.7 / 14.3 / 16.8 | 2.51 | 299.3 / 95.7 | 223.0 |
| BAT15-03W 2 pairs parallel | 5.7 / 8.5 / 10.2 | 5.7 / 8.5 / 10.2 | 5.7 / 8.5 / 10.2 | 5.8 / 8.7 / 10.5 | 6.7 / 10.5 / 12.8 | 1.62 | 159.8 / 50.4 | 79.2 |
| BAT62 pair | 18.6 / 24.5 / 27.5 | 18.6 / 24.5 / 27.5 | 18.6 / 24.5 / 27.5 | 18.6 / 24.5 / 27.5 | 18.6 / 24.5 / 27.5 | 7.45 | 58.5 / 19.1 | 216.6 |

### T8 clamp: RX insertion loss [dB] (small signal, -40 dBm) and IM3 (two tones -40 dBm each, 0.5 MHz apart)

| Clamp | IL 1.8 / 54 / 144 / 450 MHz [dB] | + fail-safe relay open contact (0.4 pF via 5 nH) 450 MHz [dB] | IM3 144 / 450 MHz at -40 dBm/tone [dBc] | IM3 at -20 dBm/tone [dBc] |
|---|---|---|---|---|
| HSMS-2860 pair (baseline) | 0.001 / 0.001 / 0.002 / 0.009 | 0.024 | -137 / -137 | -95 / 0 |
| SMS7630-005LF pair | 0.079 / 0.079 / 0.080 / 0.089 | 0.102 | -97 / -96 | -55 / -55 |
| SMS7630-061 0201 pair | 0.079 / 0.079 / 0.080 / 0.085 | 0.096 | -97 / -97 | -55 / -55 |
| SMS7621-005LF pair | 0.001 / 0.001 / 0.001 / 0.007 | 0.019 | -140 / -138 | -96 / -95 |
| SMS7621-005LF 2 pairs parallel | 0.001 / 0.002 / 0.004 / 0.024 | 0.045 | -134 / -131 | -90 / -89 |
| SMS7621-005LF 3 pairs parallel | 0.002 / 0.003 / 0.007 / 0.052 | 0.082 | -128 / -129 | -86 / -86 |
| BAT15-03W pair | 0.004 / 0.004 / 0.005 / 0.013 | 0.027 | -123 / -122 | -80 / -80 |
| BAT15-03W 2 pairs parallel | 0.008 / 0.008 / 0.011 / 0.041 | 0.065 | -116 / -116 | -74 / -74 |
| BAT62 pair | 0.000 / 0.001 / 0.004 / 0.037 | 0.053 | -146 / -148 | -105 / -103 |

Relay open contact alone, 450 MHz: 0.0036 dB.

### T9 fail-safe, unpowered state: NC relay closed (5 nH, 50 mohm) in parallel with the pair; power into the SDR [dBm] for +20 / +26 / +29 dBm

| Clamp | 1.8 MHz | 28 MHz | 54 MHz | 144 MHz | 450 MHz |
|---|---|---|---|---|---|
| HSMS-2860 pair (baseline) | -30.4 / -24.4 / -21.4 | -9.1 / -3.1 / -0.1 | -3.4 / 2.6 / 5.5 | 4.6 / 9.7 / 12.2 | 9.2 / 13.7 / 16.2 |
| SMS7621-005LF pair | -30.4 / -24.4 / -21.4 | -9.1 / -3.1 / -0.1 | -3.4 / 2.6 / 5.5 | 4.8 / 10.4 / 13.2 | 10.8 / 15.8 / 18.5 |
| SMS7621-005LF 2 pairs parallel | -30.4 / -24.4 / -21.4 | -9.1 / -3.1 / -0.1 | -3.4 / 2.5 / 5.5 | 4.5 / 9.7 / 12.3 | 9.0 / 13.4 / 15.8 |
| SMS7621-005LF 3 pairs parallel | -30.4 / -24.4 / -21.4 | -9.1 / -3.1 / -0.1 | -3.4 / 2.5 / 5.4 | 4.3 / 9.1 / 11.5 | 7.9 / 11.8 / 14.0 |
| BAT15-03W pair | -30.4 / -24.4 / -21.4 | -9.1 / -3.1 / -0.1 | -3.4 / 2.4 / 5.2 | 4.0 / 8.5 / 10.8 | 7.9 / 12.4 / 14.8 |
| BAT15-03W 2 pairs parallel | -30.4 / -24.4 / -21.4 | -9.1 / -3.1 / -0.1 | -3.4 / 2.3 / 4.9 | 3.4 / 7.0 / 8.8 | 5.8 / 9.5 / 11.7 |
| SMS7630-005LF pair | -30.4 / -24.4 / -21.4 | -9.1 / -3.1 / -0.1 | -3.4 / 2.6 / 5.5 | 4.7 / 10.6 / 13.5 | 11.4 / 17.0 / 19.5 |

### T10 HF clamp at +30 dBm available, 50 ohm source and load [SIM]

Maxima across the sampled frequencies for each model. RX loss is a separate AC calculation.

| Pairs | Model | Load [dBm] | Peak lead [mA] | Positive mean [mA] | Single package [mW] | Pair [mW] | RX loss [dB] |
|---|---|---|---|---|---|---|---|
| 2 | nominal | 10.84 | 180.0 | 56.3 | 48.1 | 96.1 | 0.0081 |
| 2 | high | 13.66 | 172.0 | 53.5 | 63.7 | 127.4 | 0.0008 |
| 2 | mixed | 12.08 | 224.5 | 71.3 | 70.0 | 140.1 | 0.0045 |
| 2 | lo25 | 9.54 | 182.7 | 57.3 | 42.1 | 84.2 | 0.0961 |
| 2 | typ25 | 11.85 | 177.4 | 55.4 | 53.4 | 106.7 | 0.0040 |
| 2 | hi25 | 11.20 | 179.7 | 55.9 | 49.5 | 99.0 | 0.0007 |
| 2 | spread25 | 10.39 | 205.6 | 67.6 | 54.0 | 108.0 | 0.0486 |
| 3 | nominal | 8.98 | 122.8 | 38.4 | 26.4 | 52.7 | 0.0126 |
| 3 | high | 11.75 | 118.7 | 36.9 | 35.1 | 70.2 | 0.0015 |
| 3 | mixed | 10.66 | 170.9 | 55.0 | 45.6 | 91.2 | 0.0052 |
| 3 | lo25 | 7.55 | 124.4 | 39.1 | 22.7 | 45.4 | 0.1442 |
| 3 | typ25 | 9.93 | 121.5 | 38.0 | 29.2 | 58.4 | 0.0064 |
| 3 | hi25 | 9.64 | 122.3 | 38.1 | 28.0 | 56.0 | 0.0014 |
| 3 | spread25 | 8.97 | 155.0 | 52.7 | 35.4 | 70.7 | 0.0493 |
| 4 | nominal | 7.81 | 93.2 | 29.2 | 17.4 | 34.9 | 0.0172 |
| 4 | high | 10.53 | 90.6 | 28.2 | 23.2 | 46.4 | 0.0024 |
| 4 | mixed | 9.70 | 139.6 | 45.5 | 33.6 | 67.2 | 0.0061 |
| 4 | lo25 | 6.27 | 94.3 | 29.6 | 14.8 | 29.7 | 0.1921 |
| 4 | typ25 | 8.71 | 92.4 | 28.9 | 19.2 | 38.4 | 0.0090 |
| 4 | hi25 | 8.70 | 92.7 | 28.9 | 18.9 | 37.9 | 0.0023 |
| 4 | spread25 | 8.11 | 128.6 | 44.9 | 27.0 | 54.1 | 0.0502 |
| 5 | nominal | 6.99 | 75.1 | 23.5 | 12.7 | 25.5 | 0.0220 |
| 5 | high | 9.67 | 73.3 | 22.8 | 16.9 | 33.9 | 0.0036 |
| 5 | mixed | 9.00 | 119.1 | 39.2 | 26.6 | 53.1 | 0.0073 |
| 5 | lo25 | 5.37 | 75.9 | 23.9 | 10.7 | 21.5 | 0.2400 |
| 5 | typ25 | 7.86 | 74.6 | 23.3 | 14.0 | 28.0 | 0.0118 |
| 5 | hi25 | 8.05 | 74.7 | 23.3 | 14.1 | 28.2 | 0.0035 |
| 5 | spread25 | 7.52 | 112.3 | 39.9 | 22.4 | 44.8 | 0.0513 |
| 6 | nominal | 6.38 | 62.9 | 19.7 | 9.9 | 19.8 | 0.0271 |
| 6 | high | 9.02 | 61.6 | 19.2 | 13.2 | 26.3 | 0.0050 |
| 6 | mixed | 8.46 | 104.5 | 34.7 | 22.0 | 44.0 | 0.0087 |
| 6 | lo25 | 4.69 | 63.6 | 20.0 | 8.3 | 16.6 | 0.2878 |
| 6 | typ25 | 7.21 | 62.5 | 19.6 | 10.9 | 21.7 | 0.0148 |
| 6 | hi25 | 7.57 | 62.5 | 19.5 | 11.1 | 22.3 | 0.0049 |
| 6 | spread25 | 7.09 | 101.1 | 36.5 | 19.4 | 38.8 | 0.0527 |

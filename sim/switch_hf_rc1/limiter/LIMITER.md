# HF input limiter for RF3 · offline comparison

**Decision [EST]** Keep the two-pair BAT15 population as the control. Test a two-stage BAT54S limiter with one catalog chip inductor and one resistor on a separate fixture. Keep the board release on hold. No schematic, board, manufacturing output or firmware has changed. The model covers the sample branch between TAP_HF and RF3_IN only. The main ANT–RADIO path, RXANT_SW, FS_NODE, power supervisor and relay are separate circuits.

## Fixture wiring

[EST] Use identical short launches and a solid reference plane on two isolated fixtures. For the control, follow the [rev 0.7 generator](../../../kicad/tools/rev07_design.py) with R501 and D801, D803, D804 and D805. For the new fixture omit R501 and its bypass trace. Populate only the following five parts. Put the first two packages on equal short paths and keep the second stage at the switch-side launch. Provide independent ground returns with close vias. Avoid copper that couples around the inductor.

| Part | First article [EST] | Connection |
|---|---|---|
| D1, D2 | [Nexperia BAT54S,215](https://assets.nexperia.com/documents/data-sheet/BAT54S.pdf), SOT-23, C47546 | Both packages at TAP_HF. Tie pins 1 and 2 together to the signal. Ground pin 3. |
| L1 | [TDK MLF1608DR12KTA00](https://product.tdk.com/en/search/inductor/inductor/smd/info?part_no=MLF1608DR12KTA00), 120 nH, 0603, C87517 | TAP_HF to MID |
| R1 | Yageo RC0603FR-071R5L, 1.5 Ω, 1%, 100 mW, 0603, C245932 | MID to RF3_IN |
| D3 | Same BAT54S as D1 and D2 | Tie pins 1 and 2 to RF3_IN. Ground pin 3. |

[DS] Nexperia table 2 shows two series diodes with a center tap. Joining the two outer pins makes an antiparallel pair. BAT54, BAT54A and BAT54C have different connections. Verify polarity and pin numbering against the part actually ordered. [EST] The first stage shunts most of the excess current. L1 and R1 reduce the current sent to the final clamp. The inductor also compensates part of the diode capacitance in receive. It is a standard assembled component, with no custom winding or selection by hand. [SIM] The [standalone SPICE deck](split120r.cir) uses separate RF loss and resistor elements.

## Comparison

[SIM] Local source and load are 50 Ω. Output is total average power in the load, including harmonics. The [architecture](../../../docs/architecture.md) calls for at most +10 dBm with +30 dBm available, with continuous survival still to be demonstrated. The earlier [rev 0.7 port check](../../../docs/spec/rev07-main-schematic-spec.md) at +29 dBm tests a different limit. The [PE42540 data sheet](https://psemi.com/pdf/datasheets/pe42540ds.pdf) requires frequency, temperature, switching state and termination checks. The local load has no power-state model.

[SIM] The first three columns below use only the common nominal case across 1.8–54 MHz. The final column is a diagnostic maximum in the [main sweep](limiter_cw.csv). Models and coverage differ between designs. Combined sensitivities are reported separately. Each maximum is taken independently.

| Circuit | Peak load level at +30 dBm | Max RX loss | Min return loss | Highest load level in main sweep |
|---|---:|---:|---:|---:|
| ref2 · four BAT15 | +10.84 dBm | 0.008 dB | 39.82 dB | +13.65 dBm |
| ref6 · twelve BAT15 | +6.38 dBm | 0.027 dB | 30.30 dB | +9.02 dBm |
| s3 · three BAT54S in parallel | +7.78 dBm | 0.866 dB | 7.63 dB | +10.02 dBm |
| s3t68 · three BAT54S between two inductors | +7.67 dBm | 0.176 dB | 20.60 dB | +9.90 dBm |
| p1 · two PMEG4005CEA | +6.41 dBm | 2.123 dB | 4.18 dB | +7.54 dBm |
| hybrid47 · two BAT54S, one BAT15 pair, two inductors and a resistor | +6.49 dBm | 0.308 dB | 27.79 dB | +9.20 dBm |
| split120 · two stages, inductor only | +6.83 dBm | 0.220 dB | 17.64 dB | +9.25 dBm |
| **split120r · two stages with L1 and R1** | **+6.01 dBm** | **0.376 dB** | **16.76 dB** | **+8.48 dBm** |
| trim · two stages and two inductors | +6.01 dBm | 0.320 dB | 31.36 dB | +8.46 dBm |

[SIM] Additional checks for split120r follow.

* [Combined cases](limiter_stack.csv) reached **+9.50 dBm** at 1.8 MHz, +30 dBm available and 50 Ω. The highest value at +31 dBm was +9.92 dBm. The small margin can be lost to real component and layout variation. With a 25 Ω load the main sweep reached +11.11 dBm at +30 dBm available. The corresponding peak voltage is lower than at 50 Ω. Compare power only at the specified reference impedance. Actual switch impedances need measurement.
* [Small signal](limiter_rx.csv) and combined cases show the principal trade-off. The extreme hot, double-capacitance sensitivity gives **1.54 dB** maximum loss and **8.54 dB** minimum return loss. This is a deliberately stressed fit. The increased loading could affect the directional sample and detector. The original low-capacitance bank is the reference for receiver quality.
* [Two-tone check](limiter_im3.csv) at 50 and 50.5 MHz with −20 dBm available per tone gives −65.81 dBc for split120r and −74.14 dBc for ref2 in the nominal fits. A larger unwanted product can mask a weak station. The numerical step check across all pairs of runs differed by at most 0.14 dB. Unmodelled core nonlinearity and diode charge storage limit absolute accuracy.
* [Turn-on](limiter_edge.csv) at +30 dBm available used 10, 100 and 1000 ns voltage ramps with 0° and 90° starting phases. At 50 Ω the largest nominal peaks were 1.029 V for ref2 and 0.526 V for split120r. Corresponding maxima of energy in the first microsecond were 12.18 and 3.97 nJ. The cold, higher-VF case reached 0.804 V and 8.88 nJ for split120r. The lightly loaded 1 MΩ termination is a sensitivity check. It cannot represent an unpowered PE42540 or a disconnected antenna.
* Across main and combined +30 dBm runs at 50 Ω, the largest lead peak was 232.3 mA rounded up, maximum package dissipation 124.6 mW, maximum mid-branch RMS current 84.8 mA and estimated R1 dissipation up to 10.8 mW. [DS] Nexperia tables 5 and 6 specify 300 mA repetitive peak under defined duty and temperature conditions, 250 mW total under stated board conditions at 25 °C and up to 500 K/W. [EST] A package dissipating 125 mW at that thermal resistance could rise about 63 °C. Verify junction and solder temperatures with all packages active. RF lead currents include displacement current. No thermal or repetitive-pulse rating is inferred here.

## Limits and reproduction

[EST] The [script](limiter.py) specifies every component and combination. RF15 uses the [earlier BAT15 fits](../../vu/skyworks/RESULTS.md). S54 uses approximate exponential plus series resistance fits to [Nexperia table 7 and figures 1 and 3](https://assets.nexperia.com/documents/data-sheet/BAT54S.pdf). P40 uses [PMEG4005CEA](https://assets.nexperia.com/documents/data-sheet/PMEG4005CEA.pdf) as a higher-capacitance current-capable comparison. Neither fit is a manufacturer model. Extrapolation, transition time, nonlinear capacitance, via and package inductance, mismatched junctions inside one package, ferrite behaviour, bias, self-heating and coupling all require bench verification.

[EST] Main cases vary higher VF, pair mismatch, which stage has higher VF, capacitance and selected temperature, inductance and loss values separately. The combined cases in STACK also exercise ±10% inductance, effective mid resistance from 1.685 to 4.3 Ω, −20 to +60 °C and up to twice the nominal capacitance. These points do not bound production variation or constitute a probability distribution. The nominal series model is 1.5 Ω plus 1 Ω effective loss. The latter is an RF estimate, separate from the [DS] TDK DC resistance. Check actual Q, complex impedance, temperature and linearity of the mounted inductor across HF.

[SIM] Use ngspice 47, Python 3, NumPy 2 and SciPy in this directory. The programs overwrite their own CSV results. The CW simulation checks currents independently against the source and load, and checks real power against the summed pair and resistor losses. The tests also compare with the corrected historical reference and double the time resolution on selected cases.

```sh
python3 -B limiter.py
python3 -B limiter_im3.py
python3 -B limiter_edge.py
python3 -B -m unittest -v test_limiter
ngspice -b split120r.cir
```

## Before layout selection

1. [EST] Keep the receiver disconnected. Compare the two terminated fixtures with a calibrated VNA at low level. Measure insertion loss, return loss, changes in coupler directivity, detector threshold and two-tone spurs. Include bypass through a calibrated reference fixture. Inspect within-lot and between-lot variation.
2. [EST] Remove the VNA before power tests. Use rated loads, protected measurement inputs, a calibrated source, independent cutoff and temperature monitoring. Establish safe stop limits before raising level. Measure both clamp nodes and the actual receiver jack independently. Verify steady state, onset, loss of either rail, relay bounce, reset, TX hold and both RX selections under the [existing protection plan](../../../docs/reviews/2027-01-01-switch-hf-rc1-protection.md).
3. [EST] Reject the new network if it impairs weak-signal reception, directivity or receiver safety. Revisit the low-capacitance control and the alternate matching network before changing the PCB. These calculations grant no TX rating and no permission to attach an SDR.

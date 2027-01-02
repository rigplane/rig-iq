# RC1-D coupled HF screen

**[EST] Keep the receiver disconnected.** Advance SEND must establish isolation before RF. The [protection procedure](../../docs/reviews/2027-01-01-switch-hf-rc1-protection.md) requires protected measurements of the real switch, contacts, time to isolation and energy delivered to the receiver jack. These fixed-state simulations grant no receiver, repetitive peak or continuous transmit rating.

## Sample network and coupling

[EST] The [RC1-D assembly](../../kicad/switch-hf-rc1/design.py) has 8.2 Ω from TAP_RAW to TAP_MID, 390 Ω to ground at TAP_MID and 8.2 Ω to TAP_HF. R305 and six antiparallel BAT15 pairs are at TAP_HF. FS_NODE retains two pairs. The FWD termination is 200 Ω in parallel with three 210 Ω parts. R612 is 18 kΩ. The earlier RC1-C decks and CSVs remain available at commit `ceb2cc4`.

[EST] The conducting limiter changes the raw voltage shared with FWD. Series resistance reduces this interaction and the shunt trims the small-signal mismatch. A single inductor offering 16.4 Ω reactance at 1.8 MHz would present about 492 Ω at 54 MHz. A tuned design would require separate broadband matching work.

[SIM] In the [pad comparison](coupled_compare.csv), all candidates have twelve TAP diodes. Pad loss is for the resistors alone in 50 Ω. Lead peaks and R601 losses use 1.8 MHz, 100 W incident, 150 Ω, a terminated selector and mixed pairs. Detector troughs use 54 MHz, 16.67 Ω, RX conducting, nominal BAT15 fits and nominal coupling. Compare the 0.5 W column with 73.33 mV and the weak cold 4 W column with 90.94 mV.

| R806 / R807 / R808, Ω | Loss, dB | Lead peak, mA | R601, mW | 0.5 W, mV | 4 W, mV |
|---|---:|---:|---:|---:|---:|
| Direct | 0.00 | 58.3 | 108.7 | 67.94 | 75.16 |
| 10 Ω series only | 0.83 | 50.4 | 85.5 | 83.83 | 89.25 |
| 2.87 / 432 / 2.87 | 1.00 | 52.9 | 94.1 | 76.35 | 83.97 |
| 4.32 / 287 / 4.32 | 1.51 | 50.4 | 88.3 | 79.61 | 87.26 |
| 6.8 / 390 / 6.8 | 1.72 | 47.2 | 79.8 | 86.25 | 92.25 |
| **8.2 / 390 / 8.2** | **1.94** | **45.6** | **75.7** | **89.22** | **94.55** |
| 8.45 / 143 / 8.45 | 2.97 | 43.8 | 75.7 | 86.09 | 94.01 |

[SIM] Moving from 6.8 Ω to 8.2 Ω arms costs 0.226 dB of pad loss. In the [current-sharing study](coupled_sharing.md) the largest near-total-reflection startup peak in the refined hot cases falls from 110.75 to 106.53 mA. The 8.2 Ω pad return loss is 21.80 dB. The [linearized full path](coupled_ac.csv) gives ANT to J1001 of −22.204 to −22.181 dB and minimum directivity of 38.77 dB with ideal windings. Apply the [assembled-board screen](README.md) separately.

## Detector and receiver exposure

[SIM] [Selected transients](coupled.csv) at 54 MHz, SWR 3, 16.67 Ω and nominal BAT15 fits use a conducting selector and bypass with the shunt open. Trough is the minimum detector voltage over the final four cycles. Crest includes startup.

| Incident W | Detector | Coupling shift, dB | Trough / crest, mV | Rising trip, mV | J1001, dBm |
|---:|---|---:|---:|---:|---:|
| 0.5 | Nominal | 0 | 89.22 / 101.80 | 73.33 | −3.44 |
| 0.5 | Cold | 0 | 48.92 / 62.79 | 73.33 | −1.80 |
| 4 | Weak cold | 0 | 94.55 / 116.68 | 90.94 | +1.68 |
| 4 | Weak cold | −1 | 86.20 / 107.89 | 90.94 | +1.45 |
| 6 | Weak cold | −1 | 100.94 / 123.41 | 90.94 | +1.84 |

[SIM] Doubling duration and step density at 4 W and −1 dB changes the trough by less than 0.01 mV. The envelope still crosses the threshold in both directions. With RX still conducting at 100 W, 150 Ω and high forward-drop fits, the load reaches +4.85 dBm. These are exposure examples while controls remain fixed.

[EST] Retain R701 at 49.9 kΩ pending pickup and false-trigger measurements. Substituting 68 kΩ in the [reference calculation](detector_sweep.py) would lower nominal and weak rising thresholds to 56.37 and 72.87 mV [SIM]. That still leaves the cold 0.5 W trough below nominal trip. With the low rail, adverse divider, low output at ground, −8 mV offset and half of 14 mV hysteresis, settled falling threshold would drop from 42.68 to 27.55 mV [SIM]. Measure release and repeated crossings near threshold.

## Reproduction

[SIM] From this directory with Python 3 and ngspice 44.2, run

```sh
python3 -B coupled.py > coupled.csv
python3 -B coupled.py --compare > coupled_compare.csv
python3 -B coupled.py --ac > coupled_ac.csv
python3 -B coupled_sharing.py > coupled_sharing.csv
python3 -B -m unittest -v test_coupled test_coupled_sharing
```

- [EST] Source impedance is 50 Ω. The ideal lossless transformers impose RADIO − ANT = −k × TAP_RAW and TAP_RAW − FWD = k × RADIO with reciprocal winding currents. Both ratios use k = 0.1 scaled by the stated coupling change. A series R, RL or RC realizes the requested ANT reflection at the fundamental. Phase is the reflection phase in degrees. There is no independent detector drive or added leakage correction.
- [EST] The [detector model](../../docs/reviews/hf-detector.md) supplies diode, temperature, passive and threshold cases. All four FWD resistors move together by ±1% at the stressed endpoints. The [RF15 fits](limiter/LIMITER.md) use one nominal pair and the remaining pairs at higher forward drop in the mixed case. The switch presents 50 Ω in tx and 1 MΩ in the open sensitivity check. In rx a 2 Ω path connects the banks and C1003 feeds a 50 Ω jack. Blank jack fields indicate an omitted path.
- [SIM] A zero-phase sine starts into discharged capacitors. Lead and envelope peaks include startup. RMS quantities, trough and mean instantaneous diode power use the last four cycles. The 10 Ω single-resistor equivalent uses equal halves and no shunt. Direct uses a 1 mΩ link. AC uses a 0.1 MHz grid from 1.8 to 54 MHz with the opposite port matched.
- [EST] Use `--tap-count 4` or `--r612 22000` to isolate population effects with RC1-D termination. The [phase, dissipation and ADC checks](coupled_sharing.md) distinguish the SWR 3 screen from the near-total-reflection fault. Actual isolation, gain, powered-off behavior, timing, contact bounce, trace coupling, magnetic losses and thermal feedback remain outside this model.

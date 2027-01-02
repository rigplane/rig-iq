# RC1-C coupled HF screen

**[EST] Keep the receiver disconnected.** Advance SEND must establish isolation before RF. A detector trip cannot establish the level or energy delivered before isolation. The [protection procedure](../../docs/reviews/2027-01-01-switch-hf-rc1-protection.md) requires protected measurements on actual hardware. These fixed-state simulations grant no receiver, repetitive peak or continuous transmit rating.

## Sample network

[EST] Fit R806 from TAP_RAW to TAP_MID, R807 from TAP_MID to ground, and R808 from TAP_MID to TAP_HF. Keep the BAT15 bank and R305 at TAP_HF. The conducting bank changes the raw voltage shared with the forward sample. Separating the nodes with series resistance reduces that interaction. A shunt resistance trims the small-signal mismatch. A lone series inductor with 13.6 Ω reactance at 1.8 MHz would present about 408 Ω at 54 MHz [EST, proportional to frequency]. A tuned solution would need a separate broadband matching study.

[SIM] The [comparison](coupled_compare.csv) uses SWR 3. Current and R601 loss are at 1.8 MHz, 100 W incident, 150 Ω, terminated selector and mixed diode pairs. Trough voltages use 54 MHz, 16.67 Ω, conducting RX path, nominal BAT15 fits, and nominal coupling. Compare the 0.5 W column to 73.33 mV and the 4 W weak cold column to 90.94 mV. Pad loss is for the resistors alone in 50 Ω.

| R806 / R807 / R808, Ω | Loss, dB | BAT15 lead peak, mA | R601, mW | 0.5 W, mV | 4 W, mV |
|---|---:|---:|---:|---:|---:|
| Direct | 0.00 | 120.3 | 105.0 | 72.51 | 77.68 |
| 10 Ω series only | 0.83 | 100.6 | 82.2 | 86.31 | 89.88 |
| 2.87 / 432 / 2.87 | 1.00 | 106.6 | 90.8 | 79.32 | 85.19 |
| 4.32 / 287 / 4.32 | 1.51 | 100.3 | 85.1 | 81.87 | 88.00 |
| **6.8 / 390 / 6.8** | **1.72** | **92.8** | **76.7** | **87.80** | **92.38** |
| 8.45 / 143 / 8.45 | 2.97 | 84.2 | 72.9 | 86.65 | 93.72 |

[SIM] RC1-C has the lowest loss among the tested networks clearing both trough checks. Its pad return loss is 24.44 dB. The [linearized full path](coupled_ac.csv) gives ANT to J1001 of −21.965 to −21.953 dB, versus about −23.21 dB for the largest pad. Minimum directivity is 32.13 dB with ideal windings. This includes detector loading. Compare [measured pairs and assembled boards](README.md) separately.

## Detector and receiver exposure

[SIM] In the [selected cases](coupled.csv) at 54 MHz and 16.67 Ω, 0.5 W at nominal temperature produces −2.95 dBm at J1001 with RX conducting. At −20 °C, the same power produces −1.70 dBm while the envelope peaks at only 59.02 mV. With weak cold parts and coupling reduced by 1 dB, 4 W produces +1.84 dBm and a trough of 84.03 mV, below the 90.94 mV threshold despite a 105.57 mV crest. Doubling duration and step density changes this trough by less than 0.01 mV. At 6 W the trough is 98.72 mV. With RX still conducting at 100 W, 150 Ω and high forward-drop fits, the load reaches +6.41 dBm. These are examples of exposure while contacts remain in bypass.

[EST] Retain R701 at 49.9 kΩ pending pickup and false-trigger measurements. Substituting 68 kΩ in the [reference calculation](detector_sweep.py) would lower nominal and weak rising thresholds to 56.37 and 72.87 mV [SIM]. That still exceeds the 45.42 mV cold trough at 0.5 W. With the low rail, adverse divider, low output at ground, −8 mV offset and half of 14 mV hysteresis, settled falling threshold would drop from 42.68 to 27.55 mV [SIM]. Measure release and repeated crossings near threshold.

## Stress and limits

[SIM] Independent maxima in coupled.csv are 103.49 mW for R601, 1.827 W total in R301–R304, and 103.26 / 5.09 / 97.32 mW for R806 / R807 / R808, rounded up. DIV_HF reaches 120.82 mV rounded up. Applying the [existing offset and gain estimate](../../docs/reviews/hf-detector.md) gives about 2.88 V at the ADC. The largest individual TAP diode average dissipation is 23.55 mW. At 54 MHz, +1 dB coupling, mixed pairs and a lightly loaded switch port, modeled peak lead current reaches 112.23 mA at 0° and 129.10 mA at 270° including startup. [DS] [Infineon BAT15-03W table 2](https://www.infineon.com/assets/row/public/documents/24/49/infineon-bat15-03w-ds-en.pdf) lists 110 mA forward current and 100 mW total at a solder point up to 78 °C. The lead peaks include displacement current. [SIM] At 270°, doubling step density in the [pad comparison](coupled_compare.csv) gives 129.10 mA for RC1-C and 117.59 mA even for the largest pad. [EST] Obtain applicable waveform limits, characterize current sharing, and check solder and winding temperatures through thermal equilibrium before assigning any rating.

## Reproduction

[SIM] From this directory with Python 3 and ngspice, run

```sh
python3 -B coupled.py > coupled.csv
python3 -B coupled.py --compare > coupled_compare.csv
python3 -B coupled.py --ac > coupled_ac.csv
python3 -B -m unittest -v test_coupled
```

- [EST] The source impedance is 50 Ω. The ideal lossless transformers impose RADIO − ANT = −k × TAP_RAW and TAP_RAW − FWD = k × RADIO, with reciprocal winding currents. Both ratios use k = 0.1 scaled by the specified coupling change. A series R, RL or RC realizes the requested ANT reflection at the fundamental. Phase is the reflection phase, measured in degrees. There is no additional independent detector drive or leakage correction.
- [EST] The [detector model](../../docs/reviews/hf-detector.md) supplies the diode, temperature, passive and threshold cases. The [RF15 fits](limiter/LIMITER.md) use two antiparallel pairs per bank. Mixed uses one nominal pair and one higher forward-drop pair. The switch presents 50 Ω in tx and 1 MΩ in the open sensitivity check. In rx a 2 Ω path connects the two banks, then C1003 feeds the 50 Ω jack. Blank jack fields indicate an omitted path. These simplifications exclude actual switch isolation, powered-off behavior, timing, gain, contact bounce, parasitic coupling, core loss and thermal feedback.
- [SIM] A zero-phase sine starts into discharged capacitors. Lead and envelope peaks include startup. RMS quantities, trough and mean instantaneous diode power use the last four complete cycles. The 10 Ω single-resistor equivalent is split into two equal halves with no shunt. Direct uses a 1 mΩ link. AC uses a 0.1 MHz grid from 1.8 to 54 MHz. Each port is driven separately with the opposite port matched.

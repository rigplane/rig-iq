# rig-iq Switch HF RC1-E · lab candidate

**Hold fabrication.** The [layout](../../kicad/switch-hf-rc1/README.md) retains RC1-D copper and footprints. Only three fitted resistors, identity text and control firmware changed. Both independent reviews found the small-signal budget critical. A working earlier board with hand-wound transformers is available. Preserve it. No new hardware has been measured.

## Why change the pad

[EST] Fit R806 and R808 as CRCW120615R0FKEAHP, R807 as 1206W4F1001T5E. The engineering map is identical on all units. The sample network is downstream of the coupler. Its insertion loss does not describe ANT to RADIO loss.

[SIM] The [comparison](../../sim/switch_hf_rc1/echeck.csv) uses a 50 Ω reference at both pad ports. A is the minimum wanted ANT→J1001 signal over 523 frequencies in bypass. The fault column uses 100 W incident, 54 MHz, reflection magnitude 0.99 at 28°, a 1 MΩ selector, +1 dB common coupling, the lower-forward-voltage pair at Y = 29.25 mm and 0.80 nH/mm. Each value is the peak of a single package. This is an artificial mismatch case. Do not recreate it on the bench.

| R806 / R807 / R808 (Ω) | Pad loss (dB) | Pad return loss (dB) | A (dB) | Fault (mA) |
|---|---:|---:|---:|---:|
| 8.2 / 390 / 8.2 (D) | 1.944 | 21.80 | −22.203 | 112.02 |
| 10 / 390 / 10 | 2.227 | 19.40 | −22.486 | 106.73 |
| 13 / 620 / 13 | 2.438 | 15.50 | −22.695 | 99.97 |
| 15 / 1000 / 15 (E) | 2.557 | 13.70 | −22.812 | 96.19 |
| 15 / 2000 / 15 | 2.419 | 13.21 | −22.674 | 96.73 |

[EST] E trades wanted signal and matching for reduced sampled peak. The alternate shunt gains only 0.138 dB [SIM] and worsens pad return loss. Measure the SDR return separately. The [BAT15-03W current curve](https://www.infineon.com/assets/row/public/documents/24/49/infineon-bat15-03w-ds-en.pdf) is for DC and depends on solder point temperature [DS]. A computed transient below 110 mA is no qualification. Keep the [D disposition](hf-rc1d.md) on assembly, power, interlock, stability and contact checks.

## Correlate with the available board before freezing E

[MEAS] On the [reference board](../bringup-rev06.md) before the additional output diodes, powered A at 54 MHz was −21.05 dB. The [saved copper](../../kicad/rig-iq/rig-iq.kicad_pcb) connects T1.4 and T2.1 directly to U1.23. U1.13 feeds J4 through C5. No series sample pad is present. After the J4 change A was −21.48 dB. Keep the records separate.

[SIM] The [sensitivity sweep](../../sim/switch_hf_rc1/etransfer.csv) gives minima of −20.264 dB with the pad removed and −22.812 dB with E. Both use the same ideal windings and 2 Ω series path. That leaves 0.188 dB above the proposed −23 dB floor. A common coupling error of −0.2 dB reduces E to −23.010 dB. With 6 Ω total series resistance instead, it reaches −23.083 dB even at nominal coupling. These are sensitivity values. No switch, windings or contact losses have been de-embedded. [EST] Applying only the modeled 2.55 dB difference to the older board gives roughly −23.6 dB. It flags a likely miss, with a different stack, termination, gain relay and limiter on E. Do not count the old switch loss twice.

[EST] Use [three small-signal sweeps](../../sim/switch_hf_rc1/VNA.md) on the intact board. Confirm actual J4 population and use the same calibration planes. Separate repeatability from the remaining signal margin. Correlate with the vendor's actual pair on a terminated fixture before locking the receiver budget. An unchanged through line or a deep rejection null alone cannot clear A. Resolve any measured miss while keeping the agreed protection and loss criteria. Do not silently relax either limit.

## Protection and measurement gates

- [SIM] The [712 routed cases](../../sim/switch_hf_rc1/etrace.csv) include the previous four stress cases across six locations and three inductances, a 15° sweep of both hot corners at two locations and a finer local sweep. Peaks are 57.47 mA at SWR 3 and 96.19 mA at reflection magnitude 0.99. The [96 additional cases](../../sim/switch_hf_rc1/ecopper.csv) add the 5.40349 mm feed, 2.9925 mm selector extension, distributed 0.25/1 nH ground-return scenarios and three selector loads. Peaks reach 57.67 and 96.65 mA. The largest RF3 magnitude is 0.665 V. Only selected phases were repeated with the extended geometry. This is a series model with fixed switch states. It omits extracted coupling, nonlinear magnetics, transmission-line reflections and actual device dynamics.
- [SIM] In the [128 thermal cases](../../sim/switch_hf_rc1/epower.csv) at 0° the largest R806/R808 average losses are 147/142 mW at SWR 3 and 575/557 mW near full reflection. Verify effective thermal resistance on the actual lands. Include R301–R304, T302, detector, diodes and enclosure in the measurements. Define duty cycle, reflected power, ambient and temperature cutoffs before any power test.
- [SIM] [120 cold cases](../../sim/switch_hf_rc1/ephase.csv) cover 54 MHz, SWR 3, −1 dB coupling, 24 phases spaced 15° apart and a conducting bypass. At 0.5, 1 and 2 W, none of the crests reaches the 90.94 mV threshold. At 4 W the lowest trough is 93.27 mV at 45°, a margin of 2.33 mV. At 6 W the lowest trough is 109.67 mV. These fixed-state detector values do not predict switching time. The selected 100 W stuck-RX bypass example reaches +4.58 dBm into 50 Ω. Require advance SEND. Keep the receiver disconnected.
- [PUB] The [bench image](../../firmware/RC1C.md) now checks the USBPD reset, clock, thresholds and GPIO configuration on every pass. PC14 is HOLD_FB and PC15 is RF_FB. USB FS preserves these settings in the pinned source. [SIM] Five injected readback faults dropped all requests in the host harness. The interrupt sweep and 120 input / 72 USB transitions passed again. [EST] Confirm electrical levels, actual contact closure and the hardware inhibit timing on the first sample.
- [SIM] KiCad export of the refilled board passed schematic parity and all enabled DRC and ERC checks. All 533 defined pins on 91 nets agree. The [export validator](../../kicad/switch-hf-rc1/check_export.py) matched 179 fitted references, sides, packages, values, origins and angles. [EST] The assembler must confirm stack, impedance, via fill, aperture, feeder angles, tolerances, header and SMA operations. Confirm winding carrier, polarity and isolation. Panel tooling and coupons are open. Keep manufacturing outputs on hold.

## Reproduce

[SIM] In the [simulation directory](../../sim/switch_hf_rc1) with Python and ngspice 44.2, use the following commands. Capture data in scratch files before replacing any record.

```sh
python3 -B candidate_e.py route > etrace.new.csv
python3 -B candidate_e.py heat > epower.new.csv
python3 -B candidate_e.py exposure > echeck.new.csv
python3 -B candidate_e.py copper > ecopper.new.csv
python3 -B phase_e.py > ephase.new.csv
python3 -B transfer_e.py > etransfer.new.csv
python3 -B -m unittest discover
```

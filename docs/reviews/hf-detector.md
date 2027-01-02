# HF forward detector and unpowered inputs

**Historical calculation.** See the [revised board review](hf-rc1d.md) and [latest assembly](../../kicad/switch-hf-rc1/README.md) before using these values.

[EST] The independent-source stress values below describe the previous screen. Use the [coupled study](../../sim/switch_hf_rc1/coupled.md) for loading and dissipation. R601 is now 820 Ω, 0.5 W in 1206.

**Lab candidate. Keep the SDR disconnected.** [SIM] At 25 °C this circuit detects a sustained 0.5 W carrier at all three test frequencies. At −20 °C it misses that level at 54 MHz. Require advance SEND and protected receiver-port measurements. The transmitter can deliver significant energy before the detector trips, or stay below threshold indefinitely.

## Assembly

[PUB] Skyworks lists the former D601 and D602 in [LTB10603](https://www.skyworksinc.com/-/media/SkyWorks/Documents/Products/LTB/LTB10603_Woburn.pdf) and [EOL10606](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8920/EOL_10606.pdf). The [HF generator](../../kicad/switch-hf-rc1/detector.py) changes the detector only on RC1. The three devices below had JLC assembly stock at the engineering check [PUB, 2027-01-02]. Recheck exact manufacturer, suffix and stock before release.

| Device | Part and assembly ID [PUB] | Connection [DS] |
|---|---|---|
| D601 | Nexperia [BAS70-04,215](https://assets.nexperia.com/documents/data-sheet/BAS70-04.pdf) · [C389351](https://jlcpcb.com/partdetail/C389351) | SOT-23 series pair. Tie 1 (A1) and 2 (K2) to N_HF, 3 (K1/A2) to ground for antiparallel limiting. |
| D602 | onsemi [RB751S40T1G](https://www.onsemi.com/pdf/datasheet/rb751s40t1-d.pdf) · [C232576](https://jlcpcb.com/partdetail/C232576) | SOD-523 case 502 style 1. **Cathode band to pad 1 OUT_HF**, anode to pad 2 N_HF. The lead-free dot has no polarity meaning. Retire the old anode-mark instruction. |
| U701 | TI [TLV7011DCKR](https://www.ti.com/lit/ds/symlink/tlv7011.pdf) · [C193688](https://jlcpcb.com/partdetail/C193688) | SC70-5 push-pull. Pins 1–5 are CMP_HF_N, GND, REF_HF (+), OUT_HF (−), 3V3D. Rising RF drives the output low. |

[PUB] D602 pad 1 is on the right viewed from above at the [saved placement](../../kicad/switch-hf-rc1/placement.csv). The generic pads are 0.60 × 0.70 mm on 1.40 mm centers. [DS] The onsemi drawing recommends 0.48 × 0.40 mm on 1.32 mm centers. Check stencil apertures, solder volume and feeder rotation with the assembler. Inspect the band and verify a positive TP601 envelope on every board.

## Threshold and response

[EST] R601/R602 move from 2.2 kΩ / 510 Ω to 820 Ω / 2.2 kΩ to recover sensitivity with the higher junction capacitance. R701/R702 remain 49.9 kΩ / 1 kΩ. For a 3.3 V rail the unloaded divider is 64.83 mV. Its Thévenin resistance plus R703 is 1.980 kΩ. With R705 at 1 MΩ and ideal output levels, U701.3 settles at 71.23 mV in RX and 64.70 mV in TX. The immediate external step is only 3.30 mV while C701 holds V_REF. The rest settles with about 98 µs time constant.

[DS] TLV7011 sections 6.8–6.9 specify ±8 mV offset and 1.2–14 mV internal hysteresis, typically 4.2 mV, at mid-supply. [EST] Half that typical hysteresis gives a 73.33 mV rising threshold and 62.60 mV settled falling threshold. The immediate nominal hysteresis is about 7.50 mV. [SIM] Near 0.5 W at 54 MHz the ripple is 12.53 mV peak-to-peak, yet the trough is 15.70 mV above nominal trip. Closer to trip, expect possible repeated crossings. Include RF pickup, slow ramps and relay noise in the hold/retrigger tests.

[SIM] The table compares the initial RC1 population at `889ddc7` and the revised circuit. Each bracket spans the forward powers below and above continuous threshold crossing. Time is the last crossing with all final troughs above the rising threshold. This excludes comparator, logic, switch and relay delays.

| MHz | Initial bracket, W | Revised bracket, W | Revised OUT_HF min / mean / max at 0.5 W, mV | Time at 0.5 W, µs | Weak cold bracket, W |
|---:|---:|---:|---:|---:|---:|
| 1.8 | 0.586–0.594 | 0.133–0.141 | 140.5 / 148.0 / 156.9 | 0.122 | 2.711–2.719 |
| 14.1 | 0.500–0.508 | 0.148–0.156 | 138.2 / 145.3 / 152.9 | 0.288 | 2.813–2.820 |
| 54 | 0.516–0.523 | 0.406–0.414 | 89.0 / 95.2 / 101.6 | 2.943 | 4.406–4.414 |

[DS] TLV7011 high-to-low delay is typically 260 ns at 5 V, 100 mV overdrive and 15 pF load. Allow for its 20 µs typical startup before trusting the output. Measure at the actual rail and near-ground inputs, especially at low overdrive. For a faster trial, [TLV9031DCKR](https://www.ti.com/lit/ds/symlink/tlv9031.pdf) has the same pin map and 100 ns typical falling delay under those test conditions. Recheck hysteresis, timing and availability before any substitution.

## Power and ADC

[DS] The former [MCP6561](https://ww1.microchip.com/downloads/en/DeviceDoc/MCP6561-1R-1U-2-4-1.8V-Low-Power-Push-Pull-Output-Comparator-DS20002139E.pdf) limits differential input to the supply span. A passive detector remains live during supply loss. TLV7011 section 6.1 allows inputs from −0.3 to 6 V relative to ground independently of VCC. The [TLV9002](https://www.ti.com/lit/ds/symlink/tlv9002.pdf) differential absolute limit is supply span plus 0.2 V.

[EST] R603/R612 divide only the buffer input by 22/122, keeping full swing at U701. R609/R610 set a gain of 23, giving 4.15 V/V overall versus 10.1 previously. [SIM] In the tested 100 W cases the largest passive OUT_HF crest is 619.5 mV rounded up. DIV_HF peaks at 111.8 mV. With the unpowered inverting input at ground and high-impedance inputs, this leaves 88 mV differential margin. Verify actual unpowered pin voltages, input currents, rail backfeed and C604 discharge during abrupt loss and restoration. The model omits internal protection paths.

[SIM/EST] Applying +2 mV offset and adverse ±1% gain resistors to peak DIV_HF gives at most 2.667 V, leaving 333 mV at 3.0 V. This is a linear estimate. [DS] [CH32X035 table 3-23](https://files.seeedstudio.com/wiki/XIAO-CH32X035/downloads/getting-started/CH32X035DS0.PDF) specifies a conversion range of ground to VDD. Verify amplifier swing, RF pickup on the high-impedance DIV_HF trace, R611/C604 settling, sampling time and clipping on PA4. Recalibrate by frequency and temperature.

[SIM] At 100 W, nominal R601 loss is 47.8–48.2 mW. Across the stressed cases, R601 reaches 71.84 mW, R602 stays below 0.21 mW, the whole N_HF network absorbs under 6.1 mW and R301–304 together dissipate up to 1.281 W. Maximum modeled branch peaks including displacement current are 13.06 mA in D601 and 8.20 mA in D602. D602 reverse stays under 1.32 V. [DS] D601 is rated 70 mA, D602 30 mA DC and 40 V peak reverse. [PUB] [R601](https://www.lcsc.com/product-detail/C23253.html) and [R602](https://www.lcsc.com/product-detail/C4190.html) are 100 mW each and [each termination resistor](https://www.lcsc.com/product-detail/C25474.html) is 1 W. Check derating and enclosure temperatures through thermal equilibrium, including mismatch phase and unequal sharing.

## Reproduction and limits

Run from the repository root with Python and ngspice [SIM, version 44.2].

```sh
python3 -B sim/switch_hf_rc1/detector_sweep.py
python3 -B -m unittest discover -s kicad/switch-hf-rc1 -p test_detector.py
```

- [EST] The [sweep](../../sim/switch_hf_rc1/detector_sweep.py) drives a matched 50 Ω port at −20.1 dB using the [tandem estimate](../../sim/switch_hf_rc1/README.md) as a proxy for absolute FWD coupling. Both populations see this same source. The [earlier study](../../sim/vu/skyworks/s2_detector.py) used −21 dB. The old diode model uses the [archived fits](../../sim/vu/skyworks/models.py) and 3 mV assumed comparator hysteresis.
- [EST] New diode cards approximate the manufacturers’ forward curves at 25 °C, giving 377 and 311 mV at 1 mA. The onsemi table gives 280 mV typical, 370 mV maximum. The screens span 280–370 mV on D602 and 350–407 mV on D601. Junction capacitance at zero bias spans 1.6–2 pF and 2.3–3.25 pF respectively. Low-current extrapolation, temperature scaling and stray capacitances need bench correlation. No package inductance, RF layout extraction or electrothermal feedback is included.
- [EST] Combined stresses use −20 and +70 °C, ±1 dB coupling, SWR 3 with 20 dB directivity and opposite coherent leakage phases, ±5% termination and C601, ±1% resistors, 0.5–2 pF N_HF stray and 3.0–3.45 V supply. The weak case stacks high rectifier drop and capacitance with low clamp voltage and a 90.94 mV threshold. The strong case reverses these choices and assumes 0.3 V output droop for a 55.51 mV threshold. These examples cannot establish production bounds.
- [EST] To represent input and interconnect loading, add 6 pF to OUT_HF and 5 pF to the buffer input. Voltage statistics at OUT_HF and continuous dissipation use the final four cycles. Peaks at the buffer input and diode terminals include startup.
- [SIM] A zero-phase sine starts into discharged capacitors. Each run covers at least 40 µs with at least 40 steps per cycle. Doubling both duration and resolution at 54 MHz, 0.5 W changes mean output by 0.14 mV and crossing time by 0.019 µs. Repeat with measured FWD coupling, burst phase, device lots and calibrated loads before setting any trip specification.

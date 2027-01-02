# HF switch and detachable RF3 fixture

**Engineering study [EST] · no fabrication release.** Keep the PE42540G-Z and the normally closed output shunt on the main board. Test alternative input limiters on an electrically separate board made in the same panel. A repeat of the panel yields a complete switch board and a complete comparison fixture. No trial limiter or selectable stub goes on the main signal line.

![Scaled panel options with relay positions, rails, tabs and launch envelopes](panel.svg)

## What already exists

[PUB] The [rev 0.7 PCB](../../kicad/rig-iq-rev07/rig-iq-rev07.kicad_pcb) is a routed 100 × 100 mm design. Its [layout report](../../kicad/rig-iq-rev07/LAYOUT-REPORT.md) lists unresolved manufacturing items. The [rev 0.6 board](../../kicad/rig-iq/rig-iq.kicad_pcb) provides the compact 80 × 56 mm outline only. It lacks K1001. The [compact relay study](README.md#relay-reserve) tests two locations. The drawing uses the unobstructed reserve at KiCad (167, 130) mm. Moving C5 may allow a shorter RF path at (169, 135.4) mm. Neither placement includes a completed driver or routing.

[PUB] Checks in [test_panel.py](test_panel.py) read the [design BOMs](../../kicad/rig-iq-rev07/output), [assembly BOMs and placements](../../kicad/rig-iq-rev07/fab) and the rev 0.7 PCB pad nets. All 12 combinations below include U801 PE42540G-Z, K1001 G6K-2F-Y-TR DC5, its drive network, the output BAT15 bank and C1003. This checks specified population and net assignments. Electrical continuity and actual assembly need separate verification.

| [PUB] RF configuration | Switch | Lite | Wide |
|---|---|---|---|
| HF only | HF | HF-Lite | HF-Wide |
| VHF/UHF only | VU | VU-Lite | VU-Wide |
| Dual, separate paths | D4 | D4-Lite | D4-Wide |
| Dual, linked path | D1 | D1-Lite | D1-Wide |

[PUB] The target here is HF Switch. Only that HF input branch is represented by the test fixture. See the [configuration matrix](../../kicad/rig-iq-rev07/SCHEMATIC-REPORT.md#3-assembly-variants). The detector and VHF/UHF studies are independent.

[DS] [Omron G6K, page 6, G6K-2F-Y top view](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g6k.pdf) shows the resting connections 3–2 and 6–7. [PUB] K1001 connects both commons to FS_NODE and the resting contacts to ground. Coil pin 1 goes to +5 V and pin 8 to Q1001. C1003 blocks DC between FS_NODE and the SDR connector. Check contact closure on the internal side of C1003. A DC check at the connector cannot verify it.

**Open protection issue [EST].** A lost 3V3D rail with +5 V present can leave the coil energized. Require an independent valid-supply interlock for both the coil and electronic receive path. Verify the interval through relay release and bounce, including interrupted restarts. Preserve both the RXANT and FS_NODE banks while comparing RF3. Follow the [protection review](../../docs/reviews/2027-01-01-switch-hf-rc1-protection.md) before any receiver connection. The fixture cannot qualify complete-system protection.

## Panel selection

**[EST] Maximum overall envelope 100 × 100 mm, including rails, tabs and routing.** Only the 80 × 100 mm combined panel qualifies. The main board receives the K1001 shunt and independent supply supervision before layout sign-off. Do not shrink isolation clearances or remove protection to make the outline fit.

[EST] Compare two builds using the same main design. The combined panel carries the detachable 80 × 26 mm fixture. The alternative uses the 80 × 56 mm main board alone with rails and slots (80 × 72 mm overall) and a separate bare 80 × 26 mm or 80 × 42 mm fixture assembled locally. Require the same dielectric stack and copper geometry for RF comparisons. Verify actual panel dimensions after any fabricator-added handling features. Reject oversized outlines in either direction.

[EST] Use top and bottom rails, keeping the SMA sides clear. The original side-rail sketch placed trim zones close to R1 and J4 on the compact reference. All options below use the same stack-up within a panel. The longer coupon allows extra space for connectors and probe access without changing the main outline.

| [EST] Main, mm | Fixture, mm | Overall, mm | Clear depth between launch reserves, mm | Use |
|---|---|---|---|---|
| 80 × 56 | 80 × 26 | 80 × 100 | 14 | Compact target after relay and supervisor layout |
| 80 × 56 | 80 × 42 | 80 × 116 | 30 | Excluded, fixture can be fabricated separately |
| 100 × 100 | 100 × 26 | 100 × 144 | 14 | Excluded, rev 0.7 relay reference only |
| 100 × 100 | 100 × 42 | 100 × 160 | 30 | Excluded, rev 0.7 reference only |

[EST] Dimensions in mm, top left origin, x right and y down. Height equals the main and fixture heights plus two 6 mm rails and three 2 mm routed gaps. Keep the fixture intact. No perforations, V-cuts or routed seams between lanes. The board shop must confirm the two-design classification, rigidity, conveyor orientation and depanelization method. Check [published routing limits](https://jlcpcb.com/capabilities/pcb-capabilities) and [rail guidance](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order) [PUB].

- [EST] Solid tabs 4 mm wide. Support the panel and machine tabs flush. Keep all copper clear of cuts, including the rounded slot ends. Fit SMA connectors, magnetic assemblies and tall parts after separation. Review J6 overhang into the gap on the compact board and J101 on the left edge of the larger board. Reserve local installation if the assembly fixture requires it.
- [EST] Tooling holes Ø2 mm at 4 mm from each end on both rail centre lines. Three asymmetric global fiducials Ø1 mm with Ø2 mm mask openings, centres 3.85 mm from the outside edges. Confirm fiducial and tooling geometry with the assembler before layout freeze.
- [EST] The [screen](panel.py) checks a 6 mm wide tab-end envelope extending 1 mm onto the main outline. It uses all available footprint courtyards, including unused positions. The launch reserve per end is 8 × 6 mm, rounded up from the reference SMA footprint. This excludes plug bodies and cable flex. Keep identical launch geometry and verify access with the actual connector.
- [SIM] Minimum nominal tab-zone gaps on the source boards are 0.67 mm to LED2 on the compact outline and 1.25 mm to J402 on the larger one. Minimum fixture gaps to the launch reserves are 0.50 and 3.00 mm respectively. Values exclude tolerances, stress, copper features, actual tool paths and any moved components. Repeat on the final layout, verify component and tooling keepouts, run ERC and DRC, then obtain a panel DFM review.

## One fixture, four lanes

[EST] Use equal-length 50 Ω launches, a continuous reference plane, independent short shunt returns, via fences and no common signal selector. Label both ends. Keep the full through lane isolated from limiter inputs. Terminate unused ports, verify crosstalk and test one path at a time. For repeatable comparisons, use the same connector type and calibration planes. Use reusable contacts only after measuring connection repeatability.

| Lane | [EST] Population | Purpose |
|---|---|---|
| A | Through line | Low-level loss and launch reference only. No overload protection. |
| B | R501 link and four BAT15-03W per rev 0.7 HF | Existing control, model ref2 |
| C | Two BAT54S packages, 120 nH, 1.5 Ω and one more BAT54S | Candidate split120r |
| D | Same as C, replacing 1.5 Ω with a 0 Ω link | Approximate split120. Measure the real link parasitics. |

[EST] Follow [fixture wiring](../../sim/switch_hf_rc1/limiter/LIMITER.md#fixture-wiring). Use low-level VNA measurements for insertion loss, return loss and inter-lane isolation. A through comparison does not replace calibration. Check two-tone distortion and temperature before overload tests. Disconnect the SDR. Use protected instrumentation, calibrated attenuation and rated terminations. Never inject transmitter power into a test lane. Verify integrated protection separately on the main board, including both RX selections, the supply transitions and the relay.

## All modeled alternatives

[SIM] Nominal results from [AC](../../sim/switch_hf_rc1/limiter/limiter_rx.csv) and [CW](../../sim/switch_hf_rc1/limiter/limiter_cw.csv), keyed by [model name](../../sim/switch_hf_rc1/limiter/limiter.py). Maximum loss and minimum return loss over 1.8–54 MHz. Last column is the highest output over the sampled frequencies with +30 dBm available at the **local fixture input** and a 50 Ω load. Lower loss, higher return loss and lower residual power are preferable. These metrics do not cover all corners, intermodulation or the SDR port. The physical fixture compares the control and the two closely related split networks.

| Model | Max loss, dB | Min return loss, dB | Max output, dBm |
|---|---:|---:|---:|
| ref2 | 0.008 | 39.82 | +10.84 |
| ref6 | 0.027 | 30.30 | +6.38 |
| s2 | 0.415 | 10.70 | +9.37 |
| s3 | 0.866 | 7.63 | +7.78 |
| s4 | 1.424 | 5.69 | +6.81 |
| s3t68 | 0.176 | 20.60 | +7.67 |
| s4t82 | 0.421 | 12.64 | +6.70 |
| hybrid | 0.879 | 10.08 | +4.43 |
| p1 | 2.123 | 4.18 | +6.41 |
| p1t120 | 1.119 | 7.17 | +6.01 |
| split120 | 0.220 | 17.64 | +6.83 |
| split120r | 0.376 | 16.76 | +6.01 |
| trim | 0.320 | 31.36 | +6.01 |
| hybrid47 | 0.308 | 27.79 | +6.49 |

## Reproduction

Run from the repository root. The script regenerates only the SVG. The tests read the existing design files.

```sh
python3 -B mechanical/switch_hf_rc1/panel.py
python3 -B -m unittest discover -s mechanical/switch_hf_rc1
```

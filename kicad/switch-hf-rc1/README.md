# rig-iq Switch HF RC1-E

**Routed engineering prototype. Fabrication and receiver connection remain on hold.** The unswitched RADIO–ANT line carries transmit power. The selector, gain relay and output shunt only handle the receive branch. No onboard SDR or daughterboard connector is fitted.

[Board](switch-hf-rc1.kicad_pcb) · [Top sheet](switch-hf-rc1.kicad_sch) · [Printable schematic](../../docs/reports/switch-hf-rc1-schematic.pdf) · [Population](population.csv) · [Placement](placement.csv) · [Qualification plan](../../docs/spec/switch-hf-rc1.md)

![Front-side map, selected traces and reference designators](layout.svg)

## One complete build

[EST, CAD] Use the same front-side population on every unit. The engineering list contains 176 surface-mount positions, three through-hole parts and 16 pad-only references. The latter include the unpopulated debug header, test points and solder selectors. Fit C906/C907 at 15 pF and R908/R909 at 10 Ω. The four end-launch SMA positions are in the SMT count. Verify assembly after panel separation, including the USB shell tabs. Keep all boards identical if these operations must be completed locally.

- [PUB] Preserve the [compact board](../rig-iq/rig-iq.kicad_pcb) envelope, SMA centres, USB opening, SWD and recovery access. Select the [existing CH32X035F7P6](control.kicad_sch) controller. The [bench firmware](../../firmware/RC1C.md) implements explicit arm and disarm. Verify USB sleep, interruption and restart on protected hardware. Never use this image on the reference board.
- [EST] Fit the same factory-built, marked, double-stack five-pin assembly at T301 and T302. Observe the opposite board rotations. The [pair specification](../../docs/spec/switch-hf-rc1.md) still needs approved winding polarity, actual header dimensions and sample measurements. Do not treat the holes as a released gauge.
- [EST] Keep U801 PE42540G-Z and the independent BAT15 banks at the tap, RX antenna and internal output for comparison. Use the [separate limiter fixture](../../sim/switch_hf_rc1/limiter/LIMITER.md) to evaluate changes. Do not infer a power rating from that choice.
- [EST] Fit both [G6K](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g6k.pdf) relays and U903 ERA-3SM+. The same hardware can measure gain and bypass. U901, U902 and U1001 from the larger design are absent. R1006 links RXOUT directly to the protected internal node. Use **only one** assembly map.
- [EST] For a passive service build on bare copper, leave the entire preamp sheet unpopulated and bridge vacant K901 lands 6–7 and 3–2 with short links. The trace between 7 and 2 completes the path. Preserve the entire output sheet including R1006 and K1001. Remove links before installing K901. This fallback is unmeasured and excluded from the full assembly map.

## Review before fabrication

- [EST] Start with the [E delta and release gates](../../docs/reviews/hf-rc1e.md) and [retained RC1-D protections](../../docs/reviews/hf-rc1d.md). Require early SEND. Test the hardware gate independent of firmware. Check the actual contacts and RF attenuation during supply loss.
- [EST] The detector uses BAS70-04 and RB751S40T1G with TLV7011. Check D602 cathode on pad 1. Cold and weak coupling can mask transmission.
- [SIM/EST] [Six-layer stack](../../docs/reviews/hf-stack6.md) covers the L5 reference under the through line and the local U801 land pattern. Confirm filled, capped vias under the exposed pad and compare with a field solution before manufacture. Prior board measurements do not qualify this stack.
- [SIM] Total routed TX_HOLD_N length is 22.00 mm with zero vias. +5V_SW is 3.66 mm. Verify the actual edge and rail at the loads. R730 isolates the TX LED gate from the fast line.

- [SIM] [RC1-E comparison](../../sim/switch_hf_rc1/echeck.csv). R806/R807/R808 precede six antiparallel BAT15 pairs at RF3. Their 15/1000/15 Ω network costs 2.557 dB in a matched fixture. The 200 Ω and three 210 Ω parallel FWD resistors accommodate the rectifier load. Measure coupling, directivity, detector response and diode stress on the same unit.
- [EST] Fit R601 as 820 Ω, 0.5 W, 1206. Correlate the complete forward load including the rectifier to measured directivity. Confirm oriented bottom labels for both receive connectors and the dry-contact header before panelization.

## Signal priority

[DS] Physical pin numbers follow the [PE42540 truth table](https://psemi.com/pdf/datasheets/pe42540ds.pdf), [configurable gate](https://www.ti.com/lit/ds/symlink/sn74lvc1g97.pdf), [dual AND](https://www.ti.com/lit/ds/symlink/sn74lvc2g08.pdf), [three-input AND](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf) and [standard DBZ open-drain supervisors](https://www.ti.com/lit/ds/symlink/tlv803e.pdf). Check package orientation and NC continuity on unpowered hardware.

| Event | Intended hardware action [EST] |
|---|---|
| No coil power | K1001 connects FS_NODE to ground through both NC poles. C1003 blocks DC to the SDR jack. Verify continuity on the internal side. U801 state during supply collapse is unverified. |
| Startup or disarm | All three monitored rails must be valid before a new rising ARM_REQ edge. Keep it high for ARMED. A recognized rail fault clears permission. While logic is valid, disarm forces both selector controls low, removes gain bias and releases both coils. |
| Normal RX | ARMED energizes K1001. With CTL1, CTL2 in that order, 10 selects the tap, 01 selects RX ANT. Pin 29 (V1) is CTL2 and pin 30 (V2) is CTL1. Both 00 and 11 select terminated ports. |
| Gain off | K901 contacts 6–7 and 2–3 select the direct trace. The amplifier is disconnected at both ends. |
| Gain on | K901 contacts 6–5 and 4–3 select C902, U903 and C903. Hardware only enables bias with GAIN_COIL, BIAS_REQ and TX_HOLD_N high. |
| SEND or detected RF | With valid supplies, U703/U704 force TX_HOLD_N low, U705 selects RF1 into R801 and U707 removes bias. The bench image subsequently drops both relay requests. Their mechanical response cannot protect against RF onset. |

[EST] J701 is an internal [dry-contact header](https://www.we-online.com/components/products/datasheet/61300211121.pdf), pin 1 to pin 2 ground for inhibit. No external voltage or isolation rating is assumed. Leave cable exit, strain relief and radio interface approval open. The +5 V, 3V3D and 3V3_SAFE supervisors share RAILS_OK with R105 returned to 3V3_SAFE. The filtered amplifier feed has no independent monitor. TP107, TP707, TP702, TP705, TP706 and TP1002 expose rail permission, ARMED, CMP_N, TX_HOLD_N, HOLD_OK and the shunt driver gate. A gate signal cannot prove contact position.

### Firmware interface

[EST] U201 PA3, PA7 and PB1 request arm, gain relay and bias respectively. Keep them low through reset. After a rail fault, drive PA3 low, wait for stable permission and issue a fresh rising edge. A continuously high request cannot restore a cleared latch. PA1 and PA2 drive CTL1 and CTL2 requests. PA0 reads the combined active-low inhibit, including disarm. Avoid waiting for PA0 high before ever asserting arm. PA4 needs new calibration for the buffered forward sample. Preserve USB recovery and SWD. Monitor CLR_FB on PB12, HOLD_FB on PC14, RF_FB on PC15 and SEND_FB on PA6. USBPD stays in reset. The bench contact test requires a dry closure and release before arming. Never retry automatically.

[EST] Request a terminated state before arming. Verify permission and allow the shunt to open. To change gain, request termination, drop bias, change the coil request, wait for the contacts, then enable bias if permitted. Restore the desired source after settling. Abort on loss of permission. Firmware must manage sequencing and restart after an interruption. The gates do not measure bounce or bias settling. Test re-entry during a rail dip and the case of a stuck-high request.

## HF gain network

[DS] [Mini-Circuits](https://www.minicircuits.com/pdfs/ERA-3SM%2B.pdf) gives 35 mA and 3.2 V typical. Its bias table starts at 7 V. The filtered USB feed and switched 5 V bias are an engineering trial. [EST] Keep a 47 Ω feed resistor. The donor's [C17714](https://www.lcsc.com/product-detail/C17714.html) is rated 125 mW. Use [C17969](https://www.lcsc.com/product-detail/C17969.html) at 250 mW in the larger 1206 package. Verify actual current over voltage and temperature.

[SIM] [ngspice comparison](gain_network.py) of passive loading around an ideal matched gain block. Each port has a 50 Ω source and termination. The output feed includes R905, L901 and L902 into an AC-grounded supply. The result sums the two normalized losses in dB. The original choke uses negligible DC resistance. Use [TDK](https://product.tdk.com/en/search/inductor/inductor/smd/info?part_no=MLZ1608M220WT000) typical and maximum DC resistance for the two trial cases.

| C902 and C903 each / L901 / series resistance [SIM] | 1.8 MHz | 3.6 MHz | 7.2 MHz | 14.4 MHz | 28.8 MHz |
|---|---:|---:|---:|---:|---:|
| 1 nF / 1 µH / 0.001 Ω | 9.659 | 4.842 | 2.360 | 0.915 | 0.273 |
| 100 nF / 22 µH / 2.4 Ω | 0.196 | 0.051 | 0.013 | 0.003 | 0.001 |
| 10 nF / 22 µH / 2.4 Ω without damping | 0.202 | 0.051 | 0.013 | 0.003 | 0.001 |
| 10 nF / 22 µH / 2.4 Ω with fitted damping | 1.889 | 1.723 | 1.683 | 1.681 | 1.713 |
| 5 nF / 11 µH / 3.12 Ω with fitted damping | 2.487 | 1.895 | 1.730 | 1.696 | 1.721 |

[SIM] RC1-D and E use the same gain branch. At 54 MHz the fitted network and the reduced-value trial give 1.831 and 1.836 dB respectively. R910/R911 provide 100 kΩ discharge paths. The passive bypass excludes the gain branch.

[EST] Use 10 nF at C902/C903 to reduce stored charge during bias changes. Measure turn-on and turn-off at the output, including the case of contact bounce. Keep L902 at 100 nH. Check biased inductance, parasitic resonances, choke heating, X7R voltage dependence, two-tone distortion and stability well outside HF. The matched model omits package and layout parasitics, the active device, contact losses, clamping and actual source impedance. It predicts neither the assembled gain nor a guaranteed minimum.

## Mechanical and electrical checks

[SIM] KiCad 10.0.9 reports zero ERC errors or warnings and zero DRC violations, unconnected pads or footprint discrepancies with zones refilled and schematic parity enabled. The exported netlist matches all 533 defined pins on 91 named nets. Offline tests compare saved pad nets, relay land coordinates, connector anchors and 1,024 static logic combinations. Standard ignored KiCad checks remain in effect. For the WW107 footprint without a courtyard, the mechanical screen adds a 6.6 mm square estimate. The saved PCB represents the unfilled zones. Refill them in KiCad.

[SIM/EST] [Case trial](case_fit.py) moves four lid posts clear of the RC1-E parts and checks underside relief for both transformers and SEND. STEP round-trip retained the outer bounds and one solid per part. Both STL meshes passed edge pairing. Estimated lid clearances are 8.00 mm over each relay, 1.85 mm over each transformer and 6.00 mm over the bare SEND header envelope. Under the PCB the lead allowance leaves 2.20 mm with 1.80 mm stubs. This screen excludes external cables, light pipe engagement, edge apertures and actual supplier tolerances. The earlier [placement study](../../mechanical/switch_hf_rc1/RELAY.md) predates the routed board.

[EST] Check the 2 mm through strip and voltage tap over the inner-layer voids. The tap interrupts the ground via fence for 6.25 mm. Review return paths, stack-up, power copper and USB D+ recovery stub. Keep the [panel](../../mechanical/switch_hf_rc1/PANEL.md) within 100 × 100 mm including rails. Panel tooling, coupon routing, stencil, feeder rotations and connector installation remain open. The placement CSV uses the lower left board datum, positive Y up, KiCad angles and uncorrected footprint origins.

[SIM] [Export check](check_export.py) accepts a native front-side KiCad CSV with drill-file origin in mm and the Gerber job file. Keep the twelve layers and drill file beside the job. Verify actual assembler rotations separately. Check D1002 and C121 against the [polarity table](../../docs/reviews/hf-rc1d.md).

**Bench hold.** Keep an SDR disconnected until the [protection review](../../docs/reviews/2027-01-01-switch-hf-rc1-protection.md) is closed on this layout. Verify control versus RF isolation, actual relay contacts with flyback, below-threshold leakage, hot onset, short bursts, reset and each partial or total supply failure. Include exposure of the switch itself and the amplifier. Use protected instrumentation and terminations. No fabrication outputs are released.

## Reproduce

Run in this directory. Install ngspice to include the detector regression. For regeneration use a scratch checkout with KiCad libraries, a C compiler and Python. The separate mechanical exporter needs OCP. Use a fresh process for each generator because they configure the shared layout modules for this project.

```sh
mkdir -p output
export KICAD_SHARE=/usr/share/kicad
python3 -B schematic.py
kicad-cli sch export netlist -o output/switch-hf-rc1.net switch-hf-rc1.kicad_sch
python3 -B schematic.py output/switch-hf-rc1.net
kicad-cli sch erc --severity-all -o output/erc.txt switch-hf-rc1.kicad_sch
PYTHONHASHSEED=0 python3 -B board.py --route
kicad-cli pcb drc --severity-all --schematic-parity --refill-zones -o output/drc.txt switch-hf-rc1.kicad_pcb
python3 -B review.py
python3 -B preview.py
python3 -B -m unittest -v
python3 -B gain_network.py
python3 -B ../../sim/switch_hf_rc1/inhibit_timing.py
python3 -B ../../sim/switch_hf_rc1/detector_sweep.py
python3 -B case_fit.py output/case-trial
```

The routing search has time limits. Treat every reroute as a new candidate and inspect the reports. Use the committed board as the review reference.

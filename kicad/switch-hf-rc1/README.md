# rig-iq Switch HF RC1

**Routed engineering prototype. Fabrication and receiver connection remain on hold.** The unswitched RADIO–ANT line carries transmit power. The selector, gain relay and output shunt only handle the receive branch. No onboard SDR or daughterboard connector is fitted.

[Board](switch-hf-rc1.kicad_pcb) · [Top sheet](switch-hf-rc1.kicad_sch) · [Printable schematic](../../docs/reports/switch-hf-rc1-schematic.pdf) · [Population](population.csv) · [Placement](placement.csv) · [Qualification plan](../../docs/spec/switch-hf-rc1.md)

![Front-side map, selected traces and reference designators](layout.svg)

## One complete build

[EST, CAD] Use the same front-side population on every unit. The engineering list contains 137 surface-mount positions, three through-hole parts and 16 pad-only references. The latter include the unpopulated debug header, test points and solder selectors. The four end-launch SMA positions are in the SMT count. Verify assembly after panel separation, including the USB shell tabs. Keep all boards identical if these operations must be completed locally.

- [PUB] Preserve the [compact board](../rig-iq/rig-iq.kicad_pcb) envelope, SMA centres, USB opening, SWD and recovery access. Select the [existing CH32X035F7P6](control.kicad_sch) controller. The older firmware does not implement the new arming sequence.
- [EST] Fit the same factory-built, marked, double-stack five-pin assembly at T301 and T302. Observe the opposite board rotations. The [pair specification](../../docs/spec/switch-hf-rc1.md) still needs approved winding polarity, actual header dimensions and sample measurements. Do not treat the holes as a released gauge.
- [EST] Keep U801 PE42540G-Z and the independent BAT15 banks at the tap, RX antenna and internal output for comparison. Use the [separate limiter fixture](../../sim/switch_hf_rc1/limiter/LIMITER.md) to evaluate changes. Do not infer a power rating from that choice.
- [EST] Fit both [G6K](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g6k.pdf) relays and U903 ERA-3SM+. The same hardware can measure gain and bypass. U901, U902 and U1001 from the larger design are absent. R1006 links RXOUT directly to the protected internal node. Use **only one** assembly map.
- [EST] For a passive service build on bare copper, leave the entire preamp sheet unpopulated and bridge vacant K901 lands 6–7 and 3–2 with short links. The trace between 7 and 2 completes the path. Preserve the entire output sheet including R1006 and K1001. Remove links before installing K901. This fallback is unmeasured and excluded from the full assembly map.

## Signal priority

[DS] Physical pin numbers follow the [PE42540 truth table](https://psemi.com/pdf/datasheets/pe42540ds.pdf), [configurable gate](https://www.ti.com/lit/ds/symlink/sn74lvc1g97.pdf), [dual AND](https://www.ti.com/lit/ds/symlink/sn74lvc2g08.pdf), [three-input AND](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf) and [standard DBZ open-drain supervisors](https://www.ti.com/lit/ds/symlink/tlv803e.pdf). Check package orientation and NC continuity on unpowered hardware.

| Event | Intended hardware action [EST] |
|---|---|
| No coil power | K1001 connects FS_NODE to ground through both NC poles. C1003 blocks DC to the SDR jack. Verify continuity on the internal side. U801 state during supply collapse is unverified. |
| Startup or disarm | Both monitored rails and ARM_REQ must permit ARMED. While logic is valid, disarm forces both selector controls low, removes gain bias and releases both coils. |
| Normal RX | ARMED energizes K1001. With CTL1, CTL2 in that order, 01 selects the tap, 10 selects RX ANT. Both 00 and 11 select terminated ports. |
| Gain off | K901 contacts 6–7 and 2–3 select the direct trace. The amplifier is disconnected at both ends. |
| Gain on | K901 contacts 6–5 and 4–3 select C902, U903 and C903. Hardware only enables bias with GAIN_COIL, BIAS_REQ and TX_HOLD_N high. |
| SEND or detected RF | With valid supplies, U703/U704 force TX_HOLD_N low, U705 selects RF1 into R801 and U707 removes bias. Neither relay has to move on every TX transition. Their mechanical response cannot protect against RF onset. |

[EST] J701 is an internal [dry-contact header](https://www.we-online.com/components/products/datasheet/61300211121.pdf), pin 1 to pin 2 ground for inhibit. No external voltage or isolation rating is assumed. Leave cable exit, strain relief and radio interface approval open. The +5 V and 3V3D supervisors share RAILS_OK. The filtered amplifier feed has no independent monitor. TP107, TP707, TP702, TP705, TP706 and TP1002 expose rail permission, ARMED, CMP_N, hold output, hold timing and the shunt driver gate. A gate signal cannot prove contact position.

### Firmware interface

[EST] U201 PA3, PA7 and PB1 request arm, gain relay and bias respectively. Keep them low through reset. PA1 and PA2 drive CTL1 and CTL2 requests. PA0 reads the combined active-low inhibit, including disarm. Avoid waiting for PA0 high before ever asserting arm. PA4 needs new calibration for the buffered forward sample. Preserve USB recovery and SWD.

[EST] Request a terminated state before arming. Verify permission and allow the shunt to open. To change gain, request termination, drop bias, change the coil request, wait for the contacts, then enable bias if permitted. Restore the desired source after settling. Abort on loss of permission. Firmware must manage sequencing and restart after an interruption. The gates do not measure bounce or bias settling. Test re-entry during a rail dip and the case of a stuck-high request.

## HF gain network

[DS] [Mini-Circuits](https://www.minicircuits.com/pdfs/ERA-3SM%2B.pdf) gives 35 mA and 3.2 V typical. Its bias table starts at 7 V. The filtered USB feed and switched 5 V bias are an engineering trial. [EST] Keep a 47 Ω feed resistor. The donor's [C17714](https://www.lcsc.com/product-detail/C17714.html) is rated 125 mW. Use [C363266](https://www.lcsc.com/product-detail/C363266.html) at 250 mW in the same package. Verify actual current over voltage and temperature.

[SIM] [ngspice comparison](gain_network.py) of passive loading around an ideal matched gain block. Each port has a 50 Ω source and termination. The output feed includes R905, L901 and L902 into an AC-grounded supply. The result sums the two normalized losses in dB. The original choke uses negligible DC resistance. Use [TDK](https://product.tdk.com/en/search/inductor/inductor/smd/info?part_no=MLZ1608M220WT000) typical and maximum DC resistance for the two trial cases.

| C902 and C903 each / L901 / series resistance [SIM] | 1.8 MHz | 3.6 MHz | 7.2 MHz | 14.4 MHz | 28.8 MHz |
|---|---:|---:|---:|---:|---:|
| 1 nF / 1 µH / 0.001 Ω | 9.659 | 4.842 | 2.360 | 0.915 | 0.273 |
| 100 nF / 22 µH / 2.4 Ω | 0.196 | 0.051 | 0.013 | 0.003 | 0.001 |
| 50 nF / 11 µH / 3.12 Ω sensitivity case | 0.667 | 0.196 | 0.051 | 0.013 | 0.003 |

[EST] Keep L902 at 100 nH. Check biased inductance, parasitic resonances, choke heating, X7R voltage dependence, two-tone distortion and stability well outside HF. The matched model omits package and layout parasitics, the active device, contact losses, clamping and actual source impedance. It predicts neither the assembled gain nor a guaranteed minimum.

## Mechanical and electrical checks

[SIM] KiCad 10.0.9 reports zero ERC errors or warnings and zero DRC violations, unconnected pads or footprint discrepancies with zones refilled and schematic parity enabled. The exported netlist matches all 434 defined pins on 74 named nets. Offline tests compare saved pad nets, relay land coordinates, connector anchors and 512 static logic combinations. Standard ignored KiCad checks remain in effect. For the WW107 footprint without a courtyard, the mechanical screen adds a 6.6 mm square estimate. The saved PCB represents the unfilled zones. Refill them in KiCad.

[SIM/EST] [Case trial](case_fit.py) relocates four lid posts and checks underside relief for both transformers and SEND. STEP round-trip retained the outer bounds and one solid per part. Both STL meshes passed edge pairing. Estimated lid clearances are 8.00 mm over each relay, 1.85 mm over each transformer and 6.00 mm over the bare SEND header envelope. Under the PCB the lead allowance leaves 2.20 mm with 1.80 mm stubs. This screen excludes external cables, light pipe engagement, edge apertures and actual supplier tolerances. The earlier [placement study](../../mechanical/switch_hf_rc1/RELAY.md) predates the routed board.

[EST] Check the 2 mm through strip and voltage tap over the inner-layer voids. The tap interrupts the ground via fence for 6.25 mm. Review return paths, stack-up, power copper and USB D+ recovery stub. Keep the [panel](../../mechanical/switch_hf_rc1/PANEL.md) within 100 × 100 mm including rails. Panel tooling, coupon routing, stencil, feeder rotations and connector installation remain open. The placement CSV uses the lower left board datum, positive Y up, KiCad angles and uncorrected footprint origins.

**Bench hold.** Keep an SDR disconnected until the [protection review](../../docs/reviews/2027-01-01-switch-hf-rc1-protection.md) is closed on this layout. Verify control versus RF isolation, actual relay contacts with flyback, below-threshold leakage, hot onset, short bursts, reset and each partial or total supply failure. Include exposure of the switch itself and the amplifier. Use protected instrumentation and terminations. No fabrication outputs are released.

## Reproduce

Run in this directory. For regeneration use a scratch checkout with KiCad libraries, a C compiler and Python. The separate mechanical exporter needs OCP. Use a fresh process for each generator because they configure the shared layout modules for this project.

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
python3 -B case_fit.py output/case-trial
```

The routing search has time limits. Treat every reroute as a new candidate and inspect the reports. Use the committed board as the review reference.

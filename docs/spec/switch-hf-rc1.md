# rig-iq Switch HF RC1 · engineering baseline

**Working design. No fabrication release.** The compact standalone switch accepts an external SDR. USB-C supplies power, control and telemetry. I/Q follows the receiver's own interface. This study has no dependency on an integrated receiver. Preserve the unswitched ANT–RADIO path, directional sample, independent RX ANT, hardware TX priority and isolation on loss of power. The intended range is 1.8–54 MHz [EST, design target].

Use the [rev 0.6 board](../../kicad/rig-iq/rig-iq.kicad_pcb) as a compact reference. The [rev 0.7 design](../../kicad/tools/rev07_design.py) contributes circuit candidates. The [separate routed HF prototype](../../kicad/switch-hf-rc1/README.md) now includes the schematic, board, assembly maps and verification results. No power rating is claimed.

## RC1-E acceptance

[EST] Start with the [RC1-E disposition](../reviews/hf-rc1e.md). Use the older [power and timing envelope](../reviews/hf-inhibit.md), [detector corners](../reviews/hf-detector.md) and [return geometry](../reviews/hf-stack6.md) together. Keep the following open until independently checked.

- [EST] Confirm the stack, U801 via fill, stencil, transformer pin map, contact polarity, SEND access and lid clearance. Resolve any incompatible component before board release.
- [EST] Check all three rails, a stuck-high ARM request, power cycling with SEND asserted, short bursts and bias sequencing using protected instrumentation. Check for both late inhibit and premature release. Characterize USB attachment with both reservoir capacitors fitted.
- [EST] Verify the firmware request order CTL1 then CTL2 on terminated ports first. Use 10 for the tap and 01 for RX ANT. Verify the physical path at low level before any increase. Use the [separate bench target](../../firmware/RC1C.md) only after USB interruption tests.
- [EST] Demonstrate gain stability, input and output limits, cold sensitivity and the worst transient at the receiver jack, including SSB gaps, partial power and full supply loss. Define the receiving equipment limit before judging exposure. Keep real receivers disconnected.

[EST] Preserve the working [single-core reference](../bringup-rev06.md) intact. Repeat A/B with the same calibration and explicitly identify any added output diodes. Separate the bare pair test from the installed receiver path. Pin 4 of T301 and pin 1 of T302 join at TAP_RAW, before R806 and R808. R807 shunts their midpoint. The twelve RF3 diodes are at TAP_HF after the pad. Verify the [RC1-E study](../../sim/switch_hf_rc1/candidate_e.py) at both ports.

## RF switch reference

[EST] Retain the [U801 PE42540G-Z reference](../../kicad/rig-iq-rev07/output/bom-HF.csv) for the initial hardware comparison. Keep the terminated isolation state, hardware TX priority and supply-loss protection in scope. The [corrected clamp study](../../sim/vu/skyworks/RESULTS.md) and [protection review](../reviews/2027-01-01-switch-hf-rc1-protection.md) leave the final RF3 clamp population and powered and unpowered qualification open.

[EST] Compare the [two-stage HF limiter fixture](../../sim/switch_hf_rc1/limiter/LIMITER.md) with the original BAT15 control. Keep RF3, RXANT and receiver-jack protection decisions separate. Validate RX loss and intermodulation before changing the RF3 population.

[EST] Carry the K1001 normally closed SDR shunt and its driver into RC1. Add independent supply supervision. The [panel and fixture study](../../mechanical/switch_hf_rc1/PANEL.md) distinguishes the routed rev 0.7 relay from the compact relay reserve and compares RF3 networks on a detachable test board. Preserve the main board as the control. [EST] Limit the complete panel to 100 × 100 mm including rails and routing. Select the 80 × 100 mm combined envelope or separate the fixture if needed.

[EST] The [preamp bypass study](../../mechanical/switch_hf_rc1/RELAY.md) led to K901 for gain selection, independent of K1001. Use the [routed positions](../../kicad/switch-hf-rc1/layout.svg) for the current mechanical trial. Physical RF qualification remains open.

## Factory-built magnetic pair · interface A

Supply two complete, individually marked through-hole assemblies as one traceable pair. Each includes its core stack, magnet wire, formed RG-316 coaxial turn, insulated shield pigtail and solderable ends. Fit each assembly to a permanent insulating pin carrier and verify the finished pin gauge. A shipping jig alone cannot locate the windings in service. Installation consists of inserting, securing, soldering and inspecting the part. Winding, coax preparation, correcting polarity and forming leads at board assembly are excluded.

![Component-side guide to both footprints](../img/switch-hf-magnetics.svg)

[Measured baseline](../bringup-rev06.md) and [original construction](../winding-guide-ru.md) [PUB]. Adopt these conventions for the first articles.

- Use Fair-Rite [5943000301](https://fair-rite.com/product/toroids-5943000301/), material 43 [DS]. Require exact part traceability. For a double stack, wind both rings together. Count **10** passes through the common aperture with 26 AWG insulated magnet wire [PUB]. Keep the same winding hand for both transformers, turns evenly spread over about 300° [PUB]. Mark the face nearest pin 1 as A. Viewed from A, progress clockwise, starting on pin 3 with the first pass from A to B, ending on pin 4. Retain all markings after assembly. Validate relative polarity on a fixture before freezing the work instruction.
- Pass the coax centre from pin 1 to pin 2 once [PUB]. Terminate the braid **only** at pin 5 on the pin 1 side. Insulate the other end. Prevent a closed loop via clamps, shield or mounting hardware. The original stripping drawing leaves 7 mm of jacket [PUB]. Two bare rings already span up to 9.8 mm [DS]. Redimension the insulated section, bend radius and strain relief to cover the complete wound stack. The original cut lengths do not apply.
- Use the [pad table and envelopes](../../mechanical/switch_hf_rc1/README.md) [SIM/EST]. Supply dimensioned top and side views with pin diameters after tinning, tolerances, pin length below the board, electrical lead lengths, finished height including the coax bends and retention, insulation grades, process temperatures and materials. The holes shown are nominal drill data. Check tolerances against actual finished holes and verify free insertion in the approved gauge. Confirm taping or tray suitability with the assembler.
- Separate windings must be continuous within each circuit and insulated between circuits before soldering. Test 1–2, 3–4 and the single-end shield at 5 separately. Record resistance, shield continuity and isolation results. Approve dielectric proof conditions against the insulation system before the first test. A DC check on the populated board cannot identify all winding faults.
- Report the serials, lot, core stack, winding hand, ratio, polarity, DC results, dimensions and raw complex sweeps. Keep a fixture record, calibration and uncertainty estimate. No automatic substitutions based on matching inductance. A single choke lacks the independent coax and sense circuits. A coupled choke or catalog coupler would need its own full RF, power, isolation and footprint qualification.

### Board map

[PUB] Local pin numbers from the [HF generator](../../kicad/tools/rev07_design.py). Apply the component rotation in the board file. Do not mirror the second assembly.

| Position | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| T1 / T301, current | RADIO_HF | ANT_HF | GND | TAP_RAW | GND |
| T2 / T302, voltage | TAP_RAW | FWD_HF | RADIO_HF | GND | GND |

[EST] Try **two identical double-stack assemblies** first. One controlled part drawing would cover both positions. Compare with a single-stack T1 plus a double-stack T2 as a separate candidate. The latter follows the rev 0.7 generator. The former follows P2 of the [design plan](../rev07-dual-band-plan.md). Neither is a drop-in change on the old PCB. Compare using a fixture with correctly routed, characterized pin patterns. Keep the original single/single board as the measured control. Avoid loose flying leads in the RF comparison.

## Decision sequence

| Check | Evidence now | Required next result |
|---|---|---|
| Coupler | [Model, uncertainty-aware CSV screens and tests](../../sim/switch_hf_rc1/README.md) | Validate the fixture, compare both assemblies and select one pattern. Qualify a reference before lot acceptance. Measure FWD independently. |
| Mechanical | [Trial base and clearance checks](../../mechanical/switch_hf_rc1/README.md) | Check the [updated trial](../../kicad/switch-hf-rc1/case_fit.py) with actual lead forms, retention and connector loads. Redesign the enclosure as needed for assembly, isolation and heat. |
| Protection | [Independent circuit review](../reviews/2027-01-01-switch-hf-rc1-protection.md) | Resolve partial supply loss, RF onset, below-trip exposure, SEND interface, passive limiting and return paths. Establish limits for each supported receiver. |
| USB | [Dedicated bench image](../../firmware/RC1C.md) | Verify source switching, reset and TX override on hardware. Verify the arm, gain and bias sequence and recalibrate the ADC. Obtain a production USB identifier. |
| Receiver performance | [Older measurements](../bringup-rev06.md) | Compare weak signals in equal bandwidth and strong adjacent signals with the intended passive receive path. Make the gain decision from those results. |
| Layout | [SIM] [Routed board and electrical checks](../../kicad/switch-hf-rc1/README.md) | Verify controlled impedance against the chosen stack-up, routing, thermal limits and all connector keepouts. Require netlist, ERC, DRC, assembly and independent RF review before generating manufacturing files. |

[EST] The 100 W target needs a declared mode, duty cycle, load mismatch and ambient range. Measure RF peaks, energy and sustained leakage with a protected instrument chain and dummy loads. Test loss of each supply, abrupt RF, reset, warm restart and both receive selections. A USB status report cannot qualify hardware isolation. Keep receivers disconnected during development fault tests.

## Reproduce the offline checks

```sh
make -C firmware test
python3 -B -m unittest discover -s sim/switch_hf_rc1
python3 -B sim/switch_hf_rc1/tandem_pair.py
python3 -B -m unittest discover -s mechanical/switch_hf_rc1
python3 -B mechanical/switch_hf_rc1/check_fit.py
```

The mechanical notes also include the optional solid-model trial and verifier. No command above drives a connected board.

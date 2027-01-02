# rig-iq Switch HF RC1 · optional receive preamp

**Engineering trial only.** The drawing combines [existing compact geometry](../../kicad/rig-iq/rig-iq.kicad_pcb)
with selected [donor parts](../../kicad/tools/rev07_design.py). This study leaves the original KiCad,
enclosure, panel and fabrication outputs unchanged.

![Trial placement, component side](relay-fit.svg)

## Separate gain selection from protection

[EST] Evaluate a second Omron G6K-2F-Y-TR DC5 as K901 in place of U901 and U902 only.
Retain U801 PE42540G-Z, the independent K1001 normally closed shunt, hardware TX override,
supply supervision and receiver protection. Leave any U1001 output selection separate.
Only the sampled receive signal passes through K901. Never route transmitter power to it.

[EST] Pin mapping below follows the [Omron terminal diagram](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g6k.pdf)
and the KiCad component-side footprint. Verify orientation and continuity before applying bias.

| K901 pins | Trial connection |
|---|---|
| 6 and 3 | Input common from RXOUT_RAW and output common to RXOUT respectively |
| 7 and 2 | Short NC bypass trace between these pins, isolated from ground |
| 5 and 4 | NO path through C902, U903 ERA-3SM+ and C903 in that order |
| 1 and 8 | Positive coil supply and switched return respectively |

[EST] Use a separate 5 V coil branch with local C901 decoupling, Q903
[AO3400A](https://www.aosmd.com/res/datasheets/AO3400A.pdf) low-side driver,
R906 gate series resistor, R907 gate pull-down and D901 flyback diode
(cathode to positive). Keep coil current out of the filtered amplifier feed.
Do not apply coil power until supply and control are valid. Keep amplifier bias separately
controlled. At startup, coil and bias are off. A passive fallback would omit the gain branch
and bridge the two commons with a short controlled-impedance path. Reserve the links before routing.

[DS] Omron specifies a nominal 21.1 mA coil at 5 V and maximum operate and release times of
3 ms each under specified conditions. [EST] Allow about 106 mW while gain is selected.
Inhibit the receiver path electronically, remove bias, change selection and wait for settling.
Apply bias only for a settled gain selection with valid RX permission. Restore reception after settling.
Start with a 10 ms blanking trial and measure bounce, bias settling and
[diode-delayed release](https://components.omron.com/eu-en/ds_related_pdf/K337-E1.pdf).
Do not cycle K901 on every PTT transition. Hardware must independently isolate on TX or a fault
regardless of relay state, contact bounce or firmware. No protection credit is assigned to K901.

## Mechanical result

[EST] Board-local mm from upper left, component side, positive y down. On the 80 × 56 mm outline,
reserve K901 at (59, 27.25) rotated 180°, K1001 at (69, 35.4) and U903 at (59.4, 16.6)
rotated −90°. The relay courtyards are 9.3 × 10.5 mm each. U903 uses an estimated 6.6 mm
square including lands. C5 moves to the C1003 reserve. Move the logo and review local ground copper.

[EST] Across 29 trial component reserves the smallest courtyard separation to existing parts
and within the new group is 0.41 mm. New courtyards stay at least 1.42 mm from the outline.
The original ANT, RADIO and TAP trace segment boxes have at least 2.05, 20.45 and 1.20 mm
respectively to the new courtyards. Reroute SW_OUT and SDR_OUT. Check TX feedthrough around
the protection network, especially from ANT into U903. These geometric gaps do not establish RF isolation.

[EST] Original lid interference is 5.9 mm. Shift one 3.5 mm diameter hold-down from (58, 31.5)
to (49, 31.5). The trial STEP reimport yields one valid solid with unchanged outer bounds
within 0.0001 mm. The closed STL clears both 6 mm relay envelopes by 8 mm.
The new pin centre clears the nearest courtyard by 3.52 mm. Check hold-down stiffness, print
tolerances, magnetic interaction between the relays and actual part heights on the assembly.

[EST] This leaves the panel envelope unchanged. Remaining work includes the final clamp,
supply supervisor, passive links, ground returns, controlled impedance routing and ERC/DRC.
This placement check does not establish their fit or validate electrical performance.

## RF checks before adopting the change

[DS] The [Omron family curves](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g6k.pdf)
on page 5 use G6K-2G samples for insertion loss. [EST] Roughly 0.2–0.25 dB across two contacts
at 54 MHz is a planning estimate. Actual G6K-2F-Y loss depends on the layout.
The [PE4239 plots](https://psemi.com/wp-content/uploads/pdf/datasheets/pe4239ds.pdf)
do not establish an exact comparative loss across the entire HF band.

[SIM] With 50 Ω ports, two series contacts at 0.1 Ω each and assumed 3, 7 or 12 nH per pole,
the simplified ngspice model gives 0.019, 0.027 and 0.046 dB loss at 54 MHz.
It omits frequency-dependent contact loss, PCB parasitics, unused throws and coupling.
These results only isolate the series impedance contribution. Do not add them to the family estimate.

[EST] Both poles share one package. Screen external output-to-input feedback with the amplifier
removed and matched terminations. For a hypothetical single bridging capacitance C, the
magnitude of transmission is x / sqrt(1 + x²), where x = 2π f × 100 Ω × C.
[DS] The [ERA-3SM+ typical data](https://www.minicircuits.com/pages/s-params/ERA-3SM%2B_VIEW.pdf)
show 22.97 dB at 50 MHz and 21.13 dB at 1 GHz. [EST] Illustrative values follow.
The capacitances are assumptions. This is a sensitivity calculation, not a stability proof.

| Assumed C | Isolation at 50 MHz | Isolation at 1 GHz | Isolation minus gain at 1 GHz |
|---|---:|---:|---:|
| 0.1 pF | 50.06 dB | 24.05 dB | +2.92 dB |
| 0.3 pF | 40.51 dB | 14.65 dB | −6.48 dB |

1. [EST] Use short RF lines, continuous ground and a via fence between input and output.
   Before fitting U903, select the gain path, terminate both external ports and measure coupling
   across its empty pads using calibrated probes. Target isolation exceeding gain by at least
   10 dB through the active band. Sweep to at least 3 GHz and extend if gain remains significant.
2. [EST] Compare bypass with an equal-length through path at 1.8–54 MHz. Target ≤0.3 dB added
   loss. Check return loss, weak-signal repeatability after cycling and two-tone overload.
   Verify actual gain and noise at both band edges, including coupling capacitors and bias feed.
3. Check for oscillation with load mismatch, both gain states, supply variation and the lid fitted.
   Capture switching transients, brownout, simultaneous PTT and gain requests, and both relay
   coils interacting. Start with low-level sources and protected instruments into dummy loads.
   Repeat the independent protection qualification before attaching any SDR.

## Reproduce from the repository root

Use Python with NumPy and ngspice for the circuit check. The optional lid export also needs
the OCP bindings used by [trial_base.py](trial_base.py). Supply a new directory outside this checkout.

```sh
python3 -B mechanical/switch_hf_rc1/relay_fit.py
python3 -B -m unittest discover -s mechanical/switch_hf_rc1
python3 -B sim/switch_hf_rc1/relay_path.py
python3 -B mechanical/switch_hf_rc1/trial_lid.py /tmp/rig-iq-relay-lid-trial
```

# Switch HF RC1 mechanical screen

**The stacked pair needs a local change to the base web.** Preserving the current outer dimensions is a design goal for this trial. A new enclosure remains an option. [SIM] The new T1 pad 4 lands on a support rib in the existing base. The winding bodies have space under the lid in both scenarios. The matched pair is a mechanical proposal. RF matching, thermal limits and assembly tolerances remain open.

## Reproduce

Run from the repository root with standard-library Python. The default command reports both positive and negative results. The separate base verifier returns a failure exit code for interference.

```sh
python3 -B mechanical/switch_hf_rc1/check_fit.py
python3 -B -m unittest discover -s mechanical/switch_hf_rc1 -v
```

[PUB] The inputs are the [rev 0.6 board](../../kicad/rig-iq/rig-iq.kicad_pcb), [rev 0.7 donor board](../../kicad/rig-iq-rev07/rig-iq-rev07.kicad_pcb) for T302 and K1001, [case dimensions](../enclosure/enclosure.py), [PCB parser](../enclosure/pcbparse.py) and [assembly-coordinate base and lid meshes](../enclosure/out/). [SIM] The script clips each STL triangle to the projected test rectangle and interpolates Z at clipped vertices. This detects narrow ribs even between sampling points. Gaps are vertical projections of rectangular envelopes. They exclude solder fillets, cable bends, print distortion, winding tilt and manufacturing variation beyond the stated allowances.

## Board and matched transformers

[PUB] Keep the 80 × 56 mm board with KiCad corners (100, 100) and (180, 156) mm. Keep mounting holes, edge launches, USB, LEDs and BOOT in their existing positions. [SIM] The case parameters give 88.14 × 61.40 × 26.60 mm externally, rounded to 88.1 × 61.4 × 26.6 mm in the [case notes](../enclosure/README.md). T1 at (144, 110) mm faces 0°. T2 at (121, 128) mm faces 180°. Both 22 × 18 mm courtyards remain separated by 1.00 mm. The coax runs along X through upright rings.

[DS] [Fair-Rite 5943000301](https://fair-rite.com/product/toroids-5943000301/) uncoated dimensions give 12.95 mm maximum OD, 6.95 mm minimum ID and 4.90 mm maximum axial thickness. [EST] Budget 0.60 mm winding build per exposed face, a 0.20 mm bond line between cores and 1.00 mm below the wound body. Both transformers use the same candidate in a given row. Stacking extends the axial dimension.

| [SIM] Cores per transformer | Wound axial depth | Wound OD | Installed height | Minimum inset in courtyard | Gap under lid | Minimum stub gap in original base |
|---|---:|---:|---:|---:|---:|---:|
| Single FT50-43 | 6.10 mm | 14.15 mm | 15.15 mm | 0.525 mm | 1.85 mm | 2.20 mm |
| Two FT50-43 stacked | 11.20 mm | 14.15 mm | 15.15 mm | 0.525 mm | 1.85 mm | **−1.80 mm** at T1.4 |

[PUB] Local pad centres in mm from board footprints, before rotation. Positive Y points down. The original through-hole patterns and the stacked pattern differ despite identical courtyards.

| Pad | Single X, Y | Stacked X, Y | Drill |
|---|---:|---:|---:|
| 1 | −9.5, 0 | −9.5, 0 | 1.30 mm |
| 2 | +9.5, 0 | +9.5, 0 | 1.30 mm |
| 3 | −3.2, +8.6 | −5.8, +8.6 | 0.90 mm |
| 4 | +3.2, +8.6 | +5.8, +8.6 | 0.90 mm |
| 5 | −6.0, −4.5 | −7.5, −4.5 | 1.10 mm |

[SIM] A fixed pin pair at 11.6 mm pitch cannot use the 6.4 mm pattern. Shield pad 5 shifts 1.50 mm. Use the T302 geometry at **both** centres for the stacked trial, then reroute and check polarity against the [original net assignments](../../docs/pcb.md). Retain the single-ended shield. [PUB] The [existing coax preparation](../../docs/winding-guide-ru.md) leaves 7 mm of jacket. [SIM] This is shorter than the 9.80 mm bare stack at maximum thickness, even before bonding. The estimated wound bore is 5.75 mm and only 3.90 mm remains axially from each stacked face to the corresponding through-line hole centre.

Before freezing the footprint, request the wound assembly drawing with finished lead diameters and tolerances, polarity marks, maximum installed size, lead dress, adhesive, coax strip lengths and bend radii. Gauge a first article against the finished plated holes and actual lid. Require separate electrical and thermal qualification for each pair.

## Base relief

[SIM] The stacked T1.4 hole centre (149.80, 118.60) mm maps to (9.80, 9.40) mm in the enclosure. The web reaches board underside Z = 6.00 mm there. A [EST] 1.80 mm lead stub, as in the PCB mock, intersects it. The check uses a square spanning each drill diameter. [PUB] The existing generator's bottom keepout adds 2.00 mm radially to each hole. [SIM] Cut the following cylinders from Z = 2.00 mm to 6.20 mm, preserving the floor and existing hole reliefs. Coordinates are in the case frame in mm.

| Pad | T1 centre | T2 centre | Radius |
|---|---:|---:|---:|
| 3 | −1.80, +9.40 | −13.20, +8.60 | 2.45 mm |
| 4 | +9.80, +9.40 | −24.80, +8.60 | 2.45 mm |
| 5 | −3.50, +22.50 | −11.50, −4.50 | 2.55 mm |

### Tested STEP trial

[SIM] [trial_base.py](trial_base.py) subtracts the keepouts from a copy of the [native base](../enclosure/out/rig-iq-base.step). The original stays intact. Reproduce from the checkout root with [PUB] Python 3.14 and `cadquery-ocp-novtk` 8.0.1.1 installed in the active environment. Select a fresh directory outside the checkout. The script refuses existing output files.

```sh
python3.14 -B mechanical/switch_hf_rc1/trial_base.py ../switch-case-trial
python3 -B mechanical/switch_hf_rc1/check_fit.py --verify-base ../switch-case-trial/switch-hf-rc1-base-trial.stl
```

| [SIM] Check on the generated trial | Result |
|---|---|
| Reimported STEP | One valid solid, XYZ bounds unchanged within 0.0001 mm |
| Solid volume | 19,119.4655 to 19,059.9312 mm³, removing 59.5343 mm³ |
| Intersection with each of the 6 keepout tools | Below 0.000001 mm³ |
| Binary STL from the reopened STEP | 12,762 triangles, each edge paired with an opposite edge |
| Minimum gap under 1.80 mm stubs, both lead patterns | 2.20 mm |

[EST] The mesh verifier checks original XYZ bounds and floor height beneath both lead patterns within 0.05 mm. [SIM] The original fails at T1.4. The corrected STL passes. These checks establish geometric clearance under the model assumptions. **The modified base has not been printed or load tested.** Regenerate the enclosure from the revised PCB, inspect remaining rib strength and hold-down pin positions, and rerun intersections with actual wound assembly models.

For an optional untested OpenSCAD alternative, use `check_fit.py --write-scad` with a new file path. Export its result as binary STL in assembly coordinates and check it with `--verify-base`.

## Relay reserve

[PUB] Use the K1001 Omron G6K-2F-Y courtyard of 9.30 × 10.50 mm at 0°. [DS] [Omron G6K drawing](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g6k.pdf) gives 5.2 ± 0.2 mm height. [EST] Add 0.60 mm assembly allowance for a 6.00 mm envelope. Both options retain the original J4 SDR location.

| [SIM] Relay centre, KiCad mm | Existing overlaps | Next courtyard gap | Lid gap | Pad 6 to J4.1 centre distance |
|---|---|---:|---:|---:|
| 169.0, 135.4 | C5 | J4, 0.70 mm | 8.00 mm | 4.80 mm |
| 167.0, 130.0 | None | H4, 0.90 mm | 8.00 mm | 8.68 mm |

Try the first location if C5 can move while preserving the RF path. The second preserves existing component courtyards. Neither result includes new driver parts or routing. The distance is a straight line between pad centres. Verify both contact paths, ground return, coil polarity and off-state isolation before choosing a layout.

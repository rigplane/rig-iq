# rig-iq Switch HF RC1 · return paths and stack

[EST] The engineering board uses the [JLC06161H-7628 stack](https://jlcpcb.com/impedance) and ENIG. Keep fabrication on hold pending the mechanical, assembly and RF checks below. The impedance estimates cover straight transmission-line sections only.

## Layer assignment

[PUB] The manufacturer's nominal 1.6 mm option has the following dimensions. Select the plain **7628** suffix. The **7628D** option has different dielectric spacing. The copper and dielectric columns follow the published stack. The assignments are the [EST] design in [stack6.py](../../kicad/switch-hf-rc1/stack6.py).

| Layer | KiCad | Cu [PUB] | Dielectric below [PUB] | Function [EST] |
|---|---|---:|---|---|
| L1 | F.Cu | 35 µm | 0.2104 mm 7628 | Components, RF, local routes and ground |
| L2 | In1.Cu | 15.2 µm | 0.4000 mm core | RX reference with HF windows |
| L3 | In2.Cu | 15.2 µm | 0.2028 mm 7628 | 3V3D island, routed nets and ground, with HF windows |
| L4 | In3.Cu | 15.2 µm | 0.4000 mm core | Ground with HF windows |
| L5 | In4.Cu | 15.2 µm | 0.2104 mm 7628 | Ground beneath the HF windows and the bottom USB pair |
| L6 | B.Cu | 35 µm | — | USB, other routes and ground |

[PUB/EST] Copper plus dielectric totals 1.5544 mm, the thickness recorded in KiCad. Mask over each outer trace adds a nominal 0.01524 mm. JLCPCB lists 4.4 for prepreg permittivity, 4.6 for the generic core and 3.8 for mask. The 0.0168 loss tangent in the CAD stack is a modelling assumption from the [JITX materials table](https://docs.jitx.com/en/latest/_modules/jitxlib/jlcpcb/materials.html). Its specific 0.4 mm core model uses 4.36, included below as a sensitivity check.

[EST] The 2 mm RADIO–ANT strip and voltage takeoff share a 7.2 mm wide window through L2–L4. The L1-to-L5 dielectric path through this window is 1.2588 mm including resin in place of etched copper. Ground fence vias and transformer pads remain. The window runs between board edges, so those upper planes cannot return current across the strip. Keep both sides stitched to L5. Elsewhere the L1 receive tracks and the L6 USB pair see nearby ground at 0.2104 mm. Neither reference layer carries routed tracks. Inspect the refilled planes for antipad slots at transitions and component escapes. A zone outline alone cannot demonstrate return continuity.

## Cross-section calculations

[SIM] Quasi-static finite differences on drawn rectangular copper with mask. The estimates vary the presence of adjacent coplanar ground. The gap is measured from the signal edge to that ground. Copper thickness is 35 µm in the CAD model, with a separate 40.6 µm plated sensitivity run following the [existing solver](../../sim/vu/t6_coplanar.py). Each range covers these cases only.

| Uniform section [EST] | Coplanar gap [EST] | With adjacent ground [SIM] | Without adjacent ground [SIM] |
|---|---:|---:|---:|
| HF through strip, 2 mm, L5 reference | 1 mm | 49.76–49.88 Ω | 53.18–53.27 Ω |
| RX, 0.34 mm, L2 reference | 0.4 mm | 48.97–49.30 Ω | 49.99–50.27 Ω |
| U801 neck, 0.25 mm | 0.4 mm | 56.62–57.07 Ω | 57.86–58.26 Ω |
| FWD sample bus, 0.60 mm | 0.4 mm | 35.57–35.74 Ω | 36.21–36.35 Ω |
| USB horizontal, 0.21 mm each, 0.17 mm pair gap | 0.25 mm | 92.8–94.2 Ω differential | 94.6–96.0 Ω differential |
| USB diagonal, 0.21 mm each, 0.1577 mm pair gap | 0.25 mm | 91.0–92.4 Ω differential | 92.7–94.1 Ω differential |

[SIM] To repeat the RX and USB calculations, run the following from the repository root with NumPy. The USB diagonal gap comes from the perpendicular distance between the [routed track centres](../../kicad/switch-hf-rc1/board.py).

```python
from sim.vu import t6_coplanar as line

for line.T in (0.035, 0.0406):
    for w in (0.34, 0.25, 0.6):
        print(w, [line.single(w, gap)[0] for gap in (0.4, None)])
    for spacing in (0.17, 0.52 / 2**0.5 - 0.21):
        print(spacing, [2 * line.coupled(0.21, spacing, gap)[1] for gap in (0.25, None)])
```

[SIM] For HF, adapt a scratch copy of [t8_hf_wide.py](../../sim/vu/t8_hf_wide.py). Use mm and the top of L5 as the grounded boundary. Set H_CORE to 1.0332 so Y_L2 is 1.0332 and Y_L1 is 1.2588. In solve(), duplicate the grounded L2 side rectangles at y = 0.4000–0.4152 and 0.6180–0.6332. Add these four y coordinates to the mesh marks. Use ER_PP between 0.4000 and 0.6332, including both etched gaps, and ER_CORE in the cores. Run line(2, gap, 3.6, fine=0.006) with gap equal to 1 or None and T1 equal to 0.035 or 0.0406. A 0.009 mm mesh changes the results by less than 0.03 Ω. Substituting core permittivity 4.36 gives 50.35–50.48 Ω with coplanar ground.

[EST] Repeat with the supplier's etched profile. Measure a coupon and verify the assembled HF path with the real transformers and terminations. The model excludes the SMA transitions, fences, holes, tee, transformer bodies, return discontinuities and USB fanouts. It cannot certify impedance, voltage withstand, temperature rise, receiver protection or USB compliance.

## Fabrication checks

- [PUB/EST] [JLCPCB's rigid-board capabilities](https://jlcpcb.com/capabilities/pcb-capabilities) list 0.09 mm multilayer trace and spacing for 1 oz and a preferred via drill of at least 0.20 mm. [Offline tests](../../kicad/switch-hf-rc1/test_stack6.py) enforce a 0.15 mm track floor, 0.20 mm through-via drill, 0.12 mm radial via ring and 0.20 mm between via holes. Review finished plated holes, copper-to-hole clearance, solder mask and paste separately.
- [PUB/EST] The published ±10% tolerance on nominal 1.6 mm boards spans 1.44–1.76 mm. Check the end-launch fit, shield slots, enclosure, panel tabs and exposed SMA edge pads against the actual fabrication drawing. Confirm the selected via process and mask openings. Run zone refill, full DRC with schematic parity and a review of each internal copper image on every reroute.

## U801 land pattern

[DS] The local [PE42540-HF footprint](../../kicad/switch-hf-rc1/rc1.pretty/PE42540-HF.kicad_mod) follows [pSemi DOC-77985-6.01, Fig. 22, detail B](https://psemi.com/pdf/datasheets/pe42540ds.pdf#page=14). The 32 perimeter lands are 0.34 × 0.485 mm at 0.50 mm pitch across a 4.90 mm envelope. The exposed ground land is 3.08 mm square. [EST] Keep the board's package orientation with pin 1 at lower left when viewed from above. Check feeder rotation and the package dot against the board mark before assembly.

[PUB/EST] JLCPCB lists a 0.15 mm minimum gap between different-net SMD pads. Including the polygon stroke, the original corner pairs 1/2, 7/8, 17/18 and 23/24 were about 0.13 mm apart. The local pattern uses zero-stroke filled polygons and 1:1 mask openings. It has a 0.16 mm row gap and a 45° bevel at the facing corners of adjacent rows. A 0.0611 mm bevel leg leaves 0.4239 mm of the long edge, matching the drawing's 0.424 mm to its displayed precision and keeping the diagonal gap at least 0.15 mm. The embedded anchor lies inside the copper polygon. The [router geometry tests](../../kicad/switch-hf-rc1/test_lga.py) check all 528 copper pairs, including the same-net corners.

[EST] Retain the donor's four 1.10 mm square paste windows on 1.50 mm centres over pad 33. Their combined area is 4.84 mm², or 51.0% of the exposed land. Confirm the apertures, finished mask webs, central pad via treatment, voiding and solder volume with the assembler. The paste pattern is an engineering choice independent of the pSemi copper dimensions.

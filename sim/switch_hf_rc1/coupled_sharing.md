# RC1-D TAP current sharing, dissipation and ADC range

[EST] Use **twelve BAT15 packages at TAP_HF**, 8.2 Ω series arms, a 390 Ω midpoint shunt and 18 kΩ at R612 for the next fixture. Keep the four FS_NODE diodes. [SIM] The [coupled screen](coupled.md) shows the extra RX loss and missed cold trip. A receiver still requires advance SEND, measured isolation and verified input limits. Near-total reflection is a fault simulation only.

## How many packages share the current?

[SIM] The [selected rows](coupled_sharing.csv) come from 1,810 transient cases. To isolate the effect of package count, the initial sweep retains 6.8 Ω arms, R612 at 22 kΩ and the RC1-D FWD termination. Each row below reports the largest forward lead peak over the complete run and the largest peak in the final four cycles, taken independently over reflection phase. The selector presents 1 MΩ. Incident power is 100 W and both ideal winding ratios are shifted by +1 dB.

| TAP packages | SWR 3, 1.8 MHz, mA | SWR 3, 54 MHz, mA | Γ magnitude 0.99, 1.8 MHz, mA | Γ magnitude 0.99, 54 MHz, mA |
|---:|---:|---:|---:|---:|
| 4 | 130.60 / 108.04 | 130.22 / 107.77 | 237.89 / 208.03 | 237.59 / 207.47 |
| 6 | 100.55 / 84.00 | 100.16 / 83.70 | 178.94 / 157.07 | 178.44 / 156.46 |
| 8 | 83.19 / 70.06 | 82.84 / 69.79 | 145.01 / 127.81 | 144.58 / 127.25 |
| 12 | 63.79 / 54.41 | 63.51 / 54.18 | 107.53 / 95.40 | 107.17 / 94.94 |

[SIM] In the finer hot sweep at 1.8 MHz, Γ magnitude 0.99, the 6.8 Ω arms give 148.43 mA with eight packages and 110.75 mA with twelve. With 8.2 Ω arms and twelve packages the highest peak is **106.53 mA at 29°**, just 3.47 mA below the published forward-current figure. At 54 MHz the corresponding maximum is 106.15 mA at 28°. For SWR 3, the largest startup peak is 63.90 mA at 227° and 1.8 MHz. Maximum final-window peaks with the selected population are 94.86 mA at Γ magnitude 0.99 and 55.15 mA at SWR 3, both at 0°.

[SIM] At the 29° peak one lead takes 106.53 mA and the other five forward-oriented leads take 52.95 mA each **at the same instant**. The first lead carries 28.69% of that polarity's current. The common return carries 371.28 mA. At the same phase, extending the run from 16 to 64 cycles and doubling step density gives 106.53 mA on startup and 94.69 mA in the final window.

[DS] [Infineon BAT15-03W table 2](https://www.infineon.com/assets/row/public/documents/24/49/infineon-bat15-03w-ds-en.pdf) lists 110 mA forward current and 100 mW per package at solder temperatures up to 78 °C. [EST] Lead peaks include displacement current. The table gives no applicable repetitive RF waveform limit. Package matching, trace and return inductance, unequal thermal paths and RF turn-on shape could consume the numerical margin. Obtain waveform limits and measure current sharing before assigning any rating.

## Joint stresses

[SIM] Independent maxima from the sharing profiles for the selected population, rounded up. Each maximum retains its actual joint row in the CSV. In particular, the two arm maxima occur with opposite resistor errors. Dissipation uses the final four cycles. This electrical model does not predict temperatures.

| Quantity | SWR 3 | Γ magnitude 0.99 |
|---|---:|---:|
| R806 | 117.33 mW | 457.34 mW |
| R807 | 5.19 mW | 15.65 mW |
| R808 | 111.20 mW | 435.28 mW |
| R601 | 100.85 mW | 145.90 mW |
| R301 | 0.467 W | 0.668 W |
| R301–R304 together | 1.800 W | 2.576 W |
| Hottest TAP package | 9.13 mW | 19.54 mW |

[SIM] At Γ magnitude 0.99 and 0°, R806 is highest with the weak hot detector, nominal clamps, a terminated switch and R806/R807/R808 errors of +1/−1/−1%. R808 peaks at −1/+1/+1%. R601 peaks at −1/−1/−1% with the strong hot detector. [EST] The [assembly](../../kicad/switch-hf-rc1/design.py) assigns 0.75 W to each series arm. Verify mounted derating, solder temperatures and enclosure heating with both arms, terminations and cores active.

[SIM] In the divider profile at 1.8 MHz, 0°, nominal diodes, strong hot detector and terminated switch, the estimated amplifier demand is (peak DIV_HF + 2 mV) × (1 + 22 × 1.01 / 0.99). This extrapolates linear gain before clipping. It omits output swing limits, ADC sampling transients and rail backfeed.

| R612 | SWR 3, V | Margin at 3 V | Γ magnitude 0.99, V | Margin at 3 V |
|---:|---:|---:|---:|---:|
| 22 kΩ | 2.922 | 78 mV | 3.247 | −247 mV |
| 20 kΩ | 2.706 | 294 mV | 3.007 | −7 mV |
| **18 kΩ** | **2.483** | **517 mV** | **2.759** | **241 mV** |

[SIM] Including the pad errors in the heat profile raises the largest DIV_HF peak to 115.84 mV at Γ magnitude 0.99, leaving about 237 mV by the same estimate. [EST] Recalibrate the RF indication after changing R612. The comparator still sees undivided OUT_HF.

## Reproduce and inspect

[SIM] Run from this directory with Python 3 and ngspice 44.2. The default output keeps complete rows for extrema within each profile, count, frequency, reflection magnitude, arm value and divider. Use `--full` for all rows or `--profile` to rerun a subset.

```sh
python3 -B coupled_sharing.py > coupled_sharing.csv
python3 -B coupled_sharing.py --profile fine --full > fine.csv
python3 -B coupled_sharing.py --profile confirm
python3 -B -m unittest -v test_coupled_sharing
```

[EST] The [script](coupled_sharing.py) uses the same nonlinear network as [coupled.py](coupled.py). A single nominal antiparallel pair shares the node with identical higher-forward-drop pairs in mixed mode. Each branch has 1.8 nH lead inductance. A fixed 0.15 nH common return is shared at every population. The simulation omits layout extraction, self-heating, saturation, source foldback, cable delay and switch dynamics.

- [SIM] `phase` and `candidate` use a 15° grid at Γ magnitudes 0.5 and 0.99 for the initial and selected populations respectively. `between` checks 0.75, 0.90, 0.95 and 0.975. The series load matches each requested Γ at the fundamental. Other circuits with identical fundamental impedance can have different startup and harmonic behavior.
- [SIM] `fine` uses 1° steps at 210–240° for SWR 3 and 15–45° for Γ magnitude 0.99. `opposite` also checks 195–225° at 0.975 and 0.99. Both hot detector corners use −1/+1/−1% pad errors. `heat` evaluates every ±1% pad combination at 0° with four selected detector, clamp and selector combinations. These grids leave untested cases between samples.
- [SIM] `start` and `end` describe the first and last four cycles. `peak_mA` covers the whole observation interval. `peer_mA` is a same-polarity second lead sampled at the first pair's peak, while `peer_peak_mA` is its own maximum. `bank_mA` measures the common return including the opposite polarity. The normal window is 16 cycles at a minimum of 72 steps per cycle. A guard cycle avoids endpoint interpolation errors and is excluded. `confirm` uses 64 cycles at 144 steps per cycle. `divider` uses 44 cycles at 128 steps per cycle. Use the longer detector transients in [coupled.csv](coupled.csv) to assess sensitivity.

## RC1-D routed sensitivity

[SIM] The [additional sweep](tap_route.csv) uses the four previous peak cases, each with six low-forward-drop pair locations and three series inductance assumptions. From this directory run `python3 -B tap_route.py > tap_route.csv`. [EST] The 0.25 mm trunk feeds at Y = 28.275 mm from the top. Four pairs branch above and two below. The [deck](tap_route.py) models series segments at 0.25 / 0.50 / 0.80 nH/mm with 3 mΩ/mm, plus 1.25 mm branches per package. This is sensitivity analysis rather than extraction. Ground, lead and via mutual coupling, feed from R808, pad capacitance, winding geometry, temperature gradients and actual part dispersion need correlation.

[SIM] Peak among the twelve package currents across the 72 cases reaches 63.98 / 66.04 mA at SWR 3 and 106.72 / 112.02 mA at reflection magnitude 0.99, for 1.8 / 54 MHz respectively. At 54 MHz the latter exceeds the 110 mA comparison value. The earlier lumped 106.53 mA maximum cannot justify clearance. A rating for forward current does not qualify repetitive RF transients.

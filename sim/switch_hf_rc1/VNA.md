# Recheck the assembled rev 0.6 control with a NanoVNA

The [USB bench tool](../../tools/nanovna/README.md) captures the active frequency grid on compatible text-console firmware. Check the physical reference planes before every run.

Use a powered board at VNA small-signal level only. Disconnect the transmitter, real antenna and receiver physically. Do not desolder the windings. The SDR jack is a measurement port. Record the board ID, firmware, limiter population, USB supply, coupler orientation, cables, calibration and ambient temperature. The [rev 0.6 log](../../docs/bringup-rev06.md) separates the original run from the later 1N5711 modification at J4. Each board configuration needs its own record.

## Capture three sweeps

[EST] Use 50 Ω terminations, calibrate at the cable ends and verify the through and load standards. Set the same 1.8–54 MHz grid for every run. The historical sweep used 101 points and 100 Hz IF bandwidth [MEAS]. Keep the calibration, IF bandwidth, drive, averaging, cable routing and reference planes fixed. Select TAP and verify the receive path. On a different board, verify gain bypass separately. Terminate the unused RX ANT port.

| File | VNA source | VNA measurement port | Other 50 Ω termination |
|---|---|---|---|
| A.s2p | ANT | SDR | RADIO |
| B.s2p | RADIO | SDR | ANT |
| through.s2p | ANT | RADIO | SDR |

Retain the original complex files. Export Touchstone v1 with a single explicit option line such as `# Hz S RI R 50`. Each record contains frequency followed by the S11, S21, S12 and S22 pairs in that order. All three files must use the same unit (Hz, kHz, MHz or GHz), representation (RI, MA or DB) and frequencies. Blank lines and `!` comments are allowed. Wrapped lines must end after a complete pair. The importer rejects nonfinite values and zero S11 or S21 magnitudes. Use RI if DB exports contain infinities for unused reverse terms. Only the operator can verify cable connections, actual port assignments and settings recorded in free-form comments.

## Bound measurement error before screening

[EST] Determine an upper bound `e` on the absolute additive **complex** error of every S11 and S21 value used below, normalized to the incident wave. Include coherent leakage, residual calibration and mismatch errors, repeatability after reconnecting, and noise. Use both directions, terminated blanks and known standards. Take the largest applicable bound across traces and frequencies. Express it as `ERROR_DB = 20 log10(e)`. A single noise-floor reading or the unpowered response does not establish this bound. If it is unknown, keep the original sweeps and withhold acceptance.

From the repository root, with `ERROR_DB` set to the measured bound in signed dB, run

```sh
python3 -B sim/switch_hf_rc1/vna_import.py A.s2p B.s2p through.s2p --error-db "$ERROR_DB" -o sweep.csv &&
python3 -B sim/switch_hf_rc1/tandem_pair.py --sweep sweep.csv
```

Use a fresh CSV name. Run the second command only after the first succeeds. For a deliberately narrower 1.8–30 MHz capture add `--stop-mhz 30` to both commands. The importer checks coverage and requires identical grids without interpolation. It takes A.S21, B.S21, through.S21 and the **largest** signed S11 of the three runs. S12 and S22 can be placeholders on a forward-only instrument. The CSV uses signed log magnitudes. A successful conversion says nothing about performance.

[EST] See the [board screen](README.md) for absolute and uncertainty limits. Directivity is A minus B in dB. With linear magnitudes a and b, the lower estimate is `20 log10((a − e)/(b + e))` when a exceeds e. This tests the complete powered receive path. Retain the result as a rev 0.6 reference. A different core stack, board layout or detector requires separate checks. These captures cannot qualify an isolated pair, FWD threshold, TX isolation, heating or receiver safety.

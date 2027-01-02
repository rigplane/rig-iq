# NanoVNA-H USB bench tool

Local host tool for a NanoVNA with an echoing text console and the `ch> ` prompt.
Uses Python 3 and the POSIX standard library on macOS or Linux. No GUI, network,
background polling, port autodetection by probing, or flash operations. Run from
the repository root. Store captures outside the source tree.

[PUB] Protocol references are the [NanoVNA-H/D firmware](https://github.com/DiSlord/NanoVNA-D/blob/master/main.c)
and the [console command notes](https://github.com/Ho-Ro/nanovna-tools/blob/main/shellcommands.txt).
[SIM] Tests exercise a host pseudo-terminal and simulated replies. Check the
actual firmware before adopting this procedure. Other firmware can differ.

## Connect and identify

Use a USB data cable. Leave the RF ports disconnected for identification.
Close other serial programs. Listing ports does not open them. Identify the
new port by comparing before and after connection. Never probe an unrelated
instrument. Set PORT to that device path in your shell.

```sh
VNA=tools/nanovna/nanovna.py
python3 -B "$VNA" ports
python3 -B "$VNA" probe "$PORT"
python3 -B "$VNA" status "$PORT"
```

[EST] The probe requests only version and help. Status also reads active sweep
and calibration flags, plus bandwidth, S21 offset and electrical delay when
listed. The delay query may describe only S11. Check both port extensions,
smoothing, power and IF bandwidth on the instrument. A correction flag does
not prove that calibration is valid for these cables, grid or reference planes.

## Optional active changes

Use these only after confirming the instrument and preserving any calibration
needed later. They replace live instrument state. There is no automatic recall,
save or restoration of the previous state. Setting a grid can invalidate calibration.

```sh
python3 -B "$VNA" set-grid "$PORT" 1800000 54000000 101 --change-active
```

[EST] To calibrate, follow the instrument manual. After each physical connection
issue one separate `cal-step` with the appropriate name. Do not batch these steps.
`begin` clears active calibration flags using `cal reset` and should be used
only when starting an intentional recalibration. The remaining steps are
`open`, `short`, `load`, `isolation`, `through`, and `done`. Example after
connecting the open standard at the reference plane during a new calibration

```sh
python3 -B "$VNA" cal-step "$PORT" open --change-active
```

Confirm each result on the display. Verify with independent standards before
measuring the board. No slot write, firmware update or device reset is exposed.

## Capture

Disconnect the transmitter, antenna and receiver. Follow the
[three connection maps](../../sim/switch_hf_rc1/VNA.md). Choose an unused run
directory outside the repository using RUN. Connect only one arrangement at a
time. Example for the ANT to SDR connection

```sh
mkdir -p "$RUN"
python3 -B "$VNA" capture "$PORT" "$RUN/A" --hf --repeat 3 --resume \
  --note "Record board revision, J4 state, calibration ID, cables and planes here"
```

[EST] Use a different directory name for each connection, e.g. B and through.
The directory name determines the output stem. Repeats use the same wiring.
Repeat with a new run after reconnecting to check connector repeatability.
Use the same calibration, gain state, termination and settings throughout.

[PUB] Each scan requests frequency, complex S11 and complex S21 together using
the current span and point count, output mask 7. The instrument sources a test
signal and normally pauses its display sweep. The explicit `--resume` option
restarts sweeping even if the display had been paused before. Without that
option the scan leaves the display paused. After a timeout or disconnect the
tool stops issuing commands. Inspect the instrument before reconnecting.
Failed reads are never retried automatically.

[EST] The optional `--hf` check requires 101 points from 1.8 to 54 MHz and
rejects a reported nonzero S21 offset for normal captures. The portable
set-grid action is limited to 101 points. A normal capture requires the known
correction flag. Use `--diagnostic` only for troubleshooting. It permits
uncorrected scans and labels files accordingly. Do not use them for acceptance.

- Individual text replies (echo, prompt and outside whitespace removed) and
  per-run Touchstone files preserve the measured complex pairs.
- The main Touchstone and CSV use the complex arithmetic mean. CSV includes
  magnitude in dB, phase in degrees and the maximum absolute complex deviation
  from the mean per point. This deviation alone is not a measurement error bound.
- S12 and S22 are unmeasured placeholders. The graph shows forward data only.
  A zero magnitude leaves the dB and phase fields empty and blocks HF import.
- `metadata.json` is the completion marker. It records UTC start, settings,
  firmware, flags and notes. Discard any directory without that marker.
  Existing directories are never reused. Record external evidence separately.

[EST] For a reviewed measurement error bound use the existing importer

```sh
python3 -B sim/switch_hf_rc1/vna_import.py "$RUN/A/A.s2p" "$RUN/B/B.s2p" \
  "$RUN/through/through.s2p" --error-db "$ERROR_DB" -o "$RUN/sweep.csv" &&
python3 -B sim/switch_hf_rc1/tandem_pair.py --sweep "$RUN/sweep.csv"
```

## Offline checks

```sh
python3 -B -m unittest discover -s tools/nanovna -v
```

The tests create temporary files and a pseudo-terminal. They never open an
external serial device. The synthetic results are not bench measurements.

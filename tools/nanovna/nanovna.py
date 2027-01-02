#!/usr/bin/env python3
"""NanoVNA-H USB text console, standard library only. See README.md."""
import argparse
import cmath
from contextlib import contextmanager
import csv
from datetime import datetime, timezone
import fcntl
import glob
import json
import math
import os
from pathlib import Path
import re
import select
import sys
import tempfile
import termios
import time
import tty

from trace_plot import draw

HF = (1_800_000, 54_000_000, 101)
PROMPT = b"ch> "
OPTIONS = ("sweep", "cal", "bandwidth", "s21offset", "edelay")
NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", re.ASCII)


def ports():
    """Enumerate USB serial candidates without opening any of them."""
    return sorted({p for prefix in ("cu.usbmodem", "cu.usbserial", "cu.wchusbserial",
                                    "ttyACM", "ttyUSB") for p in glob.glob("/dev/"+prefix+"*")})


@contextmanager
def device(path):
    fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    saved = None
    exclusive = False
    try:
        if not os.isatty(fd):
            raise ValueError("Select a serial device")
        if hasattr(termios, "TIOCEXCL"):
            fcntl.ioctl(fd, termios.TIOCEXCL)
            exclusive = True
        saved = termios.tcgetattr(fd)
        tty.setraw(fd, termios.TCSANOW)
        raw = termios.tcgetattr(fd)
        raw[2] |= termios.CLOCAL | termios.CREAD
        raw[2] &= ~(getattr(termios, "CRTSCTS", 0) | termios.HUPCL)
        raw[4] = raw[5] = termios.B115200
        termios.tcsetattr(fd, termios.TCSANOW, raw)
        termios.tcflush(fd, termios.TCIFLUSH)
        yield Shell(fd)
    finally:
        try:
            if saved is not None:
                termios.tcsetattr(fd, termios.TCSANOW, saved)
        finally:
            try:
                if exclusive and hasattr(termios, "TIOCNXCL"):
                    fcntl.ioctl(fd, termios.TIOCNXCL)
            finally:
                os.close(fd)


class Shell:
    """One synchronous request at a time. Never retry an incomplete sweep."""
    def __init__(self, fd):
        self.fd = fd
        self.in_sync = True

    def query(self, cmd, timeout=5):
        if not self.in_sync:
            raise ValueError("Unsynchronized console. Inspect the display before reconnecting.")
        if not re.fullmatch(r"[a-z0-9]+(?: [a-z0-9]+)*", cmd):
            raise ValueError("Invalid command")
        self.in_sync = False
        deadline = time.monotonic() + timeout
        packet = (cmd + "\r").encode("ascii")
        if os.write(self.fd, packet) != len(packet):
            raise OSError("Short console write")
        buf = bytearray()
        while True:
            left = deadline - time.monotonic()
            if left <= 0 or not select.select([self.fd], [], [], left)[0]:
                raise TimeoutError(f"No complete reply to {cmd!r}. Check the cable and sweep state.")
            block = os.read(self.fd, 8192)
            if not block:
                raise OSError("Instrument disconnected")
            buf.extend(block)
            if len(buf) > 1_000_000:
                raise ValueError("Overlong console response")
            if not buf.endswith(PROMPT):
                continue
            raw = bytes(buf[:-len(PROMPT)]).replace(b"\r", b"\n")
            # Some CDC implementations emit an initial banner and unsolicited prompt.
            # Match this command's echo even when the transport fragments either prompt.
            echo = re.search(rb"(?:^|\n|ch> )"+re.escape(cmd.encode())+rb"\n", raw)
            if not echo:
                continue
            reply = raw[echo.end():].decode("utf-8", errors="replace").strip()
            self.in_sync = True
            if reply.lower().startswith(("usage:", "error", "unknown command")) or reply == cmd+"?":
                raise ValueError(f"{cmd}: {reply!r}")
            return reply


def probe(shell):
    version = shell.query("version")
    help_text = shell.query("help")
    if not version or not help_text:
        raise ValueError("No firmware version or command list")
    return {"version": version, "commands": sorted(set(re.findall(r"[a-z][a-z0-9_]*", help_text)))}


def status(shell, identity):
    available = identity["commands"]
    if not {"frequencies", "data", "cal", "sweep"} <= set(available):
        raise ValueError("Not a recognized NanoVNA-H text console. Use probe only.")
    return {cmd: shell.query(cmd) for cmd in OPTIONS if cmd in available}


def grid(spec):
    try:
        a, b, n = map(int, spec.split())
    except ValueError:
        raise ValueError(f"Expected start stop points, got {spec!r}") from None
    if not (0 < a < b <= 4294967295 and 2 <= n <= min(10001, b-a+1)):
        raise ValueError("Invalid sweep grid")
    return a, b, n


CAL_STEPS = {"begin": "reset", "open": "open", "short": "short", "load": "load",
             "isolation": "isoln", "through": "thru", "done": "done"}


def set_grid(shell, identity, span):
    previous = status(shell, identity)
    requested = grid(" ".join(map(str, span)))
    if requested[2] > 101:
        raise ValueError("Use at most 101 points for portable NanoVNA-H setup")
    shell.query("sweep %d %d %d" % requested)
    current = status(shell, identity)
    if grid(current["sweep"]) != requested:
        raise ValueError(f"Instrument reports {current['sweep']!r}. Check the display before proceeding.")
    return {"before":previous, "after":current}


def calibrate(shell, identity, step):
    before = status(shell, identity)
    shell.query("cal "+CAL_STEPS[step],60)
    after = status(shell,identity)
    if before["sweep"] != after["sweep"]:
        raise ValueError("Sweep changed during calibration. Check the display.")
    if step == "done" and "cal'ed" not in after["cal"].lower().split():
        raise ValueError("Calibration application not confirmed. Check the display.")
    return {"step":step, "before":before, "after":after}


def parse(text, span):
    a, b, n = span
    rows = []
    for line in text.splitlines():
        if not line.strip():
            continue
        fields = line.split()
        if (len(fields) != 5 or not fields[0].isascii() or not fields[0].isdigit()
                or not all(NUMBER.fullmatch(x) for x in fields[1:])):
            raise ValueError(f"Bad scan row {len(rows)+1}: {line[:100]!r}")
        f = int(fields[0])
        s11, s21 = complex(*map(float,fields[1:3])), complex(*map(float,fields[3:]))
        if not all(math.isfinite(abs(s)) for s in (s11,s21)):
            raise ValueError("Nonfinite sweep value")
        expected = a + (b-a)*len(rows)/(n-1)
        if (rows and rows[-1][0] >= f) or abs(f-expected) > 1.01:
            raise ValueError(f"Unexpected frequency {f} at row {len(rows)+1}")
        rows.append((f,s11,s21))
    if len(rows) != n or rows[0][0] != a or rows[-1][0] != b:
        raise ValueError(f"Expected {n} points from {a} to {b} Hz, received {len(rows)}")
    return rows


def average(traces):
    freqs = [r[0] for r in traces[0]]
    if any([r[0] for r in t] != freqs for t in traces):
        raise ValueError("Frequency grids differ between repeats")
    count = len(traces)
    def mean(values):
        return complex(math.fsum(z.real/count for z in values),
                       math.fsum(z.imag/count for z in values))
    return [(row[0],mean([t[i][1] for t in traces]),mean([t[i][2] for t in traces]))
            for i,row in enumerate(traces[0])]


def db(z):
    return 20*math.log10(abs(z)) if z else None


def touchstone(path, rows, note):
    with path.open("x", encoding="ascii") as out:
        out.write(f"! NanoVNA forward sweep. {note}\n")
        out.write("! S12 and S22 are unmeasured zero placeholders.\n# Hz S RI R 50\n")
        for f,r,t in rows:
            out.write(f"{f} {r.real:.17g} {r.imag:.17g} {t.real:.17g} {t.imag:.17g} 0 0 0 0\n")


def export(folder, label, traces, meta, replies):
    mean = average(traces)
    note = "Calibration status in metadata.json. Verify reference planes separately."
    if meta["diagnostic"] or not meta["correction_flag"]:
        note = "WARNING: diagnostic only. Do not use for acceptance."
    for i,(rows,raw) in enumerate(zip(traces,replies),1):
        touchstone(folder/f"run-{i:03d}.s2p",rows,note)
        (folder/f"run-{i:03d}.txt").write_text(raw+"\n",encoding="ascii")
    touchstone(folder/(label+".s2p"),mean,note+f" Complex mean of {len(traces)}.")
    with (folder/(label+".csv")).open("x",encoding="ascii",newline="") as out:
        writer = csv.writer(out,lineterminator="\n")
        writer.writerow(["frequency_hz"]+[ch+"_"+col for ch in ("s11","s21")
                         for col in ("real","imag","db","degrees","max_complex_deviation")])
        for i,(f,r,t) in enumerate(mean):
            data = [f]
            for ch,z in enumerate((r,t),1):
                deviation = max(abs(tr[i][ch]-z) for tr in traces)
                data.extend((z.real,z.imag,db(z),math.degrees(cmath.phase(z)) if z else None,deviation))
            writer.writerow(data)
    (folder/"trace.svg").write_text(draw(mean,meta["diagnostic"]),encoding="utf-8")
    levels = [db(t) for f,r,t in mean if t]
    meta.update(points=len(mean), repeats=len(traces), label=label,
                first_hz=mean[0][0], last_hz=mean[-1][0],
                last_s21_db=db(mean[-1][2]), min_s21_db=min(levels, default=None),
                max_s21_db=max(levels, default=None),
                has_zero_magnitude=any(not r or not t for f,r,t in mean))
    (folder/"metadata.json").write_text(json.dumps(meta,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def capture(shell, identity, dest, *, count=1, hf=False, diagnostic=False,
            resume=False, note="", timeout=60):
    dest = Path(dest)
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}",dest.name):
        raise ValueError("Use a simple new directory name such as A, B or through")
    if not 1 <= count <= 50 or not 1 <= timeout <= 600:
        raise ValueError("Expected 1 to 50 repeats and 1 to 600 seconds per scan")
    if not dest.parent.is_dir() or os.path.lexists(dest):
        raise ValueError("Create the parent directory first and choose an unused name")
    if "scan" not in identity["commands"] or (resume and "resume" not in identity["commands"]):
        raise ValueError("Missing scan or resume capability")
    before = status(shell,identity)
    spec = grid(before["sweep"])
    if hf and spec != HF:
        raise ValueError("HF reference requires the active 1800000 54000000 101 sweep")
    corrected = "cal'ed" in before["cal"].lower().split()
    if not corrected and not diagnostic:
        raise ValueError("No recognized calibration flag. Verify calibration or use --diagnostic.")
    if hf and not diagnostic and float(before.get("s21offset","0")) != 0:
        raise ValueError("Nonzero S21 offset. Check the instrument before the HF reference run.")
    command = "scan %d %d %d 7" % spec
    meta = dict(utc=datetime.now(timezone.utc).isoformat(),version=identity["version"],
                settings=before, correction_flag=corrected, diagnostic=diagnostic,
                command=command, note=note, resume_requested=resume)
    traces, replies = [], []
    with tempfile.TemporaryDirectory(prefix=".vna-",dir=dest.parent) as tmp:
        try:
            for _ in range(count):
                response = shell.query(command,timeout)
                replies.append(response)
                traces.append(parse(response,spec))
        finally:
            if resume and shell.in_sync:
                shell.query("resume")
        if status(shell,identity) != before:
            raise ValueError("Settings changed during acquisition. No capture published.")
        export(Path(tmp),dest.name,traces,meta,replies)
        # Publish only completed bundles. Never reuse an existing directory.
        dest.mkdir(mode=0o700)
        # Publish the completion marker last, even if disk I/O is interrupted.
        for file in sorted(Path(tmp).iterdir(),key=lambda x:x.name=="metadata.json"):
            file.rename(dest/file.name)
    return meta


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    actions=parser.add_subparsers(dest="action",required=True)
    actions.add_parser("ports",help="list USB candidates without opening ports")
    for name,help_text in (("probe","query version and help only"),("status","read sweep and calibration flags"),
                           ("capture","scan the active grid into a new directory")):
        p=actions.add_parser(name,help=help_text,allow_abbrev=False)
        p.add_argument("port", help="explicit USB serial port, e.g. /dev/cu.usbmodem...")
    p.add_argument("dest",type=Path,help="new capture directory, e.g. session/A")
    p.add_argument("--repeat",type=int,default=1)
    p.add_argument("--hf",action="store_true",help="require the rig-iq reference grid")
    p.add_argument("--diagnostic",action="store_true",help="permit a diagnostic sweep without known calibration")
    p.add_argument("--resume",action="store_true",help="restart the front-panel sweep after the scans")
    p.add_argument("--note",default="",help="identify calibration, instrument settings, cables and DUT state")
    p.add_argument("--timeout",type=int,default=60,help="seconds per scan")
    for name in ("set-grid","cal-step"):
        q=actions.add_parser(name,help="explicitly change active instrument state",allow_abbrev=False)
        q.add_argument("port")
        q.add_argument("--change-active",required=True,action="store_true",
                       help="allow replacement of volatile sweep or calibration state")
        if name=="set-grid":
            q.add_argument("span",type=int,nargs=3,metavar=("START_HZ","STOP_HZ","POINTS"))
        else:
            q.add_argument("step",choices=CAL_STEPS)
    a=parser.parse_args()
    try:
        if a.action=="ports":
            result={"usb_serial_candidates":ports()}
        else:
            if a.port not in ports():
                raise ValueError("Port is not a listed USB candidate. Check the data cable and run ports.")
            with device(a.port) as shell:
                identity=probe(shell)
                if a.action=="probe":
                    result=identity
                elif a.action=="status":
                    result=dict(identity,settings=status(shell,identity))
                elif a.action=="set-grid":
                    result=set_grid(shell,identity,a.span)
                elif a.action=="cal-step":
                    result=calibrate(shell,identity,a.step)
                else:
                    result=capture(shell,identity,a.dest,count=a.repeat,hf=a.hf,diagnostic=a.diagnostic,
                                   resume=a.resume,note=a.note,timeout=a.timeout)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,ValueError,OverflowError,termios.error) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()

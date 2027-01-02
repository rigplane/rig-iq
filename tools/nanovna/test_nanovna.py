"""Simulated instruments only. Never enumerate or open physical devices."""
import csv
import json
import math
import os
from pathlib import Path
import pty
import select
import sys
import tempfile
import termios
import threading
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch

import nanovna as nv

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"sim/switch_hf_rc1"))
import vna_import


def sweep(gain, imag=0.0):
    return "\r\n".join(f"{1_800_000+522_000*i} 0.04 0.02 {gain:.10e} {imag} " for i in range(101))


class Fake:
    def __init__(self):
        self.in_sync = True
        self.history = []
        self.replies = {"version":"1.2.test", "help":"Commands: cal sweep resume scan frequencies data bandwidth s21offset",
                        "sweep":"1800000 54000000 101","cal":"load Es Er Et isoln cal'ed",
                        "s21offset":"0.000000","bandwidth":"bandwidth 39 (100Hz)",
                        "resume":"", "scan 1800000 54000000 101 7":sweep(.1)}

    def query(self,cmd,timeout=5):
        self.history.append(cmd)
        value = self.replies[cmd]
        if isinstance(value, list):
            value=value.pop(0)
        if isinstance(value,Exception):
            self.in_sync=False
            raise value
        return value


class Harness(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)
        self.fake=Fake()
        self.id=nv.probe(self.fake)
        self.scan="scan 1800000 54000000 101 7"

    def take(self,label="A",**kwargs):
        return nv.capture(self.fake,self.id,self.root/label,**kwargs)

    def test_probe(self):
        self.assertEqual(self.fake.history,["version","help"])
        self.assertIn("scan",self.id["commands"])
        with patch.object(nv,"device",side_effect=AssertionError), patch.object(nv.glob,"glob",return_value=[]):
            self.assertEqual(nv.ports(),[])

    def test_pty_fragmented_and_banner(self):
        # Exercise the real termios and select path against a pseudo-terminal.
        master,slave=pty.openpty()
        self.addCleanup(os.close,master)
        self.addCleanup(os.close,slave)
        before=termios.tcgetattr(slave)
        errors=[]
        def responder():
            try:
                while True:
                    ready=select.select([master],[],[],2)[0]
                    if not ready:
                        raise TimeoutError("No next request")
                    line=os.read(master,512)
                    while not line.endswith(b"\r"):
                        line+=os.read(master,512)
                    cmd=line[:-1].decode("ascii")
                    data=self.fake.query(cmd)
                    if cmd=="version":
                        os.write(master,b"\r\nNanoVNA Shell\r\nch> ")
                    msg=line+b"\n"+data.encode("ascii")+b"\r\nch> "
                    for i in range(0,len(msg),13):
                        os.write(master,msg[i:i+13])
                    if self.fake.history.count("s21offset")==2:
                        break
            except Exception as e:
                errors.append(e)
        self.fake.history.clear()
        with nv.device(os.ttyname(slave)) as shell:
            t=threading.Thread(target=responder,daemon=True)
            t.start()
            meta=nv.capture(shell,nv.probe(shell),self.root/"A",count=2,hf=True,resume=True)
            t.join(3)
        self.assertFalse(t.is_alive())
        self.assertEqual(errors,[])
        after=termios.tcgetattr(slave)
        # XNU sets the transient pending-input bit when re-entering canonical mode.
        if sys.platform == "darwin":
            after[3] &= ~termios.PENDIN
            before[3] &= ~termios.PENDIN
        self.assertEqual(after,before)
        self.assertEqual(meta["last_s21_db"],-20)
        self.assertEqual(self.fake.history.count(self.scan),2)
        self.assertEqual(self.fake.history.count("resume"),1)
        self.assertFalse({"reset","save","recall","cal reset"} & set(self.fake.history))

    def test_pty_timeout(self):
        a,b=pty.openpty()
        self.addCleanup(os.close,a)
        self.addCleanup(os.close,b)
        with nv.device(os.ttyname(b)) as shell:
            with self.assertRaises(TimeoutError):
                shell.query("version",.02)
            with self.assertRaises(ValueError):
                shell.query("help")
        self.assertEqual(os.read(a,64),b"version\r")

    def test_import_chain(self):
        paths=[]
        for name,level in (("A",.1),("B",.001),("through",.99)):
            self.fake.replies[self.scan]=sweep(level)
            self.take(name,hf=True,note="fixture")
            paths.append(self.root/name/(name+".s2p"))
        rows=nv_import(*paths)
        self.assertEqual(len(rows),101)
        self.assertAlmostEqual(rows[-1][0],54)
        self.assertAlmostEqual(rows[0][1]-rows[0][2],40)
        self.assertAlmostEqual(rows[0][3],20*math.log10(.99))
        self.assertNotIn("resume",self.fake.history)

    def test_coherent_mean_and_raw(self):
        self.fake.replies[self.scan]=[sweep(.04,.02),sweep(.16,-.02)]
        meta=self.take(count=2, note="manual reference")
        self.assertEqual(meta["repeats"],2)
        self.assertAlmostEqual(meta["last_s21_db"],-20)
        a=self.root/"A"
        self.assertEqual(json.loads((a/"metadata.json").read_text())["note"],"manual reference")
        with (a/"A.csv").open() as stream:
            row=next(csv.DictReader(stream))
        self.assertEqual(float(row["s21_degrees"]),0)
        self.assertAlmostEqual(float(row["s21_max_complex_deviation"]),abs(.06+.02j))
        self.assertIn("S12 and S22 are unmeasured",(a/"A.s2p").read_text())
        self.assertEqual(len(list(a.glob("run-*.txt"))),2)
        self.assertEqual(len(list(a.glob("run-*.s2p"))),2)

    def test_new_grid_requires_readback(self):
        self.fake.replies["sweep 1800000 54000000 101"]=""
        nv.set_grid(self.fake,self.id,nv.HF)
        self.fake.replies["sweep"]="1000000 30000000 101"
        with self.assertRaises(ValueError):
            nv.set_grid(self.fake,self.id,nv.HF)
        with self.assertRaises(ValueError):
            nv.set_grid(self.fake,self.id,(1,1000,102))
        self.assertNotIn(self.scan,self.fake.history)

    def test_explicit_cal_step(self):
        for step in nv.CAL_STEPS:
            self.fake.replies["cal "+nv.CAL_STEPS[step]]=""
            nv.calibrate(self.fake,self.id,step)
        self.assertEqual([c for c in self.fake.history if c.startswith("cal ")],
                         ["cal reset","cal open","cal short","cal load","cal isoln","cal thru","cal done"])
        self.fake.replies["cal"]="load"
        with self.assertRaises(ValueError):
            nv.calibrate(self.fake,self.id,"done")

    def test_plot_and_zero(self):
        self.fake.replies[self.scan]=sweep(0)
        meta=self.take(diagnostic=True)
        self.assertIsNone(meta["last_s21_db"])
        self.assertTrue(meta["has_zero_magnitude"])
        doc=ET.parse(self.root/"A"/"trace.svg")
        self.assertIn("DIAGNOSTIC"," ".join(doc.getroot().itertext()))

    def test_existing_data_untouched(self):
        self.take()
        a=self.root/"A"/"A.s2p"
        prior=a.read_bytes()
        with self.assertRaises(ValueError):
            self.take()
        self.assertEqual(prior,a.read_bytes())
        self.assertEqual(self.fake.history.count(self.scan),1)

    def test_no_scan_on_unknown_console(self):
        with self.assertRaises(ValueError):
            nv.capture(self.fake,{"commands":["scan"]},self.root/"A")
        self.assertNotIn(self.scan,self.fake.history)

    def test_calibration_guard(self):
        self.fake.replies["cal"]="load open"
        with self.assertRaises(ValueError):
            self.take(hf=True)
        self.assertNotIn(self.scan,self.fake.history)
        self.take(hf=True,diagnostic=True)
        self.assertIn("diagnostic only",(self.root/"A"/"A.s2p").read_text())

    def test_misconfigured(self):
        self.fake.replies["s21offset"]="0.8"
        with self.assertRaises(ValueError):
            self.take(hf=True)
        self.fake.replies["sweep"]="1000000 54000000 101"
        with self.assertRaises(ValueError):
            self.take(hf=True)
        self.assertNotIn(self.scan,self.fake.history)

    def test_changed_settings(self):
        self.fake.replies["cal"]=["load cal'ed","load"]
        with self.assertRaises(ValueError):
            self.take()
        self.assertEqual(list(self.root.iterdir()),[])

    def test_drop_mid_repeat(self):
        self.fake.replies[self.scan]=[sweep(.02),TimeoutError()]
        with self.assertRaises(TimeoutError):
            self.take(count=2,resume=True)
        self.assertEqual(list(self.root.iterdir()),[])
        self.assertNotIn("resume",self.fake.history)

    def test_truncated(self):
        self.fake.replies[self.scan]="1800000 0 1 1 0"
        with self.assertRaises(ValueError):
            self.take(resume=True)
        self.assertEqual(self.fake.history[-1],"resume")
        self.assertEqual(list(self.root.iterdir()),[])

    def test_rejected_payloads(self):
        for data in ["",sweep(.1).replace("1800000 ","1800001 ",1),
                     sweep(.1).replace("2322000 ","1800000 ",1),
                     sweep(.1).replace("2322000 ","2322090 ",1),
                     sweep(.1).replace("0.04","1e999"),sweep(.1).replace("0.04","NaN"),
                     sweep(.1)+"\nextra",sweep(.1).replace("0.04","1 2")]:
            with self.assertRaises(ValueError):
                nv.parse(data,nv.HF)
        with self.assertRaises(ValueError):
            nv.average([[(10,.2,.1)],[(11,.2,.1)]])


def nv_import(*paths):
    return vna_import.convert(*paths,error_db=-90)


if __name__=="__main__":
    unittest.main()

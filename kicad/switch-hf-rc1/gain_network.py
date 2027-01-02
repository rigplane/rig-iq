"""ngspice AC comparison. Two independent matched ports, normalized to ideal connections."""
from pathlib import Path
import subprocess
import tempfile
from math import log10


def run(cap, choke, rdc, rseries=.0001, shunt='1a', bleed='1T'):
    # Matched V source and load for each end. VCC is AC ground.
    # Port 2 includes the bias feed at the MMIC side of the output block.
    with tempfile.TemporaryDirectory() as d:
        circuit = Path(d)/'ports.cir'
        circuit.write_text(f"""Matched port loading near ERA-3SM+
Vin src 0 ac 2
Rsrc src i 50
R910 i 0 {bleed}
C902 i ic {cap}
C906 ic 0 {shunt}
R908 ic inp {rseries}
Rin inp 0 50
Vout oref 0 ac 2
Rout oref out 50
R909 out oc {rseries}
C907 oc 0 {shunt}
C903 oc load {cap}
R911 load 0 {bleed}
Rload load 0 50
L902 out mid 100n
L901 mid bias {choke}
Rdc bias before {rdc}
R905 before 0 47
.control
set numdgt=12
ac lin 291 1.8meg 54meg
wrdata ac.txt mag(v(inp)) mag(v(load))
quit
.endc
.end
""")
        subprocess.run(['ngspice','-n','-b',circuit.name], cwd=d, check=True, capture_output=True)
        result = {}
        for line in (Path(d)/'ac.txt').read_text().splitlines():
            f, vin, _, vo = map(float,line.split())
            result[round(f/1e6,3)] = -20*log10(vin*vo)
        return result


if __name__ == '__main__':
    for label,c,l,r in [('Original','1n','1u',.001), ('RC1-B','100n','22u',2.4), ('RC1-C','10n','22u',2.4),
                        ('RC1-D','10n','22u',2.4), ('RC1-D reduced','5n','11u',3.12)]:
        data = run(c,l,r,10,'15p','100k') if label.startswith('RC1-D') else run(c,l,r)
        print(label, 'dB', {f: round(data[f],3) for f in (1.8,3.6,7.2,14.4,28.8,54)})

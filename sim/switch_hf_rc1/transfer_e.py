"""Reference-plane sensitivity. Never use the control as de-embedded windings."""
import csv
from itertools import product
import sys

import coupled


def rows():
    # Sweep a common turns perturbation separately from contact/switch loss.
    # The extra resistances are sensitivities, not measured switch data.
    yield ['pad','common_db','series_ohms','A_min_dB','margin_dB','D_min_dB']
    for label, pad in [('no_pad',(.0005,None,.0005)), ('E',(15,1000,15)), ('alternate',(15,2000,15))]:
        for delta, r in product((0,-.2,-1),(2,4,6)):
            d = coupled.linear(label,pad_ohms=pad,coupling_db=delta,series_ohms=r)
            yield [label,delta,r,d['ANT_J1001_min_dB'],23+d['ANT_J1001_min_dB'],d['directivity_min_dB']]


if __name__=='__main__':
    csv.writer(sys.stdout,lineterminator='\n').writerows(rows())

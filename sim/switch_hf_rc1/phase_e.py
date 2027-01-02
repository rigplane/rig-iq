"""RC1-E weak cold, minus one dB common coupling, SWR 3 phase screen."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import csv
import sys
import coupled


def trial(wd):
    watts,deg = wd
    run = coupled.Run(mhz=54, gamma=.5, deg=deg, watts=watts,
                      coupling_db=-1, case='weak_cold', bat='nom', state='rx')
    r = coupled.simulate(run,pad_ohms=(15,1000,15))
    return [watts,deg,r['trough_mV'],r['crest_mV'],r['trip_mV'],r['J1001_dBm']]


if __name__ == '__main__':
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['watts','degrees','trough_mV','crest_mV','trip_mV','J1001_dBm'])
    with ThreadPoolExecutor(max_workers=5) as pool:
        writer.writerows(pool.map(trial, product((4,.5,6,2,1),range(0,360,15))))

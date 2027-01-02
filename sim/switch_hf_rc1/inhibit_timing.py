"""RC1 event and power budget screen, standard Python only.

See docs/reviews/hf-inhibit.md for data-sheet conditions and assumptions.
Time in microseconds, capacitance in microfarads, resistance in ohms.
No RF, regulator-loop, relay, or metastability model.
"""
from math import log


def inhibit_intervals(pulses, delay=12000, assert_us=0.150, capture_us=0.001):
    """Union of the direct CMP_N intervals and the qualified U710 reset.

    Inputs are sorted non-overlapping low intervals at U710.3. For an already
    asserted timer, a new accepted input resets its release deadline. No
    assumption that every pulse is long enough, or that capture is gapless.
    """
    spans = []
    deadline = -1
    previous = -1
    for start, end in pulses:
        if not 0 <= start < end or start < previous:
            raise ValueError('expected ordered non-overlapping pulses')
        previous = end
        spans.append((start, end))
        if end - start >= capture_us:
            begin = start if start < deadline else start + assert_us
            deadline = end + delay
            if deadline > begin:
                spans.append((begin, deadline))
    merged = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1] = merged[-1][0], max(end, merged[-1][1])
        else:
            merged.append((start, end))
    return merged


def budget_ma(rx, v=3.3 * 1.015):
    """Steady-state examples only. No input-transition current or RF load."""
    # R107, PE42540, U704/U705 quiescent, U710/U106, U105 estimate, other leakage.
    ma = 1000 * v / 2970 + 0.160 + 0.020 + 0.006 + 0.0012 + 0.010 + 0.020
    if rx:
        # Worst DC control loading with both CTL high and U704 driving R729.
        ma += 2 * (1000 * v / 99000 + 0.001) + 1000 * v / 21780
    else:
        # U710 reset asserted, MR and R722 both low.
        ma += 1000 * v / 70000 + 1000 * v / 99000
    return ma


def reserve_us(effective_uf=8, load_ma=1.7, vf=0.4, supply=4.38 * 0.98, fault_ma=0.34):
    """Loss of input after settling. Count C117 and C120 together down to 3.6 V at U105."""
    # Initial voltage under the stated load. Add the R105 sink budget
    # for the full discharge even when reset only asserts partway through.
    current = load_ma * 1e-3
    start = supply - vf - current * (68 * 1.01)
    return max(0, start - 3.6) * effective_uf / (current + fault_ma * 1e-3)


def output_ms(load_ma, cap_uf=80, start=3.3*.985, esr_ohms=.070, floor=3.0):
    """RC1-D C121 only. Constant total discharge current, grade at 25 C.
    No credit for the input rail. Include leakage and backfeed in load_ma.
    This excludes regulator UVLO, active discharge and contact dynamics.
    """
    if load_ma <= 0 or cap_uf <= 0 or esr_ohms < 0 or floor <= 0:
        raise ValueError('expected positive capacitance, current, voltage and non-negative ESR')
    return max(0., start - floor - esr_ohms * load_ma / 1000) * cap_uf / load_ma


def cmp_discharge(cap_pf=50, leak_ua=25):
    """CMP_N once U703 is high impedance and MCU is passive.

    R728 at +1%, minimum U710 pull-up, and estimated combined source leakage.
    Return the asymptote and time from 3.35 V to the 0.8 V screen level.
    """
    r = 1 / (1 / 2222 + 1 / 70000)
    low = r * (3.35 / 70000 + leak_ua * 1e-6)
    elapsed = (r * cap_pf * 1e-6 * log((3.35 - low) / (0.8 - low))
               if low < 0.8 else float('inf'))
    return low, elapsed


def send_levels(leak_ua=25):
    """3.0 V Schmitt check point, 1% resistors, ideal ground closure."""
    gnd = 1 / (1 / 9900 + 1 / 1010)
    closed = gnd * (3 / 9900 + leak_ua * 1e-6)
    opened = 3 - 10100 * leak_ua * 1e-6
    return closed, opened


if __name__ == '__main__':
    print('Steady examples, RX / inhibit (mA)', *(round(budget_ma(s), 3) for s in (True, False)))
    print('Minimum input storage time to 3.6 V for each scenario (us)')
    for uf, ma, vf in ((8, 1.7, 0.40), (8, 2.2, 0.40), (8, 2.2, 0.50),
                       (4, 1.7, 0.50), (4, 2.2, 0.50), (8, 3.0, 0.50)):
        print(f'{uf} uF, {ma:.1f} mA, {vf:.2f} V -> {reserve_us(uf, ma, vf):.2f}')
    print('RC1-D output-only C121 estimate. Do not add to input reserve.')
    for ma in (1.9, 2.54, 4, 6, 15):
        print(f'{ma:.2f} mA -> {output_ms(ma):.3f} ms')
    print('SEND closed / open at 3.0 V (V)', *send_levels())
    print('U703 high-Z, CMP_N asymptote (V) and fall time (us)', *cmp_discharge())
    print('Low intervals at ideal mux, using typical recognition and minimum release (us)')
    for pulses in [[(0, .1)], [(0, 3)], [(0, 3), (11999, 12002)], [(0, 100000)]]:
        print(pulses, '->', inhibit_intervals(pulses))

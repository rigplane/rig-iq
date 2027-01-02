"""K901 sensitivity checks. This is not a measured G6K model.
Run offline using Python, NumPy and ngspice. See mechanical/switch_hf_rc1/RELAY.md.
"""
import numpy as np

from limiter.limiter import spice


def contact_pair(nh):
    """Only two series R-L elements between matched 50 ohm planes."""
    data = spice(["* K901 two poles, illustrative R and L only",
                  "Vs src 0 dc 0 ac 1", "Rs src port 50",
                  "R1 port a 0.1", f"L1 a b {nh}n",
                  "R2 b c 0.1", f"L2 c out {nh}n", "Rload out 0 50"],
                 "ac lin 523 1.8meg 54meg", "v(port) v(out)")
    frequency = data[:, 0]
    np.testing.assert_allclose(frequency, np.linspace(1.8e6, 54e6, 523))
    s11 = 2 * (data[:, 1] + 1j * data[:, 2]) - 1
    s21 = 2 * (data[:, 4] + 1j * data[:, 5])
    z = 2 * (0.1 + 2j * np.pi * frequency * nh * 1e-9)
    np.testing.assert_allclose(s21, 100 / (100 + z), atol=1e-10)
    np.testing.assert_allclose(s11, z / (100 + z), atol=1e-10)
    return -20 * np.log10(abs(s21))


def isolation(freq_mhz, pf):
    """Illustrative series feedthrough across a missing amplifier, matched ports."""
    x = 2j * np.pi * freq_mhz * 1e6 * 100 * pf * 1e-12
    return -20 * np.log10(abs(x / (1 + x)))


if __name__ == '__main__':
    print('Two contacts only [SIM], min/max loss in dB, 1.8 to 54 MHz')
    for nh in (3, 7, 12):
        loss = contact_pair(nh)
        print(f'{nh:2} nH per pole: {loss.min():.4f} to {loss.max():.4f}')
    print('Illustrative coupling [EST], isolation and isolation minus ERA sample gain in dB')
    for mhz, gain in ((50, 22.97), (1000, 21.13)):
        for pf in (.1, .3):
            db = isolation(mhz, pf)
            print(f'{mhz:4} MHz, {pf} pF: {db:.2f}, {db-gain:+.2f}')

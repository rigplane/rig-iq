"""Forward detector and comparator for the HF prototype only."""

SC70 = 'Package_TO_SOT_SMD:SOT-353_SC-70-5'
COMPARATOR = 'https://www.ti.com/lit/ds/symlink/tlv7011.pdf'


def symbols(G):
    """DCK pin order, TI SLVSDM5F section 5."""
    return {'TLV7011': G.symbol(
        'TLV7011', 'U', 'Push-pull comparator, SC70-5', SC70, COMPARATOR,
        [G.rect(-7.62, 7.62, 7.62, -7.62)], [
            G.pin('input', -10.16, 2.54, 0, 'IN+', '3'),
            G.pin('input', -10.16, -2.54, 0, 'IN-', '4'),
            G.pin('output', 10.16, 0, 180, 'OUT', '1'),
            G.pin('power_in', 10.16, 5.08, 180, 'VCC', '5'),
            G.pin('power_in', 10.16, -5.08, 180, 'VEE', '2'),
        ])}


def apply(d):
    parts = d.ALL
    clamp, rectifier, cmp = (parts[ref] for ref in ('D601', 'D602', 'U701'))
    clamp.lib, clamp.value = 'Device:D_Schottky_Dual_Series_AKC', 'BAS70-04'
    clamp.mpn, clamp.lcsc = 'BAS70-04,215', 'C389351'
    clamp.datasheet = 'https://assets.nexperia.com/documents/data-sheet/BAS70-04.pdf'
    clamp.spec, clamp.note = '', 'Antiparallel clamp. Pins 1 and 2 to N_HF, pin 3 to GND.'
    rectifier.value = rectifier.mpn = 'RB751S40T1G'
    rectifier.lcsc = 'C232576'
    rectifier.datasheet = 'https://www.onsemi.com/pdf/datasheet/rb751s40t1-d.pdf'
    rectifier.spec, rectifier.note = '', 'Cathode band to pad 1 OUT_HF. Ignore the Pb-free dot.'
    cmp.lib, cmp.value = 'rc1:TLV7011', 'TLV7011'
    cmp.mpn, cmp.lcsc, cmp.datasheet = 'TLV7011DCKR', 'C193688', COMPARATOR
    cmp.spec, cmp.note = '', 'DCK push-pull. Check inhibit delay at minimum overdrive.'

    series, shunt = parts['R601'], parts['R602']
    series.value, series.mpn, series.lcsc = '820R', 'HQ06W2F8200T5E', 'C2792801'
    series.fp, series.spec = d.donor.FP_R['1206'], '1%, 0.5 W'
    shunt.value, shunt.mpn, shunt.lcsc = '2.2k', '0603WAF2201T5E', 'C4190'
    # The passive detector can still drive OUT_HF with 3V3D at zero.
    # Divide before U601 only, keeping full detector swing at U701.
    parts['R603'].pins['2'] = parts['U601'].pins['3'] = 'DIV_HF'
    parts['U601'].datasheet = 'https://www.ti.com/lit/ds/symlink/tlv9002.pdf'
    fb = parts['R609']
    fb.value, fb.mpn, fb.lcsc = '22k', '0402WGF2202TCE', 'C25768'
    divider = d.R('R612', '18k', 'DIV_HF', 'GND', mpn='0402WGF1802TCE', lcsc='C25762', rf=('HF',))
    group = next(g for _, g in d.hf.groups if parts['R603'] in g)
    group.insert(group.index(parts['R603']) + 1, divider)

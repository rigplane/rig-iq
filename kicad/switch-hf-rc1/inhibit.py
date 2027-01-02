"""HF hardware permission, TX hold and selector ride-through."""

DCT = 'Package_SO:SSOP-8_2.95x2.8mm_P0.65mm'
DBV = 'Package_TO_SOT_SMD:SOT-23-6'
SAFE = '3V3_SAFE'
DIG = '3V3D'

# Physical pin order. The separate pin tests also check these against the
# package diagrams, especially Q vs /Q and the non-sequential buffer channels.
CHIPS = {
    '74LVC3G17DP': ('rc1:SOT505-2', '74LVC3G17DP,125', 'C282359',
                    'https://assets.nexperia.com/documents/data-sheet/74LVC3G17.pdf',
                    'Three non-inverting Schmitt buffers'),
    'SN74LVC1G74': (DCT, 'SN74LVC1G74DCTR', 'C840104', 'https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf',
                    'Rising edge D flip-flop with asynchronous clear and preset'),
    'TPS3808G33': (DBV, 'TPS3808G33DBVR', 'C43698', 'https://www.ti.com/lit/ds/symlink/tps3808.pdf',
                   'Active low open drain reset with manual reset and timed release'),
}


def symbols(G):
    """Local single-unit symbols generated alongside rc1:G6K."""
    def symbol(name, left, right):
        fp, _, _, url, desc = CHIPS[name]
        pins = []
        for x, angle, side in ((-10.16, 0, left), (10.16, 180, right)):
            for y, (number, label, kind) in zip((7.62, 2.54, -2.54, -7.62), side):
                pins.append(G.pin(kind, x, y, angle, label, str(number)))
        return G.symbol(name, 'U', desc, fp, url,
                        [G.rect(-7.62, 10.16, 7.62, -10.16)], pins)

    i, o, p = 'input', 'output', 'power_in'
    return {
        '74LVC3G17DP': symbol('74LVC3G17DP',
            [(1, '1A', i), (3, '2A', i), (6, '3A', i), (4, 'GND', p)],
            [(7, '1Y', o), (5, '2Y', o), (2, '3Y', o), (8, 'VCC', p)]),
        'SN74LVC1G74': symbol('SN74LVC1G74',
            [(2, 'D', i), (1, 'CLK', i), (6, '~{CLR}', i), (7, '~{PRE}', i)],
            [(5, 'Q', o), (3, '~{Q}', o), (4, 'GND', p), (8, 'VCC', p)]),
        'TPS3808G33': symbol('TPS3808G33',
            [(6, 'VDD', p), (5, 'SENSE', i), (3, '~{MR}', i), (2, 'GND', p)],
            [(1, '~{RESET}', 'open_collector'), (4, 'CT', 'passive')]),
    }


def apply(d):
    """Edit the populated sheets before design.py rebuilds its reference index."""
    old = d.ALL

    def chip(ref, name, nets):
        fp, mpn, code, url, _ = CHIPS[name]
        pins = {str(i): net for i, net in enumerate(nets, 1)}
        return d.Part(ref, 'rc1:' + name, name, fp, pins, mpn=mpn, lcsc=code,
                      datasheet=url, rf=('HF',))

    def group(sheet, title, parts):
        for part in parts:
            part.rf = ('HF',)
        sheet.groups.append((title, parts))

    # Charge the reservoir behind a resistor and block discharge into USB or
    # the relays. R107 provides a defined regulator load with the selector idle.
    d.power.flags.append('VIN_SAFE')
    group(d.power, 'Selector reserve supply. Check effective capacitance under bias.', [
        d.R('R106', '68R', '+5V', 'SAFE_CHG', size='0805',
            mpn='CRCW080568R0FKEAHP', lcsc='C1854841', spec='0.5 W pulse-rated',
            datasheet='https://www.vishay.com/docs/20115/crcwhp.pdf'),
        d.edit('D704', ref='D103', pins={'1': 'VIN_SAFE', '2': 'SAFE_CHG'}, spec='', note=''),
        d.Part('C121','Device:C_Polarized','100uF 10V',
               'Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B',{'1':SAFE,'2':'GND'},
               mpn='T520B107M010ATE070',lcsc='C600583',note='Positive stripe to 3V3_SAFE. Measure hold-up.'),
        d.C('C117', '10uF 10V', 'VIN_SAFE', size='0805'),
        d.C('C120', '10uF 10V', 'VIN_SAFE', size='0805'),
        d.edit('U101', ref='U105', pins={'1': 'VIN_SAFE', '3': 'VIN_SAFE', '5': SAFE},
               datasheet='https://www.ti.com/lit/ds/symlink/tps7a20.pdf', spec='', note=''),
        d.C('C118', '2.2uF 10V', SAFE, size='0603'),
        d.R('R107', '3k', SAFE, 'GND', mpn='0402WGF3001TCE', lcsc='C25784'),
        d.supervisor('U106', '30', SAFE),
        d.C('C119', '100nF', SAFE),
    ])
    # With the reserve absent, the digital rail must not pull CLR high.
    old['R105'].pins['1'] = SAFE
    # Keep selector supply and both level-driving gates in the same domain.
    for ref, pin in (('U801', '27'), ('U704', '5'), ('U705', '8'),
                     ('C706', '1'), ('C707', '1'), ('C801', '1'), ('C802', '1')):
        old[ref].pins[pin] = SAFE

    # Route the actual request, never a rails-qualified request, to CLK.
    # Otherwise a rising rail would recreate an arm edge with PA3 stuck high.
    old['U706'].pins.update({'1': 'ARM_CLK', '2': 'ARM_Q'})
    old['U703'].pins['6'] = 'SEND_N'
    old['U704'].pins['3'] = 'HOLD_OK'
    old['TP706'].pins['1'] = old['TP706'].value = 'HOLD_OK'

    # Reuse the existing SEND filter. Give the open contact more margin
    # against clamp, board and buffer leakage without bypassing the Schmitt.
    for _, parts in d.interlock.groups:
        parts[:] = [d.R('R715', '10k', DIG, 'PTT_N', rf=('HF',)) if p.ref == 'R715' else p
                    for p in parts if p.ref not in {'D704', 'C705', 'R721', 'R722'}]

    group(d.interlock, 'Schmitt inputs. Rail failure clears permission until a new ARM edge.', [
        chip('U708', '74LVC3G17DP',
             ['PTT_N', 'ARM_CLK', 'RAILS_OK', 'GND', 'CLR_N', 'ARM_REQ', 'SEND_N', DIG]),
        d.C('C711', '100nF', DIG),
        chip('U709', 'SN74LVC1G74',
             ['ARM_CLK', DIG, None, 'GND', 'ARM_Q', 'CLR_N', DIG, DIG]),
        d.C('C712', '100nF', DIG),
    ])
    # U704 is a mux. When CMP_N is low, its grounded input wins immediately.
    # The other input remains low during the supervisor reset interval.
    group(d.interlock, 'Manual reset on CMP_N. CT open for delayed RX permission.', [
        chip('U710', 'TPS3808G33', ['HOLD_OK', 'GND', 'CMP_N', None, SAFE, SAFE]),
        d.C('C713', '100nF', SAFE),
        d.R('R722', '100k', SAFE, 'HOLD_OK'),
        d.R('R728', '2.2k', 'CMP_N', 'GND'),
        # Keep U707 inhibited if the reserve rail alone is absent.
        d.R('R729', '22k', 'TX_HOLD_N', 'GND', mpn='0402WGF2202TCE', lcsc='C25768'),
    ])

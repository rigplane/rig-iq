"""Standalone HF engineering build. Reuse reviewed donor nets selectively."""
from copy import deepcopy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import rev07_design as donor
from rev07_design import Part, Sheet, R, C, TP

PARTS = {p.ref: p for s in donor.SHEETS for _, group in s.groups for p in group}
VARIANTS = {'HF': ('HF', 'switch', 'Full receive path')}
BASE_VARIANT = 'HF'
ROOT_NOTES = [
    'rig-iq  /  Switch HF RC1-E   •     Engineering prototype     •     Do not fabricate',
    'External SDR only. Both relays and the preamp are fitted. Optional service links use the vacant K901 lands.',
    'Hardware RF and SEND priority. K1001 shunts the internal output node with coil power removed.',
    'Keep SDR disconnected pending transient, RF power, isolation, timing and thermal qualification.',
]


def fitted(part, variant):
    return part.tier != 'never'


def take(names):
    return [deepcopy(PARTS[n]) for n in names.split()]


def edit(name, *, ref=None, pins=None, **kw):
    p = deepcopy(PARTS[name])
    if ref:
        p.ref = ref
    if pins:
        p.pins.update(pins)
    for k, v in kw.items():
        setattr(p, k, v)
    return p


def gate(name, ref, pins):
    return edit(name, ref=ref, pins=pins, spec='', note='')


def driver(ref, gate_net, coil):
    return Part(ref, 'Transistor_FET:AO3400A', 'AO3400A', donor.FP_SOT23,
                {'1': gate_net, '2': 'GND', '3': coil}, mpn='AO3400A', lcsc='C20917')


def relay(ref, coil, contacts):
    return edit('K1001', ref=ref, lib='rc1:G6K', fp='rc1:G6K-2F-Y', spec='',
                pins={'8': coil, **dict(zip('234567', contacts, strict=True))})


def supervisor(ref, code, rail):
    mpn = 'TLV803EA' + code + 'DBZR'
    return Part(ref, 'rc1:TLV803EA', mpn, donor.FP_SOT23,
                {'1': 'GND', '2': 'RAILS_OK', '3': rail}, mpn=mpn, lcsc={'30':'C5218924','43':'C2864501'}[code],
                datasheet='https://www.ti.com/lit/ds/symlink/tlv803e.pdf',
                note='DBZ standard pinout only, active low open drain')


power = Sheet('supply', 'USB-C and monitored supplies', [
    ('USB-C and digital supply', take('J101 R101 R102 F101 D101 FB101 D102 C101 C102 U101 C103 C104')),
    ('Switched RF branch', take('Q101 R103 R104 C113 C114 FB102 C109 C110')),
    ('Open drain supervisors, independent of controller', [
        supervisor('U103', '43', '+5V'), supervisor('U104', '30', '3V3D'),
        R('R105', '10k', '3V3D', 'RAILS_OK'), C('C115', '100nF', '+5V'),
        C('C116', '100nF', '3V3D'), TP('TP107', 'RAILS_OK'),
    ] + take('TP101 TP103 TP104')),
], flags=['+5V', 'GND'])

# Keep the proven compact USB and recovery pin assignments. PA3 is now an active-high arm request.
MCU = ['CLR_FB', 'HOLD_FB', 'RF_FB', None, 'CFG_RX', 'CMP_N_MCU', 'CTL1_MCU', 'CTL2_MCU',
       'ARM_REQ', 'FWD_HF_ADC', 'CFG_CW', 'SEND_FB', 'GAIN_REQ', 'BIAS_REQ', 'GND',
       '3V3D', 'USB_DM', 'USB_DP', 'SWDIO', 'SWCLK']
control = Sheet('control', 'Compact controller and recovery', [
    ('USB FS controller', [
        Part('U201', 'rig-iq:CH32X035F7P6', 'CH32X035F7P6', 'Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm',
             {str(i): v for i, v in enumerate(MCU, 1)}, mpn='CH32X035F7P6', lcsc='C56121189'),
        C('C203', '100nF', '3V3D'),
        edit('J201', fp='Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical', tier='all'),
        R('R202', '1k', '3V3D', 'BOOT'),
        edit('SW201', pins={'1': 'BOOT', '2': 'USB_DP'}, spec='USB ISP strap', note=''),
    ]),
    ('Monitor only. Keep all four MCU inputs floating, with USB PD disabled.', [
        R('R210','1k','CLR_N','CLR_FB'), R('R211','22k','TX_HOLD_N','HOLD_FB',mpn='0402WGF2202TCE',lcsc='C25768'),
        R('R212','1k','CMP_HF_N','RF_FB'), R('R213','1k','SEND_N','SEND_FB'),
    ]),
    ('Configuration and power indicator', take('JP201 JP202 D201') + [R('R209','2.2k','3V3D','LED_ST_A')]),
], notes=['RC1 requires explicit ARM_REQ. Firmware for the original compact board cannot open the shunt.'])

hf = Sheet('coupler', 'Unswitched through line and sample', [
    ('Fixed header assemblies, five leads each', [
        edit('J301', pins={'1': 'ANT_HF'}), edit('J302'),
        *[edit(ref, pins={'4' if ref=='T301' else '1':'TAP_RAW'}, fp=PARTS['T302'].fp, value='FT50-43 x2 1:10', mpn='Custom HF pair A',
               note='Factory assembly. Verify polarity and finished pin gauge.') for ref in ('T301','T302')],
    ]),
    ('Detector-compensated forward load and sample bleed', [
        edit('R301',value='200R 2W',mpn='HP122WF2000T4E',lcsc='C2765767',spec='1%'),
        *[edit(r,value='210R 1W',mpn='25121WF2100T4E',lcsc='C620871',spec='1%')
          for r in ('R302','R303','R304')],
        edit('R305'),
    ]),
    ('Sample pad before the RF3 limiter', [
        R('R806','15R','TAP_RAW','TAP_MID','1206',mpn='CRCW120615R0FKEAHP',lcsc='C2078730',spec='1%, 0.75 W'),
        R('R807','1k','TAP_MID','GND','1206',mpn='1206W4F1001T5E',lcsc='C4410',spec='1%, 0.25 W'),
        R('R808','15R','TAP_MID','TAP_HF','1206',mpn='CRCW120615R0FKEAHP',lcsc='C2078730',spec='1%, 0.75 W'),
    ]),
    ('Forward detection', take('R601 R602 D601 D602 C601 R603 TP601')),
    ('Forward ADC buffer, unused half is a grounded follower', [
        edit('U601', pins={'5':'GND','6':'SPARE_FB','7':'SPARE_FB'}),
    ] + take('C603 R609 R610 R611 C604')),
])

interlock = Sheet('interlock', 'Rail permission and TX priority', [
    ('Three rails and a fresh arm edge required. Gain relay does not follow PTT.', [
        R('R725', '10k', 'ARM_REQ', 'GND'), R('R726', '10k', 'GAIN_REQ', 'GND'),
        R('R727', '10k', 'BIAS_REQ', 'GND'),
        gate('U705','U706', {'1':'ARM_REQ','2':'RAILS_OK','7':'ARMED','5':'ARMED','6':'GAIN_REQ','3':'GAIN_COIL'}),
        C('C709', '100nF', '3V3D'),
        gate('U703','U707', {'1':'BIAS_REQ','3':'GAIN_COIL','6':'TX_HOLD_N','4':'LNA_EN'}),
        C('C710', '100nF', '3V3D'), TP('TP707', 'ARMED'),
    ]),
    ('Forward threshold and independent permission', take('R701 R702 C701 R703 R705 TP701 U701 C702') + [
        edit('U703', pins={'3':'ARMED'}), *take('C704 R707 TP702'),
    ]),
    ('SEND dry contact only. No direct MCU monitor on PTT_N.', take('J701 C708 R716 R715 D703')),
    ('Immediate inhibit and delayed release', take('R721 D704 C705 R722 U704 C706 TP705 TP706')),
    ('Active-low inhibit drives both selector controls to zero', take(
        'R710 R711 R723 R724 U705 C707 R712 R713 TP703 TP704')),
    ('Isolate the long LED lead from the hardware inhibit', [
        R('R730', '10k', 'TX_HOLD_N', 'TX_LED_GATE'),
        edit('Q101', ref='Q701', pins={'1':'TX_LED_GATE','2':'3V3D','3':'TX_LED_DRIVE'}, note='', spec=''),
        edit('R714', pins={'1':'TX_LED_DRIVE'}),
        edit('D702', pins={'1':'GND'}),
    ]),
])

selector = Sheet('selector', 'Receive selector and input clamps', [
    ('RF1 and RF4 terminated, RF2 RX ANT, RF3 tap', [
        edit('U801', fp='rc1:PE42540-HF', pins={'23':'TAP_HF'}), *take('C801 C802 R801 R802')]),
    ('RF3 baseline clamp', [edit(n, pins={k:'TAP_HF' for k,v in PARTS[n].pins.items() if v=='RF3_IN'})
                           for n in ('D801','D803','D804','D805')]),
    ('Additional RF3 clamp pairs. Verify sharing and peak currents.', [
        edit(base,ref='D'+str(i),pins={k:'TAP_HF' for k,v in PARTS[base].pins.items() if v=='RF3_IN'})
        for i in range(809,817) for base in ['D801' if i%2 else 'D803']]),
    ('Receive antenna input only', take('J801 R804 C803 R805 D802 D806 D807 D808')),
])

lna = Sheet('preamp', 'Relay gain selection', [
    ('NC route through K901.7 and K901.2. Both NO contacts face U903.', [
        relay('K901','GAIN_RETURN', ['BYP_LINE','RXOUT','SWB_LNA','SWA_LNA','RXOUT_RAW','BYP_LINE']),
        C('C902','10nF','SWA_LNA','IN_MATCH'), edit('U903'),
        C('C903','10nF','OUT_MATCH','SWB_LNA')]),
    ('Stability trial. Verify gain and feedback beyond the HF range.', [
        R('R908','10R','IN_MATCH','LNA_IN'), R('R909','10R','LNA_OUT','OUT_MATCH'),
        C('C906','15pF','IN_MATCH'),
        C('C907','15pF','OUT_MATCH'),
    ]),
    ('Bleed the DC blocks with K901 open', [
        R('R910','100k','SWA_LNA','GND'), R('R911','100k','SWB_LNA','GND'),
    ]),
    ('Independent coil drive', [
        driver('Q903', 'GAIN_GATE', 'GAIN_RETURN'),
        edit('D1002',ref='D901',pins={'2':'GAIN_RETURN'},spec=''),
        R('R906','1k','GAIN_COIL','GAIN_GATE'), R('R907','100k','GAIN_GATE','GND'),
        C('C901','100nF','+5V')]),
    ('Bias with separate MCU request and hardware RX permission', [
        *take('Q901 R902 Q902 R903 R904'),
        edit('R905',fp=donor.FP_R['1206'],mpn='1206W4F470JT5E',lcsc='C17969'),
        edit('C905'), edit('L901',value='22uH',mpn='MLZ1608M220WT000',lcsc='C383393'),
        edit('L902')]),
], notes=['Bias sequencing requires new firmware. Keep bias off until contacts settle.'])

out = Sheet('output', 'External SDR only', [
    ('Direct receive path and independent NC shunt', [
        R('R1005','100k','RXOUT','GND',size='0603'), R('R1006','0R','RXOUT','FS_NODE'),
        relay('K1001','RLY_COIL',['GND','FS_NODE',None,None,'FS_NODE','GND']),
        *take('D1001 D1003 D1004 D1005 C1003 R1011 J1001')]),
    ('Energize only on hardware permission. No delay capacitor on the gate.', [
        edit('D1002',lib='Device:D_Zener',value='BZT52C15S',pins={'1':'RLY_COIL','2':'GND'},
             mpn='BZT52C15S',lcsc='C173448',note='Cathode to drain, anode to ground. Check pulse energy.'),
        driver('Q1001','RLY_G','RLY_COIL'), R('R1008','1k','ARMED','RLY_G'),
        R('R1009','100k','RLY_G','GND'), C('C1002','100nF','+5V'), TP('TP1002','RLY_G')]),
], notes=['C1003 isolates bias-T DC. Check NC contact continuity on the internal side of C1003.'])

SHEETS = [power, control, hf, interlock, selector, lna, out]
ALL = {p.ref: p for s in SHEETS for _, group in s.groups for p in group}
ALL['J701'].mpn, ALL['J701'].lcsc = '61300211121', 'n/a'
ALL['J101'].fp = 'rc1:Type-C-31-M-12'
for ref in ['R804','R1011']:
    ALL[ref].fp = donor.FP_R['0402']
    ALL[ref].note = 'Static bleed beside the launch'
for p in ALL.values():
    p.tier, p.rf = 'all', ('HF',)

import inhibit
import detector

detector.apply(sys.modules[__name__])
inhibit.apply(sys.modules[__name__])
ALL = {p.ref: p for s in SHEETS for _, group in s.groups for p in group}

#!/usr/bin/env python3
"""Build the Apple Device Tree for billie (OnePlus Nord N10 5G, SM6350).

Usage:  mkadt_billie.py billie/billie.conf OUT.adt [--dump]
Refuses to emit an ADT while any required field is UNKNOWN.
Address source: billie/dumps/* (see billie/dump.sh) + downstream DTS.
NOT for phone images until every value is confirmed on hardware.

Compatibility-alias strategy (OBSERVED from xnu/patches): the existing
sweet kernel looks several nodes up BY NAME — /sweet-ufs (0028),
name=sweet-fbcon (0003), IONameMatch xiaomi,sweet (0016 platform expert),
qcom,kryo470 (0018 SweetCPU), sweet,display (0046 AppleCLCD). The billie
ADT therefore reuses those lookup names with BILLIE register values, so
the first XNU boot needs no kernel changes. The honest follow-up is XNU
patch 0082 (billie match strings); behaviour is driven by reg values,
not by these names.
"""
import hashlib
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tools'))
import adt  # noqa: E402

PANIC_LOG_SIZE = 0x100000
SOC_BASE = 0x01000000
SWEET_ECID = 0x5357454554000001  # synthetic, same scheme as sweet
BOOT_MANIFEST_HASH = hashlib.sha384(b'billie boot manifest').digest()
D22AP_ADT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         '../research/ipsw-x/d22ap.adt')


def parse_conf(path):
    cfg, cpus = {}, []
    with open(path) as f:
        for line in f:
            line = line.split('#', 1)[0].split()
            if not line:
                continue
            k, vals = line[0], line[1:]
            if k == 'CPUS':
                cpus = vals
            else:
                cfg[k] = vals[0] if len(vals) == 1 else vals
    return cfg, cpus


def hx(v):
    if isinstance(v, str) and v.upper().startswith('UNKNOWN'):
        raise SystemExit(f'billie.conf: {v} — fill from dumps before building')
    return int(v, 16) if isinstance(v, str) and v.startswith('0x') else int(v)


def d22ap_product(path=D22AP_ADT):
    if not os.path.exists(path):
        print(f'warning: {path} missing, no /product node', file=sys.stderr)
        return None
    root, _ = adt.parse(open(path, 'rb').read())
    for c in root.children:
        if dict((k, v) for k, f, v in c.props).get('name') == b'product\0':
            return [(k, v) for k, f, v in c.props if not f and k not in ('name', 'AAPL,phandle')]
    raise SystemExit(f'{path}: no /product node')


u32 = lambda *v: struct.pack('<%dI' % len(v), *v)
u64 = lambda *v: struct.pack('<%dQ' % len(v), *v)
cstr = lambda s: s.encode() + b'\0'


def node(name, props=(), children=()):
    n = adt.Node()
    n.props = [('name', 0, cstr(name))] + [(k, 0, v) for k, v in props]
    n.children = list(children)
    return n


def build(cfg, cpus):
    phys_base, mem_size = hx(cfg['PHYS_BASE']), hx(cfg['MEM_SIZE'])
    panic_base = phys_base + mem_size - PANIC_LOG_SIZE
    mem_size -= PANIC_LOG_SIZE
    gicd, gicr = hx(cfg['GICD']), hx(cfg['GICR'])
    timebase, vintid = hx(cfg['TIMEBASE']), hx(cfg['VTIMER_INTID'])
    fb, fb_size = hx(cfg['FB']), hx(cfg['FB_SIZE'])
    fw, fh, fst = int(cfg['FB_W']), int(cfg['FB_H']), hx(cfg['FB_STRIDE'])
    ufs, ufs_size = hx(cfg['UFS']), hx(cfg['UFS_SIZE'])
    model, target = cfg['MODEL'], cfg['TARGET']
    extra = cfg.get('COMPAT_EXTRA', 'oneplus,billie')
    seed = os.urandom(64)
    phandle = iter(range(1, 1000))
    ph = lambda: ('AAPL,phandle', u32(next(phandle)))

    chosen = node('chosen', [
        ph(),
        ('dram-base', u64(phys_base)),
        ('dram-size', u64(mem_size)),
        ('random-seed', seed),
        ('debug-enabled', u32(1)),
        ('embedded-panic-log-size', u32(PANIC_LOG_SIZE)),
        ('firmware-version', cstr('billie-shim')),
        ('system-firmware-version', cstr('billie-shim')),
        ('boot-manifest-hash', BOOT_MANIFEST_HASH),
        ('crypto-hash-method', cstr('sha2-384')),
        ('display-scale', u32(3)),
        ('unique-chip-id', struct.pack('<Q', SWEET_ECID)),
        ('chip-id', u32(0x8015)),
        ('certificate-production-status', u32(0)),
        ('effective-production-status-ap', u32(0)),
        ('certificate-security-mode', u32(1)),
        ('effective-security-mode-sep', u32(1)),
    ], [node('memory-map', [ph()]),
        node('asmb', [ph(), ('lp-sip0', u64(0x6f)), ('lp-sip1', u32(1))])])

    if not cpus or cpus == ['UNKNOWN']:
        raise SystemExit('billie.conf: CPUS — list MPIDR Aff1 values from /cpus reg')
    cpu_nodes = []
    for i, mpidr in enumerate(cpus):
        cpu_nodes.append(node(f'cpu{i}', [
            ph(),
            ('device_type', cstr('cpu')),
            # Alias: existing SweetCPU matches qcom,kryo470 (0018); the
            # driver is driven by reg, clocks here are billie's.
            ('compatible', cstr('qcom,kryo470') + cstr('ARM,v8')),
            ('reg', u32(hx(mpidr))),
            ('cpu-id', u32(i)),
            ('cluster-id', u32(0)),
            ('cluster-type', u32(0)),
            ('die-cluster-id', u32(0)),
            ('cluster-core-id', u32(i)),
            ('l2-cache-id', u32(i)),
            ('l3-cache-id', u32(0)),
            ('state', cstr('running' if i == 0 else 'stopped')),
            ('timebase-frequency', u32(timebase)),
            ('clock-frequency', u32(2000000 if i < 2 else 1700000)),
            ('bus-frequency', u32(100000000)),
            ('memory-frequency', u32(1866000000)),
            ('peripheral-frequency', u32(timebase)),
            ('fixed-frequency', u32(timebase)),
        ]))
    cpus_node = node('cpus', [ph(), ('#address-cells', u32(1)),
                              ('#size-cells', u32(0))], cpu_nodes)

    gic = node('gic', [
        ph(),
        ('compatible', cstr('arm,gic-v3')),
        ('interrupt-controller', b''),
        ('virtual-timer-intid', u32(vintid)),
        ('reg', u64(gicd - SOC_BASE, 0x10000, gicr - SOC_BASE, 0x100000)),
    ])
    arm_io = node('arm-io', [
        ph(),
        ('device_type', cstr('billie-io')),
        ('compatible', cstr('billie-io') + cstr('arm-io')),
        ('#address-cells', u32(2)),
        ('#size-cells', u32(2)),
        ('ranges', u64(0, SOC_BASE, 0x100000000 - SOC_BASE)),
    ], [gic,
        node('wdt', [ph(), ('no-pmu', u32(1))]),
        node('disp0', [
            ph(),
            ('device_type', cstr('display-subsystem')),
            # Alias: AppleCLCD matches sweet,display (0046).
            ('compatible', cstr('sweet,display')),
            ('canvas-width', u32(1125)),
            ('canvas-height', u32(2436)),
        ])])

    # Node NAME must be sweet-fbcon: 0003 looks it up by name (values billie).
    fbcon = node('sweet-fbcon', [
        ph(),
        ('reg', u64(fb, fb_size)),
        ('width', u32(fw)),
        ('height', u32(fh)),
        ('stride', u32(fst)),
    ])
    # Node NAME must be sweet-ufs: 0028 looks up path /sweet-ufs (values billie).
    ufs_node = node('sweet-ufs', [
        ph(),
        ('compatible', cstr('qcom,ufshc')),
        ('reg', u64(ufs, ufs_size)),
    ])
    defaults = node('defaults', [ph(), ('no-effaceable-storage', u32(1))])
    buttons = node('buttons', [
        ph(),
        ('button-names', cstr('volup') + cstr('voldown') + cstr('hold')),
        ('home-button-type', u32(2)),
        ('opposed-power-vol-buttons', u32(1)),
    ])
    product_props = d22ap_product()
    product = [node('product', [ph()] + product_props)] if product_props else []
    pram = node('pram', [ph(), ('reg', u64(panic_base) + u64(PANIC_LOG_SIZE))])

    # xiaomi,sweet alias: SweetPlatformExpert + SweetCPU match it (0016/0018).
    # oneplus,billie + qcom,sm6350 stay for identification; D22AP first for MG.
    return node('device-tree', [
        ph(),
        ('compatible', cstr(target) + cstr(model) + cstr(extra) + cstr('xiaomi,sweet') + cstr('qcom,sm6350') + cstr('AppleARM')),
        ('model', cstr(model)),
        ('target-type', cstr(target[:3] if len(target) >= 3 else target)),
        ('target-sub-type', cstr(target)),
        ('manufacturer', cstr('Apple Inc.')),
        ('#address-cells', u32(2)),
        ('#size-cells', u32(2)),
    ], [chosen, defaults, cpus_node, arm_io, fbcon, buttons, pram] + product + [ufs_node])


def main():
    if len(sys.argv) < 3:
        sys.exit('usage: mkadt_billie.py billie.conf OUT.adt [--dump]')
    cfg, cpus = parse_conf(sys.argv[1])
    root = build(cfg, cpus)
    blob = adt.serialize(root)
    open(sys.argv[2], 'wb').write(blob)
    if '--dump' in sys.argv:
        adt.dump(adt.parse(blob)[0])
    print(f'{sys.argv[2]}: {len(blob)} bytes', file=sys.stderr)


if __name__ == '__main__':
    main()

# -*- coding: utf-8 -*-
"""Static integrity checks for a generated Scratch 3 .sb3 project.

Usage: python validate.py <project.sb3> [reference.sb3]
"""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

errors = []
warns = []


def err(msg):
    errors.append(msg)


def walk_inputs(inp, owner, target, path):
    """Return referenced block ids / variable ids found in one input array."""
    if not isinstance(inp, list) or not inp:
        err('%s: malformed input %r' % (path, inp))
        return
    kind = inp[0]
    if kind in (1, 2):
        if len(inp) < 2:
            err('%s: short input %r' % (path, inp))
            return
        item = inp[1]
        if isinstance(item, str):
            if item not in target['blocks']:
                err('%s: dangling block id %s' % (path, item))
        elif isinstance(item, list):
            check_primitive(item, owner, path)
        else:
            err('%s: bad input payload %r' % (path, item))
    elif kind == 3:
        if len(inp) < 3:
            err('%s: short input %r' % (path, inp))
            return
        for idx in (1, 2):
            item = inp[idx]
            if isinstance(item, str):
                if item not in target['blocks']:
                    err('%s: dangling block id %s' % (path, item))
            elif isinstance(item, list):
                check_primitive(item, owner, path)
            else:
                err('%s: bad input payload %r' % (path, item))
    else:
        err('%s: unknown input kind %r' % (path, kind))


def check_primitive(item, owner, path):
    if not isinstance(item, list) or not item:
        err('%s: bad primitive %r' % (path, item))
        return
    if item[0] in (11, 12, 13):
        if len(item) < 3:
            err('%s: short primitive %r' % (path, item))
        # broadcast / variable / list ids are checked globally later
    elif item[0] in (4, 5, 6, 7, 8, 9, 10):
        pass
    else:
        err('%s: unknown primitive %r' % (path, item))


def check_target(t, project):
    name = t['name']
    blocks = t['blocks']
    for bid, b in blocks.items():
        p = '%s/%s(%s)' % (name, bid, b.get('opcode'))
        if b.get('parent') == 'PENDING':
            err('%s: unresolved PENDING parent' % p)
        for ref in (b.get('parent'), b.get('next')):
            if ref is not None and ref not in blocks:
                err('%s: dangling next/parent %r' % (p, ref))
        if b.get('next') is not None and blocks[b['next']].get('parent') != bid:
            err('%s: next block %s has wrong parent %r' %
                (p, b['next'], blocks[b['next']].get('parent')))
        for iname, inp in (b.get('inputs') or {}).items():
            walk_inputs(inp, bid, t, p + '.' + iname)
            if isinstance(inp, list) and len(inp) > 1 and isinstance(inp[1], str):
                child = blocks.get(inp[1])
                if child and child.get('parent') != bid:
                    err('%s.%s: input block %s has parent %r (expected %s)' %
                        (p, iname, inp[1], child.get('parent'), bid))
        if b.get('shadow') and b.get('topLevel'):
            err('%s: shadow marked topLevel' % p)
        if b.get('topLevel'):
            if 'x' not in b or 'y' not in b:
                err('%s: top-level block without coordinates' % p)
            if b.get('parent') is not None:
                err('%s: top-level block has a parent' % p)
        if b.get('opcode') == 'control_if_else':
            if 'SUBSTACK' not in b['inputs']:
                warns.append('%s: if/else has no THEN branch' % p)
            if 'SUBSTACK2' not in b['inputs']:
                warns.append('%s: if/else has no ELSE branch' % p)
        if b.get('opcode') == 'control_forever' and 'SUBSTACK' not in b['inputs']:
            err('%s: forever has empty SUBSTACK' % p)

    # reference ids used by fields / primitives
    var_ids = set(t['variables']) | set(project['_global_vars'])
    list_ids = set(t['lists']) | set(project['_global_lists'])
    bc_ids = set(project['_global_broadcasts'])
    for bid, b in blocks.items():
        for fname, f in (b.get('fields') or {}).items():
            if not isinstance(f, list) or len(f) < 2:
                continue
            if fname in ('VARIABLE',) and f[1] not in var_ids:
                err('%s/%s: unknown variable id %r' % (name, bid, f[1]))
            if fname in ('LIST',) and f[1] not in list_ids:
                err('%s/%s: unknown list id %r' % (name, bid, f[1]))
            if fname in ('BROADCAST_OPTION',) and f[1] not in bc_ids:
                err('%s/%s: unknown broadcast id %r' % (name, bid, f[1]))
    return len(blocks)


def main():
    sb3 = Path(sys.argv[1])
    with zipfile.ZipFile(sb3) as z:
        names = set(z.namelist())
        project = json.loads(z.read('project.json'))
        files = {n: z.read(n) for n in names if n != 'project.json'}

    stage = next(t for t in project['targets'] if t['isStage'])
    project['_global_vars'] = {k: v for k, v in stage['variables'].items()}
    project['_global_lists'] = {k: v for k, v in stage['lists'].items()}
    project['_global_broadcasts'] = dict(stage.get('broadcasts', {}))

    total = 0
    for t in project['targets']:
        total += check_target(t, project)

    # asset integrity
    assets = 0
    for t in project['targets']:
        for kind in ('costumes', 'sounds'):
            for c in t.get(kind, []):
                fn = c['md5ext']
                if fn not in files:
                    err('missing asset %s (%s/%s)' % (fn, t['name'], c['name']))
                    continue
                md5 = hashlib.md5(files[fn]).hexdigest()
                if md5 != c['assetId']:
                    err('md5 mismatch for %s: %s != %s' % (fn, md5, c['assetId']))
                assets += 1
                if kind == 'costumes' and c.get('bitmapResolution') not in (1, 2):
                    err('%s: odd bitmapResolution %r' % (fn, c.get('bitmapResolution')))
    for fn in files:
        if not any(fn == c['md5ext'] for t in project['targets']
                   for c in t.get('costumes', []) + t.get('sounds', [])):
            warns.append('orphan asset %s' % fn)

    # named references: find the menu/shadow block inside each input array
    def shadow_field(blocks, inp, opcode, field):
        for el in inp[1:]:
            if isinstance(el, str):
                sb = blocks.get(el)
                if sb and sb['opcode'] == opcode:
                    return sb['fields'][field][0]
        return None

    for t in project['targets']:
        costume_names = {c['name'] for c in t.get('costumes', [])}
        sound_names = {s['name'] for s in t.get('sounds', [])}
        for bid, b in t['blocks'].items():
            if b['opcode'] == 'looks_switchcostumeto':
                nm = shadow_field(t['blocks'], b['inputs'].get('COSTUME', []),
                                  'looks_costume', 'COSTUME')
                if nm is not None and nm not in costume_names:
                    err('%s/%s: unknown costume %r' % (t['name'], bid, nm))
            if b['opcode'] == 'sound_play':
                nm = shadow_field(t['blocks'], b['inputs'].get('SOUND_MENU', []),
                                  'sound_sounds_menu', 'SOUND_MENU')
                if nm is not None and nm not in sound_names:
                    err('%s/%s: unknown sound %r' % (t['name'], bid, nm))

    backdrop_names = {c['name'] for c in stage['costumes']}
    for bid, b in stage['blocks'].items():
        if b['opcode'] == 'looks_switchbackdropto':
            nm = shadow_field(stage['blocks'], b['inputs'].get('BACKDROP', []),
                              'looks_backdrops', 'BACKDROP')
            if nm is not None and nm not in backdrop_names:
                err('Stage/%s: unknown backdrop %r' % (bid, nm))

    # optional reference comparison
    chart_report = ''
    if len(sys.argv) > 2:
        with zipfile.ZipFile(sys.argv[2]) as z:
            ref = json.loads(z.read('project.json'))
        rs = next(t for t in ref['targets'] if t['isStage'])
        rv = {v[0]: v[1] for v in rs['variables'].values()}
        rl = {v[0]: v[1] for v in rs['lists'].values()}
        sv = {v[0]: v[1] for v in stage['variables'].values()}
        sl = {v[0]: v[1] for v in stage['lists'].values()}
        if sl.get('chart.cells') != rl.get('cf-note_data'):
            err('chart.cells differs from the source cf-note_data')
        if sv.get('chart.source') != rv.get('cf_chart-text'):
            err('chart.source differs from the source cf_chart-text')
        if str(sv.get('cfg.bpm')) != str(rv.get('cf_bpm')):
            err('cfg.bpm differs from cf_bpm')
        ra = next(t for t in ref['targets'] if t['name'] == 'cf')['sounds'][0]
        sa = next(t for t in project['targets'] if t['name'] == 'Note')['sounds'][0]
        if ra['assetId'] != sa['assetId']:
            err('audio asset id differs from source')
        chart_report = ('chart cells=%d, chart chars=%d, bpm=%s, audio md5=%s' %
                        (len(sl.get('chart.cells', [])), len(sv.get('chart.source', '')),
                         sv.get('cfg.bpm'), sa['assetId']))

    print(json.dumps({
        'file': str(sb3), 'targets': [t['name'] for t in project['targets']],
        'blocks': total, 'assets': assets, 'backdrops': sorted(backdrop_names),
        'reference': chart_report or None,
        'errors': errors, 'warnings': warns[:30]
    }, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())

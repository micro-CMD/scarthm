# -*- coding: utf-8 -*-
"""
build_v2.py - rebuild the scarthm rhythm game as a clean, modular Scratch 3 project.

Design goals
------------
* Gameplay, chart and music are bit-for-bit equivalent to the source project.
* One single game loop (Stage) instead of three competing forever-loops.
* Explicit state machine (title / select / play / result) + broadcast routing.
* All UI is data (backdrops + glyph costumes); all logic lives in hidden sprites.
* Chart notes are passed to clones through sprite-local variables instead of a
  racy global queue.
* No dead variables (bad / bad_window), no duplicate hat scripts, no GBK-mangled
  identifiers, no 4 MB embedded-bitmap SVGs.

Usage:  python build_v2.py [source.sb3] [output.sb3]
"""
import hashlib
import json
import os
import sys
import zipfile
from contextlib import ExitStack
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from sb3kit import (Registry, Blocks, Script, bind_registry,
                    num, text, var, item, listlen, add, sub, mul, div, mod,
                    gt, lt, eq, and_, or_, not_, join, letter, strlen,
                    round_, abs_, floor_, ln_, pow10,
                    timer, mouse_x, mouse_y, mouse_down, key_pressed)

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / 'scarthm.sb3'
DST = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'scarthm_v2.sb3'
ASSETS = ROOT / 'assets'

# --------------------------------------------------------------------------
# 1. Read the source project (chart / config / audio are carried over verbatim)
# --------------------------------------------------------------------------
with zipfile.ZipFile(SRC) as z:
    orig = json.loads(z.read('project.json'))
    orig_files = {n: z.read(n) for n in z.namelist()}

stage0 = next(t for t in orig['targets'] if t['isStage'])
ov = {v[0]: v[1] for v in stage0['variables'].values()}
ol = {v[0]: v[1] for v in stage0['lists'].values()}
chart_source = ov['cf_chart-text']          # the full chart, unchanged
chart_cells = list(ol['cf-note_data'])      # pre-parsed beat cells
assert len(chart_cells) == 674, len(chart_cells)
sound0 = next(t for t in orig['targets'] if t['name'] == 'cf')['sounds'][0]
sound_name = sound0['name']
sound_data = orig_files[sound0['md5ext']]
assert hashlib.md5(sound_data).hexdigest() == sound0['assetId'], 'audio asset mismatch'

# --------------------------------------------------------------------------
# 2. Registry: every variable / list / broadcast in the new project
# --------------------------------------------------------------------------
R = Registry('v2')

# --- stage: game state ----------------------------------------------------
for n, v in [('state.phase', 0), ('state.resultReadyAt', 0), ('input.mousePrev', 0)]:
    R.var(n, v)
# --- stage: statistics (names kept public for readability / tooling) ------
for n in ('score', 'combo', 'max_combo', 'perfect', 'good', 'miss'):
    R.var(n, 0)
R.var('acc', 100)
R.var('judge_text', '')
R.var('hud_on', 0)
# --- stage: immutable configuration --------------------------------------
R.var('cfg.bpm', ov['cf_bpm'])
R.var('cfg.beat', ov['cf_click_second'])
R.var('chart.source', chart_source)
R.var('chart.expectedCells', len(chart_cells))
R.var('chart.fallTime', ov['fall_time'])
R.var('chart.musicCell', ov['music_cell'])
R.var('chart.startAt', 0)
R.var('chart.index', 1)
R.var('chart.leadIn', 1)
R.var('music.started', 0)
R.var('judge.line', ov['judge_line'])
R.var('judge.fallSpeed', ov['fall_speed'])
R.var('judge.perfectWindow', ov['perfect_window'])
R.var('judge.goodWindow', ov['good_window'])
R.var('judge.pressExpire', ov['press_expire'])
R.var('view.spawnY', ov['spawn_y'])
R.var('view.topY', ov['track_top_y'])
R.var('view.farScale', ov['track_far_scale'])
R.var('view.perspK', ov['persp_k'])
R.var('view.noteFarScale', ov['note_far_scale'])
R.var('view.noteNearScale', ov['note_near_scale'])
# --- stage: touch input ---------------------------------------------------
for n in ('input.touchLane', 'input.touchF', 'input.touchRatio', 'input.touchX'):
    R.var(n, 0)
# --- stage: parser scratch ------------------------------------------------
for n, v in [('parse.cursor', 1), ('parse.cellBuf', ''), ('parse.cell', ''),
             ('parse.laneBuf', ''), ('parse.k', 1)]:
    R.var(n, v)

# --- sprite-local variables ----------------------------------------------
for n, v in [('note.lane', ''), ('note.judged', 0), ('note.lastTime', 0),
             ('note.dt', 0), ('note.dist', 0), ('note.y', 999),
             ('note.nearX', 0), ('note.p', 0), ('note.f', 0),
             ('note.ratio', 0), ('note.visX', 0), ('note.visY', 0),
             ('note.visSize', 0), ('note.grade', 0), ('note.scoreAdd', 0),
             ('note.judgeWord', '')]:
    R.var(n, v)
for n, v in [('slot.index', 0), ('slot.field', 0), ('slot.pos', 0),
             ('slot.x', 0), ('slot.y', 0), ('slot.size', 0),
             ('slot.place', 0), ('slot.kind', 0), ('slot.value', 0),
             ('slot.hidden', 0), ('slot.len', 0), ('slot.char', ''),
             ('slot.last', '')]:
    R.var(n, v)
for n, v in [('digit.index', 0), ('digit.ch', ''), ('digit.fi', 0),
             ('digit.ss', ''), ('digit.ww', 0), ('digit.ii', 0)]:
    R.var(n, v)

# --- stage lists ----------------------------------------------------------
R.lst('chart.cells', chart_cells)
R.lst('chart.lanes', [])
R.lst('input.held', [0, 0, 0, 0])
R.lst('input.seq', [0, 0, 0, 0])
R.lst('input.time', [0, 0, 0, 0])
R.lst('input.used', [0, 0, 0, 0])
R.lst('hud.vals', [0, 0, 10000])
for new, old in [('hud.field', 'hud_fld'), ('hud.pos', 'hud_pos'),
                 ('hud.x', 'hud_x'), ('hud.y', 'hud_y'),
                 ('hud.size', 'hud_size'), ('hud.place', 'hud_place'),
                 ('hud.kind', 'hud_kind')]:
    R.lst(new, list(ol[old]))
R.lst('result.chars', [])
R.lst('result.values', ['', '', '', '', ''])
R.lst('result.widths', list(ol['res_widths']))
R.lst('result.x', list(ol['res_x']))
R.lst('result.y', list(ol['res_y']))
R.lst('result.size', list(ol['res_size']))

for n in ('go_title', 'go_select', 'go_play', 'go_result', 'chart.reparse'):
    R.bc(n)

bind_registry(R)

# --------------------------------------------------------------------------
# 3. Assets
# --------------------------------------------------------------------------
def asset(name, display_name=None, resolution=2, cx=None, cy=None):
    """Load a generated PNG and describe it as a Scratch costume."""
    data = (ASSETS / name).read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    ext = Path(name).suffix
    fname = md5 + ext
    ASSET_BYTES[fname] = data
    from PIL import Image
    import io
    im = Image.open(io.BytesIO(data))
    w, h = im.size
    return {
        'name': display_name or Path(name).stem,
        'bitmapResolution': resolution,
        'dataFormat': ext.lstrip('.').lower(),
        'assetId': md5,
        'md5ext': fname,
        'rotationCenterX': w / 2 if cx is None else cx,
        'rotationCenterY': h / 2 if cy is None else cy
    }


ASSET_BYTES = {}


def glyph_costumes(letters=False):
    out = []
    for ch in '0123456789':
        out.append(asset('glyph_%s.png' % ('d' + ch), 'd' + ch))
    out.append(asset('glyph_dot.png', 'd.'))
    out.append(asset('glyph_pct.png', 'd%'))
    if letters:
        for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
            out.append(asset('glyph_%s.png' % ('e' + c), 'e' + c))
    return out


backdrops = [
    asset('bg_title.png', 'title'),
    asset('bg_select.png', 'select'),
    asset('bg_play.png', 'play'),
    asset('bg_result.png', 'result'),
]
# One note costume and one burst per lane, so the four tracks keep their own
# accent colour all the way down the playfield.
note_costumes = ([asset('note%d.png' % i, 'NOTE%d' % i) for i in range(1, 5)] +
                 [asset('hit%d.png' % i, 'HIT%d' % i) for i in range(1, 5)])
hud_costumes = glyph_costumes(True)
result_costumes = glyph_costumes(False)

# --------------------------------------------------------------------------
# 4. Targets
# --------------------------------------------------------------------------
def target(name, B, costumes, layer, x=0, y=0, size=100, visible=False,
           sounds=None, stage=False):
    return {
        'isStage': stage, 'name': name,
        'variables': {}, 'lists': {}, 'broadcasts': {},
        'blocks': B.d, 'comments': B.comments,
        'currentCostume': 0, 'costumes': costumes, 'sounds': sounds or [],
        'volume': 100, 'layerOrder': layer,
        'visible': True if stage else visible,
        'x': x, 'y': y, 'size': size, 'direction': 90,
        'draggable': False, 'rotationStyle': 'all around'
    }


# The static playfield (game_bg + track + HUD frame) is flattened into the
# "play" backdrop, so there is no separate Track sprite to keep in sync.
BS, BN, BR, BH = Blocks('S'), Blocks('N'), Blocks('R'), Blocks('H')
targets = []
t_stage = target('Stage', BS, backdrops, 0, stage=True)
targets.append(t_stage)
t_note = target('Note', BN, note_costumes, 1, x=0, y=-97, visible=False)
targets.append(t_note)
t_result = target('Result', BR, result_costumes, 2, visible=False)
targets.append(t_result)
t_hud = target('HUD', BH, hud_costumes, 3, visible=False)
targets.append(t_hud)


def attach_vars(t, names):
    for n in names:
        vid = R.vars[n]
        t['variables'][vid] = [n, R.values[n]]


attach_vars(t_stage, [n for n in R.vars if not n.startswith(('note.', 'slot.', 'digit.'))])
attach_vars(t_note, [n for n in R.vars if n.startswith('note.')])
attach_vars(t_hud, [n for n in R.vars if n.startswith('slot.')])
attach_vars(t_result, [n for n in R.vars if n.startswith('digit.')])
for n, lid in R.lists.items():
    t_stage['lists'][lid] = [n, R.list_values[n]]
t_stage['broadcasts'] = {bid: n for n, bid in R.broadcasts.items()}
t_note['sounds'] = [dict(sound0)]

# ==========================================================================
# 5. Stage scripts
# ==========================================================================
S = Script(BS, 'event_whenflagclicked', x=-820, y=-460,
           comment='BOOT / 全局配置。所有常量、谱面文本与预解析数据只在这里定义一次。')

# --- immutable config -----------------------------------------------------
# Values are read from the source project rather than retyped, so the chart,
# BPM, judge windows and perspective maths cannot drift from the original.
S.setvar('cfg.bpm', num(ov['cf_bpm']))
S.setvar('cfg.beat', div(div(num(60), var('cfg.bpm')), num(3)))
S.setvar('chart.source', text(chart_source))
S.setvar('chart.expectedCells', num(len(chart_cells)))
for new, old in [('judge.line', 'judge_line'), ('judge.fallSpeed', 'fall_speed'),
                 ('judge.perfectWindow', 'perfect_window'),
                 ('judge.goodWindow', 'good_window'),
                 ('judge.pressExpire', 'press_expire'),
                 ('view.spawnY', 'spawn_y'), ('view.topY', 'track_top_y'),
                 ('view.farScale', 'track_far_scale'), ('view.perspK', 'persp_k'),
                 ('view.noteFarScale', 'note_far_scale'),
                 ('view.noteNearScale', 'note_near_scale')]:
    S.setvar(new, num(ov[old]))
S.setvar('chart.fallTime', div(sub(var('view.spawnY'), var('judge.line')),
                               var('judge.fallSpeed')))
S.setvar('chart.musicCell', add(floor_(div(var('chart.fallTime'), var('cfg.beat'))), num(1)))

# --- reset session state --------------------------------------------------
for n in ('score', 'combo', 'max_combo', 'perfect', 'good', 'miss'):
    S.setvar(n, num(0))
S.setvar('acc', num(100))
S.setvar('judge_text', text(''))
S.setvar('hud_on', num(0))
S.setvar('state.phase', num(0))
S.setvar('state.resultReadyAt', num(0))
S.setvar('input.mousePrev', num(0))
S.clear_list('result.chars')
for lst in ('input.held', 'input.seq', 'input.time', 'input.used'):
    S.clear_list(lst)
    for _ in range(4):
        S.add_to_list(lst, num(0))
S.replace_list('hud.vals', num(1), num(0))
S.replace_list('hud.vals', num(2), num(0))
S.replace_list('hud.vals', num(3), num(10000))
S.broadcast('go_title')

# --- state machine: one script per screen --------------------------------
C = Blocks('SS')
s = Script(C, 'event_whenbroadcastreceived',
           {'BROADCAST_OPTION': ['go_title', R.broadcasts['go_title']]},
           x=-820, y=-160, comment='SCREEN / 标题页：切换背景并登记状态。')
s.switch_backdrop('title')
s.setvar('state.phase', num(0))
s.setvar('hud_on', num(0))

s = Script(C, 'event_whenbroadcastreceived',
           {'BROADCAST_OPTION': ['go_select', R.broadcasts['go_select']]},
           x=-820, y=60, comment='SCREEN / 选曲页：切换背景；Result 数字克隆会自行销毁。')
s.switch_backdrop('select')
s.setvar('state.phase', num(1))
s.setvar('hud_on', num(0))

s = Script(C, 'event_whenbroadcastreceived',
           {'BROADCAST_OPTION': ['go_play', R.broadcasts['go_play']]},
           x=-820, y=280, comment='SCREEN / 游戏页：切换背景并打开 HUD。谱面引擎在 Note 角色中同时启动。')
s.switch_backdrop('play')
s.setvar('state.phase', num(2))
s.setvar('hud_on', num(1))

s = Script(C, 'event_whenbroadcastreceived',
           {'BROADCAST_OPTION': ['go_result', R.broadcasts['go_result']]},
           x=-820, y=500, comment='SCREEN / 结算页：关闭 HUD，设置 1.5 秒防误触冷却，Result 角色生成数字。')
s.switch_backdrop('result')
s.setvar('state.phase', num(3))
s.setvar('hud_on', num(0))
s.setvar('state.resultReadyAt', add(timer(), num(1.5)))
t_stage['blocks'].update(C.d)
t_stage['comments'].update(C.comments)

# --- the single game loop -------------------------------------------------
G = Blocks('SG')
s = Script(G, 'event_whenflagclicked', x=-460, y=-460,
           comment='GAME LOOP / 唯一的 forever：触摸+键盘输入 → 点击路由 → 准度 → HUD 数据。\n各段顺序与重构前三个独立循环保持一致。')
# The original had three separate forever scripts; they are now one loop.
# ExitStack keeps the whole section flat and readable while still emitting a
# proper control_forever SUBSTACK.
_loop = ExitStack()
_loop.enter_context(s.body(s.stmt('control_forever'), 'SUBSTACK'))

# touch lane mapping (mathematics identical to the original)
with s.if_else(mouse_down()) as br:
    with br.then():
        s.setvar('input.touchF', div(sub(var('view.topY'), mouse_y()),
                                     sub(var('view.topY'), var('judge.line'))))
        with s.if_(lt(var('input.touchF'), num(0))):
            s.setvar('input.touchF', num(0))
        with s.if_(gt(var('input.touchF'), num(1.5))):
            s.setvar('input.touchF', num(1.5))
        s.setvar('input.touchRatio',
                 add(var('view.farScale'),
                     mul(sub(num(1), var('view.farScale')), var('input.touchF'))))
        s.setvar('input.touchX', div(mouse_x(), var('input.touchRatio')))
        with s.if_else(gt(mouse_y(), var('view.topY'))) as b2:
            with b2.then():
                s.setvar('input.touchLane', num(0))
            with b2.else_():
                with s.if_else(lt(var('input.touchX'), num(-126.5))) as b3:
                    with b3.then():
                        s.setvar('input.touchLane', num(1))
                    with b3.else_():
                        with s.if_else(lt(var('input.touchX'), num(0))) as b4:
                            with b4.then():
                                s.setvar('input.touchLane', num(2))
                            with b4.else_():
                                with s.if_else(lt(var('input.touchX'), num(126.5))) as b5:
                                    with b5.then():
                                        s.setvar('input.touchLane', num(3))
                                    with b5.else_():
                                        s.setvar('input.touchLane', num(4))
    with br.else_():
        s.setvar('input.touchLane', num(0))

# four lane edge detectors
for i, key in zip(range(1, 5), ('d', 'f', 'j', 'k')):
    with s.if_else(or_(key_pressed(key), eq(var('input.touchLane'), num(i)))) as br:
        with br.then():
            with s.if_(eq(item('input.held', num(i)), num(0))):
                s.replace_list('input.held', num(i), num(1))
                s.replace_list('input.seq', num(i), add(item('input.seq', num(i)), num(1)))
                s.replace_list('input.time', num(i), timer())
        with br.else_():
            s.replace_list('input.held', num(i), num(0))

# click routing: a single edge-triggered dispatcher replaces three different
# click mechanisms (sprite-click / touching-mouse / wait-until).
with s.if_(and_(mouse_down(), eq(var('input.mousePrev'), num(0)))):
    e = s.if_else(eq(var('state.phase'), num(0)))
    with e.then():
        s.setvar('state.phase', num(1))
        s.broadcast('go_select')
    with e.else_():
        e2 = s.if_else(eq(var('state.phase'), num(1)))
        with e2.then():
            # The select backdrop draws a BACK pill at stage x -216..-144,
            # y -152..-124.  Everything else (including the PLAY pill at
            # x -64..120, y -150..-112) starts the chart, matching the
            # original full-screen "when sprite clicked" hat.
            back = and_(and_(gt(mouse_x(), num(-216)), lt(mouse_x(), num(-144))),
                        and_(gt(mouse_y(), num(-152)), lt(mouse_y(), num(-124))))
            with s.if_else(back) as bb:
                with bb.then():
                    s.setvar('state.phase', num(0))
                    s.broadcast('go_title')
                with bb.else_():
                    s.setvar('state.phase', num(2))
                    s.broadcast('go_play')
        with e2.else_():
            with s.if_(eq(var('state.phase'), num(3))):
                with s.if_(gt(timer(), var('state.resultReadyAt'))):
                    s.setvar('state.phase', num(1))
                    s.broadcast('go_select')
with s.if_else(mouse_down()) as br:
    with br.then():
        s.setvar('input.mousePrev', num(1))
    with br.else_():
        s.setvar('input.mousePrev', num(0))

# accuracy (bad was always zero in the original; the dead term is removed)
total = add(add(var('perfect'), var('good')), var('miss'))
with s.if_else(gt(total, num(0))) as br:
    with br.then():
        weighted = add(var('perfect'), mul(var('good'), num(0.65)))
        s.setvar('acc', div(round_(mul(div(weighted, total), num(10000))), num(100)))
    with br.else_():
        s.setvar('acc', num(100))

# HUD data
s.replace_list('hud.vals', num(1), var('score'))
s.replace_list('hud.vals', num(2), var('combo'))
s.replace_list('hud.vals', num(3), round_(mul(var('acc'), num(100))))
_loop.close()
t_stage['blocks'].update(G.d)
t_stage['comments'].update(G.comments)

# ==========================================================================
# 6. Note sprite: chart scheduler (original) + note clones
# ==========================================================================
N = BN

s = Script(N, 'event_whenflagclicked', x=-900, y=-700,
           comment='NOTE / 母体只负责隐藏自身；谱面调度在 go_play，音符实体在克隆脚本。')
s.hide()

s = Script(N, 'event_whenbroadcastreceived',
           {'BROADCAST_OPTION': ['go_play', R.broadcasts['go_play']]},
           x=-900, y=-480,
           comment='CHART ENGINE / 会话初始化 + 时间轴 + 音符生成 + 音乐同步 + 结束广播。\n谱面、BPM、判定窗口、起始偏移与音乐触发格均与原版完全一致。')
s.hide()
s.stop_all_sounds()
# O(1) integrity guard; the expensive text parse only runs if data is broken.
with s.if_(not_(eq(listlen('chart.cells'), var('chart.expectedCells')))):
    s.broadcast_wait('chart.reparse')
for n in ('score', 'combo', 'max_combo', 'perfect', 'good', 'miss'):
    s.setvar(n, num(0))
s.setvar('acc', num(100))
s.setvar('judge_text', text(''))
s.setvar('hud_on', num(1))
s.setvar('music.started', num(0))
for lst in ('input.seq', 'input.time', 'input.used'):
    s.clear_list(lst)
    for _ in range(4):
        s.add_to_list(lst, num(0))
s.clear_list('chart.lanes')
# skip leading empty beats
s.setvar('chart.leadIn', num(1))
lead_done = or_(gt(var('chart.leadIn'), listlen('chart.cells')),
                not_(eq(item('chart.cells', var('chart.leadIn')), text('0'))))
with s.repeat_until(lead_done):
    s.changevar('chart.leadIn', num(1))
s.setvar('chart.startAt',
         sub(timer(), mul(sub(var('chart.leadIn'), num(1)), var('cfg.beat'))))
s.setvar('chart.index', num(1))
with s.repeat_until(gt(var('chart.index'), listlen('chart.cells'))):
    s.wait_until(not_(lt(sub(timer(), var('chart.startAt')),
                         mul(sub(var('chart.index'), num(1)), var('cfg.beat')))))
    s.setvar('parse.cell', item('chart.cells', var('chart.index')))
    with s.if_(not_(eq(var('parse.cell'), text('0')))):
        s.clear_list('chart.lanes')
        s.setvar('parse.cursor', num(1))
        s.setvar('parse.laneBuf', text(''))
        with s.repeat(strlen(var('parse.cell'))):
            with s.if_else(eq(letter(var('parse.cursor'), var('parse.cell')), text('+'))) as br:
                with br.then():
                    s.add_to_list('chart.lanes', var('parse.laneBuf'))
                    s.setvar('parse.laneBuf', text(''))
                with br.else_():
                    s.setvar('parse.laneBuf',
                             join(var('parse.laneBuf'),
                                  letter(var('parse.cursor'), var('parse.cell'))))
            s.changevar('parse.cursor', num(1))
        s.add_to_list('chart.lanes', var('parse.laneBuf'))
        s.setvar('parse.k', num(1))
        with s.repeat(listlen('chart.lanes')):
            # sprite-local variable: each clone receives its own lane at creation
            s.setvar('note.lane', item('chart.lanes', var('parse.k')))
            s.create_clone()
            s.changevar('parse.k', num(1))
    with s.if_(and_(eq(var('chart.index'), var('chart.musicCell')),
                    eq(var('music.started'), num(0)))):
        s.setvar('music.started', num(1))
        s.play_sound(sound_name)
    s.changevar('chart.index', num(1))
s.wait(num(2.5))
s.broadcast('go_result')

# Fallback parser: only used if chart.cells is ever inconsistent.
s = Script(N, 'event_whenbroadcastreceived',
           {'BROADCAST_OPTION': ['chart.reparse', R.broadcasts['chart.reparse']]},
           x=-900, y=1400,
           comment='CHART ENGINE / 兜底解析器。正常启动不会执行；保证谱面文本始终是唯一权威数据源。')
s.clear_list('chart.cells')
s.setvar('parse.cursor', num(1))
s.setvar('parse.cellBuf', text(''))
with s.repeat(strlen(var('chart.source'))):
    with s.if_else(eq(letter(var('parse.cursor'), var('chart.source')), text(','))) as br:
        with br.then():
            s.add_to_list('chart.cells', var('parse.cellBuf'))
            s.setvar('parse.cellBuf', text(''))
        with br.else_():
            s.setvar('parse.cellBuf',
                     join(var('parse.cellBuf'),
                          letter(var('parse.cursor'), var('chart.source'))))
    s.changevar('parse.cursor', num(1))
s.add_to_list('chart.cells', var('parse.cellBuf'))

# --- note clone -----------------------------------------------------------
s = Script(N, 'control_start_as_clone', x=-560, y=-700,
           comment='NOTE CLONE / 透视运动 + 判定。lane 由母体的局部变量传入，不再经过全局队列，消除并发竞争。')
s.setvar('note.judged', num(0))
s.setvar('note.lastTime', timer())
s.setvar('note.y', var('view.spawnY'))
s.show()
for lane, x in (('1', -186), ('2', -67), ('3', 67), ('4', 186)):
    with s.if_(eq(var('note.lane'), text(lane))):
        s.setvar('note.nearX', num(x))
        s.switch_costume('NOTE' + lane)
s.goto_xy(mul(var('note.nearX'), var('view.farScale')), var('view.topY'))
s.set_size(mul(var('view.noteFarScale'), num(100)))

with s.repeat_until(lt(var('note.y'), num(-170))):
    s.setvar('note.dt', sub(timer(), var('note.lastTime')))
    s.setvar('note.lastTime', timer())
    s.changevar('note.y', sub(num(0), mul(var('judge.fallSpeed'), var('note.dt'))))
    s.setvar('note.p', div(sub(var('view.spawnY'), var('note.y')),
                           sub(var('view.spawnY'), var('judge.line'))))
    s.setvar('note.f', div(var('note.p'),
                           add(var('view.perspK'),
                               mul(sub(num(1), var('view.perspK')), var('note.p')))))
    s.setvar('note.ratio', add(var('view.farScale'),
                               mul(sub(num(1), var('view.farScale')), var('note.f'))))
    s.setvar('note.visX', mul(var('note.nearX'), var('note.ratio')))
    s.setvar('note.visY', add(var('view.topY'),
                              mul(sub(var('judge.line'), var('view.topY')), var('note.f'))))
    s.setvar('note.visSize',
             mul(add(var('view.noteFarScale'),
                     mul(sub(var('view.noteNearScale'), var('view.noteFarScale')),
                         var('note.f'))), num(100)))
    s.goto_xy(var('note.visX'), var('note.visY'))
    s.set_size(var('note.visSize'))

    # --- hit judgement -----------------------------------------------------
    with s.if_(eq(var('note.judged'), num(0))):
        with s.if_(gt(item('input.seq', var('note.lane')),
                      item('input.used', var('note.lane')))):
            with s.if_(not_(gt(sub(timer(), item('input.time', var('note.lane'))),
                               var('judge.pressExpire')))):
                s.setvar('note.dist', abs_(sub(var('note.y'), var('judge.line'))))
                s.setvar('note.grade', num(0))
                s.setvar('note.scoreAdd', num(0))
                s.setvar('note.judgeWord', text(''))
                e = s.if_else(not_(gt(var('note.dist'), var('judge.perfectWindow'))))
                with e.then():
                    s.setvar('note.grade', num(2))
                    s.setvar('note.scoreAdd', num(300))
                    s.setvar('note.judgeWord', text('PERFECT'))
                with e.else_():
                    with s.if_(not_(gt(var('note.dist'), var('judge.goodWindow')))):
                        s.setvar('note.grade', num(1))
                        s.setvar('note.scoreAdd', num(100))
                        s.setvar('note.judgeWord', text('GOOD'))
                with s.if_(gt(var('note.grade'), num(0))):
                    s.switch_costume_expr(join(text('HIT'), var('note.lane')),
                                          fallback='HIT1')
                    s.set_y(num(-97))
                    with s.repeat(num(10)):
                        s.turn_right(num(5))
                        s.change_size(num(10))
                    s.setvar('note.judged', num(1))
                    s.replace_list('input.used', var('note.lane'),
                                   item('input.seq', var('note.lane')))
                    s.changevar('score', var('note.scoreAdd'))
                    s.changevar('combo', num(1))
                    with s.if_(gt(var('combo'), var('max_combo'))):
                        s.setvar('max_combo', var('combo'))
                    e2 = s.if_else(eq(var('note.grade'), num(2)))
                    with e2.then():
                        s.changevar('perfect', num(1))
                    with e2.else_():
                        s.changevar('good', num(1))
                    s.setvar('judge_text', var('note.judgeWord'))
                    s.delete_clone()
    # --- miss ---------------------------------------------------------------
    with s.if_(eq(var('note.judged'), num(0))):
        with s.if_(lt(var('note.y'), sub(var('judge.line'), var('judge.goodWindow')))):
            s.setvar('note.judged', num(1))
            s.setvar('combo', num(0))
            s.changevar('miss', num(1))
            s.setvar('judge_text', text('MISS'))
            s.delete_clone()
s.delete_clone()
t_note['blocks'].update(N.d)
t_note['comments'].update(N.comments)

# ==========================================================================
# 7. HUD digits (24 clones, configuration driven by lists)
# ==========================================================================
H = BH
s = Script(H, 'event_whenflagclicked', x=0, y=0,
           comment='HUD / 启动时一次性创建 24 个数字槽位；槽位编号通过局部变量快照传给克隆。')
s.hide()
s.setvar('slot.index', num(0))
with s.repeat(num(24)):
    s.changevar('slot.index', num(1))
    s.create_clone()

s = Script(H, 'control_start_as_clone', x=440, y=0,
           comment='HUD CLONE / 每个槽位按配置列表渲染一位数字或字母；\n仅在字符变化时切换造型，避免每帧重绘。')
s.setvar('slot.field', item('hud.field', var('slot.index')))
s.setvar('slot.pos', item('hud.pos', var('slot.index')))
s.setvar('slot.x', item('hud.x', var('slot.index')))
s.setvar('slot.y', item('hud.y', var('slot.index')))
s.setvar('slot.size', item('hud.size', var('slot.index')))
s.setvar('slot.place', item('hud.place', var('slot.index')))
s.setvar('slot.kind', item('hud.kind', var('slot.index')))
s.set_size(var('slot.size'))
s.goto_xy(var('slot.x'), var('slot.y'))
s.setvar('slot.last', text(''))
with s.forever():
    e = s.if_else(eq(var('hud_on'), num(0)))
    with e.then():
        s.hide()
    with e.else_():
        s.setvar('slot.hidden', num(0))
        s.setvar('slot.char', text(''))
        # judgement word letters
        with s.if_(eq(var('slot.kind'), num(4))):
            s.setvar('slot.len', strlen(var('judge_text')))
            e2 = s.if_else(gt(var('slot.pos'), var('slot.len')))
            with e2.then():
                s.setvar('slot.hidden', num(1))
            with e2.else_():
                s.setvar('slot.char', join(text('e'),
                                           letter(var('slot.pos'), var('judge_text'))))
                s.goto_xy(mul(sub(sub(var('slot.pos'), num(1)),
                                  div(sub(var('slot.len'), num(1)), num(2))), num(16.8)),
                          num(-138))
        # score / combo / accuracy digits
        with s.if_(eq(var('slot.kind'), num(0))):
            s.setvar('slot.value', item('hud.vals', var('slot.field')))
            with s.if_(and_(gt(var('slot.place'), num(0)),
                            lt(var('slot.value'), pow10(var('slot.place'))))):
                s.setvar('slot.hidden', num(1))
            with s.if_(and_(eq(var('slot.field'), num(2)),
                            eq(var('slot.value'), num(0)))):
                s.setvar('slot.hidden', num(1))
            s.setvar('slot.char',
                     join(text('d'), mod(floor_(div(var('slot.value'),
                                                   pow10(var('slot.place')))), num(10))))
            with s.if_(and_(eq(var('slot.field'), num(2)),
                            gt(var('slot.value'), num(0)))):
                s.goto_xy(mul(sub(div(floor_(add(div(ln_(var('slot.value')),
                                                       num(2.302585092994046)),
                                                   num(1e-07))), num(2)),
                                  var('slot.place')), num(14.4)),
                          var('slot.y'))
        with s.if_(eq(var('slot.kind'), num(1))):
            s.setvar('slot.value', item('hud.vals', var('slot.field')))
            s.setvar('slot.char',
                     join(text('d'), mod(floor_(div(var('slot.value'),
                                                   pow10(var('slot.place')))), num(10))))
        with s.if_(eq(var('slot.kind'), num(2))):
            s.setvar('slot.char', text('d.'))
        with s.if_(eq(var('slot.kind'), num(3))):
            s.setvar('slot.char', text('d%'))
        e3 = s.if_else(eq(var('slot.hidden'), num(1)))
        with e3.then():
            s.hide()
        with e3.else_():
            with s.if_(not_(eq(var('slot.char'), var('slot.last')))):
                s.switch_costume_expr(var('slot.char'))
                s.setvar('slot.last', var('slot.char'))
            s.show()
    s.wait(num(0.02))
t_hud['blocks'].update(H.d)
t_hud['comments'].update(H.comments)

# ==========================================================================
# 8. Result digits
# ==========================================================================
Q = BR
s = Script(Q, 'event_whenflagclicked', x=0, y=0,
           comment='RESULT / 结算数字由 5 个字段（分数/准度/PERFECT/GOOD/MISS）展开成 21 个字符槽位。')
s.hide()
s = Script(Q, 'event_whenbroadcastreceived',
           {'BROADCAST_OPTION': ['go_result', R.broadcasts['go_result']]},
           x=0, y=220, comment='RESULT / 组装字符序列并创建克隆。')
s.clear_list('result.chars')
s.replace_list('result.values', num(1), var('score'))
s.replace_list('result.values', num(2), join(var('acc'), text('%')))
s.replace_list('result.values', num(3), var('perfect'))
s.replace_list('result.values', num(4), var('good'))
s.replace_list('result.values', num(5), var('miss'))
s.setvar('digit.fi', num(1))
with s.repeat(num(5)):
    s.setvar('digit.ss', item('result.values', var('digit.fi')))
    s.setvar('digit.ww', item('result.widths', var('digit.fi')))
    with s.repeat_until(not_(lt(strlen(var('digit.ss')), var('digit.ww')))):
        s.setvar('digit.ss', join(text(' '), var('digit.ss')))
    s.setvar('digit.ii', num(1))
    with s.repeat(var('digit.ww')):
        s.add_to_list('result.chars', letter(var('digit.ii'), var('digit.ss')))
        s.changevar('digit.ii', num(1))
    s.changevar('digit.fi', num(1))
s.setvar('digit.index', num(0))
with s.repeat(listlen('result.chars')):
    s.changevar('digit.index', num(1))
    s.create_clone()

s = Script(Q, 'control_start_as_clone', x=440, y=220,
           comment='RESULT CLONE / 空格表示右对齐填充，不生成可见字形。')
s.setvar('digit.ch', item('result.chars', var('digit.index')))
with s.if_(not_(eq(var('digit.ch'), text(' ')))):
    s.switch_costume_expr(join(text('d'), var('digit.ch')))
    s.set_size(item('result.size', var('digit.index')))
    s.goto_xy(item('result.x', var('digit.index')),
              item('result.y', var('digit.index')))
    s.show()

for bc, y in (('go_select', 440), ('go_play', 560), ('go_title', 680)):
    s = Script(Q, 'event_whenbroadcastreceived',
               {'BROADCAST_OPTION': [bc, R.broadcasts[bc]]},
               x=440, y=y, comment='RESULT / 离开结算页时，每个数字克隆自行销毁（母体为空操作）。')
    s.delete_clone()
t_result['blocks'].update(Q.d)
t_result['comments'].update(Q.comments)

# ==========================================================================
# 9. Assemble + package
# ==========================================================================
project = {
    'targets': targets,
    'monitors': [],
    'extensions': [],
    'customFonts': orig.get('customFonts', []),
    'meta': orig.get('meta', {'semver': '3.0.0', 'vm': '0.2.0', 'agent': ''})
}

# audio asset (byte-identical to the source project)
ASSET_BYTES[sound0['md5ext']] = sound_data

DST.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(DST, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.writestr('project.json', json.dumps(project, ensure_ascii=False, separators=(',', ':')))
    for fname, data in ASSET_BYTES.items():
        z.writestr(fname, data)

manifest = {
    'source': str(SRC),
    'output': str(DST),
    'targets': [t['name'] for t in targets],
    'block_counts': {t['name']: len(t['blocks']) for t in targets},
    'comment_counts': {t['name']: len(t['comments']) for t in targets},
    'variables': len(R.vars), 'lists': len(R.lists), 'broadcasts': len(R.broadcasts),
    'chart_cells': len(chart_cells),
    'chart_source_sha256': hashlib.sha256(chart_source.encode()).hexdigest(),
    'audio_md5': sound0['assetId'],
    'audio_bytes': len(sound_data),
    'broadcast_map': R.broadcasts,
    'variable_map': R.vars,
    'list_map': R.lists,
}
(ROOT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
print('built', DST, DST.stat().st_size, 'bytes')
print(json.dumps({k: manifest[k] for k in
                  ('targets', 'block_counts', 'comment_counts', 'variables',
                   'lists', 'broadcasts', 'chart_cells', 'audio_md5')}, indent=2))

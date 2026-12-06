'use strict';
// Build a clean, modern Scratch 3 rhythm game from the original chart + music.
// Usage: node tools/build.js
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const ROOT = path.resolve(__dirname, '..');
const ASSETS = path.join(ROOT, 'build', 'assets');
const OUT = path.join(ROOT, 'build');
const ORIG = 'C:/Users/Administrator/AppData/Local/Temp/opencode/scarthm_extract/project.json';

const orig = JSON.parse(fs.readFileSync(ORIG, 'utf8'));
const origStage = orig.targets.find((t) => t.isStage);
const origVar = (n) => {
  const e = Object.values(origStage.variables).find((v) => v[0] === n);
  return e && e[1];
};
const origList = (n) => {
  const e = Object.values(origStage.lists).find((v) => v[0] === n);
  return e && e[1];
};

// ---------------------------------------------------------------- chart data
const CHART = origVar('cf_chart-text');
const CELLS = CHART.split(',');
const BPM = 100;
const CLICK = (60 / BPM) / 3;            // 0.19999999999999998, exactly as the original
const LEAD0 = CELLS.findIndex((c) => c !== '0');
const MUSIC_CELL = 10;
const NOTE_TIME = [];
const NOTE_LANE = [];
for (let i = 0; i < CELLS.length; i++) {
  if (CELLS[i] !== '0') {
    for (const lane of CELLS[i].split('+')) {
      NOTE_TIME.push(i * CLICK);
      NOTE_LANE.push(Number(lane));
    }
  }
}
const CHART_END = (CELLS.length - 1) * CLICK;

const JUDGE_LINE = -92;
const FALL_SPEED = 600;
const SPAWN_Y = 999;
const TRACK_TOP_Y = 160;
const TRACK_FAR = 0.22;
const PERSP_K = 3.2;
const NOTE_FAR = 0.28;
const NOTE_NEAR = 1;
const PERFECT_W = 30;
const GOOD_W = 60;
const PRESS_EXPIRE = 0.2;
const FALL_TIME = (SPAWN_Y - JUDGE_LINE) / FALL_SPEED;
const MUSIC_OFFSET = (MUSIC_CELL - 1) * CLICK;
const N_NOTE = NOTE_TIME.length;

// ---------------------------------------------------------------- assets
function md5(buf) {
  return crypto.createHash('md5').update(buf).digest('hex');
}
function pngSize(buf) {
  return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
}
const assetCache = {};
function loadAsset(file) {
  if (!assetCache[file]) {
    const buf = fs.readFileSync(path.join(ASSETS, file));
    const ext = path.extname(file).slice(1);
    const size = ext === 'png' ? pngSize(buf) : { w: 0, h: 0 };
    assetCache[file] = { id: md5(buf), ext, w: size.w, h: size.h };
  }
  return assetCache[file];
}
function costume(name, file, res = 2) {
  const a = loadAsset(file);
  return {
    name, assetId: a.id, dataFormat: a.ext, bitmapResolution: res,
    rotationCenterX: a.w / 2, rotationCenterY: a.h / 2,
    md5ext: `${a.id}.${a.ext}`,
  };
}
function sound(name, file, rate, sampleCount) {
  const a = loadAsset(file);
  return {
    name, assetId: a.id, dataFormat: a.ext, rate, sampleCount,
    md5ext: `${a.id}.${a.ext}`,
  };
}

// ---------------------------------------------------------------- globals
const GVAR = {};
const GLIST = {};
const gvOrder = [];
const glOrder = [];
let gvN = 0;
let glN = 0;
function gvar(name, value) {
  const id = 'gv' + (++gvN);
  GVAR[name] = id;
  gvOrder.push([id, name, value]);
  return id;
}
function glist(name, value) {
  const id = 'gl' + (++glN);
  GLIST[name] = id;
  glOrder.push([id, name, value]);
  return id;
}

gvar('screen', 0);
gvar('cf_bpm', BPM);
gvar('cf_click_second', CLICK);
gvar('fall_time', FALL_TIME);
gvar('music_cell', MUSIC_CELL);
gvar('chart_start', 0);
gvar('music_started', 0);
gvar('chart_len', CHART.length);
gvar('lead', LEAD0 + 1);
gvar('judge_line', JUDGE_LINE);
gvar('fall_speed', FALL_SPEED);
gvar('spawn_y', SPAWN_Y);
gvar('track_top_y', TRACK_TOP_Y);
gvar('track_far_scale', TRACK_FAR);
gvar('persp_k', PERSP_K);
gvar('note_far_scale', NOTE_FAR);
gvar('note_near_scale', NOTE_NEAR);
gvar('perfect_window', PERFECT_W);
gvar('good_window', GOOD_W);
gvar('press_expire', PRESS_EXPIRE);
gvar('spawn_head', 1);
gvar('note_count', N_NOTE);
gvar('music_offset', MUSIC_OFFSET);
gvar('chart_end', CHART_END);
gvar('score', 0);
gvar('combo', 0);
gvar('max_combo', 0);
gvar('perfect', 0);
gvar('good', 0);
gvar('miss', 0);
gvar('bad', 0);
gvar('acc', 100);
gvar('judge_text', '');
gvar('judge_seq', 0);
gvar('hud_on', 0);
gvar('result_on', 0);
gvar('result_ready', 0);
gvar('text_mode', 0);
gvar('touch_lane', 0);
gvar('touch_f', 0);
gvar('touch_ratio', 1);
gvar('touch_x', 0);
gvar('rank', 'D');
gvar('ws_text', '');
gvar('ws_start', 1);
gvar('ws_count', 1);
gvar('ws_x', 0);
gvar('ws_y', 0);
gvar('ws_size', 100);
gvar('ws_gap', 20);
gvar('ws_align', 0);
gvar('as_out', '');
gvar('wi', 0);
gvar('aw', 0);
gvar('af', 0);
gvar('afs', '');
gvar('in_lane', 1);
gvar('ki', 0);
gvar('real_idx', 1);
gvar('temp_cell', '');
gvar('acc_num', 0);
gvar('acc_den', 0);
gvar('cf_chart-text', CHART);

glist('note_time', NOTE_TIME);
glist('note_lane', NOTE_LANE);
glist('cf-note_data', CELLS);
glist('spawn_queue', []);
glist('press_seq', [0, 0, 0, 0]);
glist('press_time', [0, 0, 0, 0]);
glist('used_seq', [0, 0, 0, 0]);
glist('hold_state', [0, 0, 0, 0]);
glist('tx_char', new Array(33).fill(''));
glist('tx_show', new Array(33).fill(0));
glist('tx_x', new Array(33).fill(0));
glist('tx_y', new Array(33).fill(0));
glist('tx_size', new Array(33).fill(100));

// ---------------------------------------------------------------- block DSL
const NUM = (v) => [1, [4, String(v)]];
const TXT = (v) => [1, [10, String(v)]];
function inp(v) {
  if (Array.isArray(v)) return v;
  if (typeof v === 'number') return NUM(v);
  if (typeof v === 'string' && CUR && CUR.blocks[v]) return [3, v, [10, '']];
  return TXT(v);
}
const VIN = (name) => [3, [12, name, GVAR[name]], [10, '']];
const LIN = (name) => [3, [13, name, GLIST[name]], [10, '']];
const REP = (id) => [3, id, [10, '']];
function BOOL(v) {
  if (Array.isArray(v)) return [2, v[1]];
  return [2, v];
}

const BC = { startcf: 'bc1', show_result: 'bc2', play_music: 'bc3', to_select: 'bc4' };

let CUR = null;
function setTarget(t) {
  CUR = t;
}
function blk(opcode, fields, inputs, opts = {}) {
  const id = opts.id || ('b' + (CUR._n++));
  const b = {
    opcode, next: null, parent: null,
    inputs: inputs || {}, fields: fields || {}, shadow: !!opts.shadow,
    topLevel: false,
  };
  if (opts.mutation) b.mutation = opts.mutation;
  if (opts.topLevel) {
    b.topLevel = true;
    b.x = opts.x || 0;
    b.y = opts.y || 0;
  }
  CUR.blocks[id] = b;
  return id;
}
function seq(ids) {
  const a = ids.filter(Boolean);
  for (let i = 0; i < a.length - 1; i++) {
    CUR.blocks[a[i]].next = a[i + 1];
    CUR.blocks[a[i + 1]].parent = a[i];
  }
  return a[0] || null;
}
function sub(id, key, ids) {
  const first = seq(ids);
  if (first) {
    CUR.blocks[first].parent = id;
    CUR.blocks[id].inputs[key] = [2, first];
  }
  return id;
}
function script(hatId, body) {
  const first = seq(body);
  if (first) {
    CUR.blocks[first].parent = hatId;
    CUR.blocks[hatId].next = first;
  }
  return hatId;
}

// events
const whenFlag = (x = 0, y = 0) => blk('event_whenflagclicked', {}, {}, { topLevel: true, x, y });
const whenClicked = (x = 0, y = 0) => blk('event_whenthisspriteclicked', {}, {}, { topLevel: true, x, y });
function whenBroadcast(name, x = 0, y = 0) {
  return blk('event_whenbroadcastreceived', { BROADCAST_OPTION: [name, BC[name]] }, {}, { topLevel: true, x, y });
}
function broadcast(name) {
  return blk('event_broadcast', {}, { BROADCAST_INPUT: [1, [11, name, BC[name]]] });
}
function broadcastWait(name) {
  return blk('event_broadcastandwait', {}, { BROADCAST_INPUT: [1, [11, name, BC[name]]] });
}

// control
const wait = (s) => blk('control_wait', {}, { DURATION: inp(s) });
function repeat(n, body) {
  const id = blk('control_repeat', {}, { TIMES: inp(n) });
  return sub(id, 'SUBSTACK', body);
}
function forever(body) {
  const id = blk('control_forever', {}, {});
  return sub(id, 'SUBSTACK', body);
}
function ifThen(cond, body) {
  const id = blk('control_if', {}, { CONDITION: BOOL(cond) });
  return sub(id, 'SUBSTACK', body);
}
function ifElse(cond, body, body2) {
  const id = blk('control_if_else', {}, { CONDITION: BOOL(cond) });
  sub(id, 'SUBSTACK', body);
  sub(id, 'SUBSTACK2', body2);
  return id;
}
function repeatUntil(cond, body) {
  const id = blk('control_repeat_until', {}, { CONDITION: BOOL(cond) });
  return sub(id, 'SUBSTACK', body);
}
const waitUntil = (cond) => blk('control_wait_until', {}, { CONDITION: BOOL(cond) });
const stopAll = () => blk('control_stop', { STOP_OPTION: ['all', null] }, {});
function createClone(name) {
  const sh = blk('control_create_clone_of_menu', { CLONE_OPTION: [name, null] }, {}, { shadow: true });
  const id = blk('control_create_clone_of', {}, { CLONE_OPTION: [1, sh] });
  CUR.blocks[sh].parent = id;
  return id;
}
const deleteClone = () => blk('control_delete_this_clone', {}, {});

// motion / looks
const gotoXY = (x, y) => blk('motion_gotoxy', {}, { X: inp(x), Y: inp(y) });
const setX = (x) => blk('motion_setx', {}, { X: inp(x) });
const setY = (y) => blk('motion_sety', {}, { Y: inp(y) });
const changeY = (y) => blk('motion_changeyby', {}, { DY: inp(y) });
const turnRight = (d) => blk('motion_turnright', {}, { DEGREES: inp(d) });
const show = () => blk('looks_show', {}, {});
const hide = () => blk('looks_hide', {}, {});
const setSize = (s) => blk('looks_setsizeto', {}, { SIZE: inp(s) });
const changeSize = (s) => blk('looks_changesizeby', {}, { CHANGE: inp(s) });
const setEffect = (e, v) => blk('looks_seteffectto', { EFFECT: [e, null] }, { VALUE: inp(v) });
const changeEffect = (e, v) => blk('looks_changeeffectby', { EFFECT: [e, null] }, { CHANGE: inp(v) });
const goFront = () => blk('looks_gotofrontback', { FRONT_BACK: ['front', null] }, {});
function costumeStatic(name) {
  const sh = blk('looks_costume', { COSTUME: [name, null] }, {}, { shadow: true });
  const id = blk('looks_switchcostumeto', {}, { COSTUME: [1, sh] });
  CUR.blocks[sh].parent = id;
  return id;
}
function costumeDyn(rep, fallback) {
  const sh = blk('looks_costume', { COSTUME: [fallback || '', null] }, {}, { shadow: true });
  const inner = Array.isArray(rep) ? rep[1] : rep;
  const id = blk('looks_switchcostumeto', {}, { COSTUME: [3, inner, sh] });
  CUR.blocks[sh].parent = id;
  return id;
}

// data
const setVar = (name, v) => blk('data_setvariableto', { VARIABLE: [name, GVAR[name]] }, { VALUE: inp(v) });
const changeVar = (name, v) => blk('data_changevariableby', { VARIABLE: [name, GVAR[name]] }, { VALUE: inp(v) });
const setLocal = (name, v) => blk('data_setvariableto', { VARIABLE: [name, CUR._locals[name]] }, { VALUE: inp(v) });
const changeLocal = (name, v) => blk('data_changevariableby', { VARIABLE: [name, CUR._locals[name]] }, { VALUE: inp(v) });
const listAdd = (name, v) => blk('data_addtolist', { LIST: [name, GLIST[name]] }, { ITEM: inp(v) });
const listDel = (name, i) => blk('data_deleteoflist', { LIST: [name, GLIST[name]] }, { INDEX: inp(i) });
const listDelAll = (name) => blk('data_deletealloflist', { LIST: [name, GLIST[name]] }, {});
const listReplace = (name, i, v) => blk('data_replaceitemoflist', { LIST: [name, GLIST[name]] }, { INDEX: inp(i), ITEM: inp(v) });
const listItem = (name, i) => blk('data_itemoflist', { LIST: [name, GLIST[name]] }, { INDEX: inp(i) });
const listLen = (name) => blk('data_lengthoflist', { LIST: [name, GLIST[name]] }, {});
const listIndex = (name, v) => blk('data_itemnumoflist', { LIST: [name, GLIST[name]] }, { ITEM: inp(v) });

// operators
const add = (a, b) => blk('operator_add', {}, { NUM1: inp(a), NUM2: inp(b) });
const subtract = (a, b) => blk('operator_subtract', {}, { NUM1: inp(a), NUM2: inp(b) });
const multiply = (a, b) => blk('operator_multiply', {}, { NUM1: inp(a), NUM2: inp(b) });
const divide = (a, b) => blk('operator_divide', {}, { NUM1: inp(a), NUM2: inp(b) });
const modulo = (a, b) => blk('operator_mod', {}, { NUM1: inp(a), NUM2: inp(b) });
const roundOp = (a) => blk('operator_round', {}, { NUM: inp(a) });
const mathop = (op, a) => blk('operator_mathop', { OPERATOR: [op, null] }, { NUM: inp(a) });
const absOp = (a) => mathop('abs', a);
const floorOp = (a) => mathop('floor', a);
const lt = (a, b) => blk('operator_lt', {}, { OPERAND1: inp(a), OPERAND2: inp(b) });
const gt = (a, b) => blk('operator_gt', {}, { OPERAND1: inp(a), OPERAND2: inp(b) });
const eq = (a, b) => blk('operator_equals', {}, { OPERAND1: inp(a), OPERAND2: inp(b) });
const andOp = (a, b) => blk('operator_and', {}, { OPERAND1: BOOL(a), OPERAND2: BOOL(b) });
const orOp = (a, b) => blk('operator_or', {}, { OPERAND1: BOOL(a), OPERAND2: BOOL(b) });
const notOp = (a) => blk('operator_not', {}, { OPERAND: BOOL(a) });
const joinOp = (a, b) => blk('operator_join', {}, { STRING1: inp(a), STRING2: inp(b) });
const letterOf = (i, s) => blk('operator_letter_of', {}, { LETTER: inp(i), STRING: inp(s) });
const lengthOf = (s) => blk('operator_length', {}, { STRING: inp(s) });
const containsOp = (a, b) => blk('operator_contains', {}, { STRING1: inp(a), STRING2: inp(b) });

// sensing / sound
const timer = () => blk('sensing_timer', {}, {});
const mouseDown = () => blk('sensing_mousedown', {}, {});
const mouseX = () => blk('sensing_mousex', {}, {});
const mouseY = () => blk('sensing_mousey', {}, {});
function keyPressed(k) {
  const sh = blk('sensing_keyoptions', { KEY_OPTION: [k, null] }, {}, { shadow: true });
  const id = blk('sensing_keypressed', {}, { KEY_OPTION: [1, sh] });
  CUR.blocks[sh].parent = id;
  return id;
}
function touchingMouse() {
  const sh = blk('sensing_touchingobjectmenu', { TOUCHINGOBJECTMENU: ['_mouse_', null] }, {}, { shadow: true });
  const id = blk('sensing_touchingobject', {}, { TOUCHINGOBJECTMENU: [1, sh] });
  CUR.blocks[sh].parent = id;
  return id;
}
function playSound(name) {
  const sh = blk('sound_sounds_menu', { SOUND_MENU: [name, null] }, {}, { shadow: true });
  const id = blk('sound_play', {}, { SOUND_MENU: [1, sh] });
  CUR.blocks[sh].parent = id;
  return id;
}
const stopSounds = () => blk('sound_stopallsounds', {}, {});

// procedures
const PROCS = {};
function defineProc(proccode, argNames, warp, body, x, y) {
  const safe = proccode.replace(/[^a-zA-Z0-9]/g, '_');
  const argIds = argNames.map((n, i) => `p_${safe}_${i}`);
  const mutation = {
    tagName: 'mutation', children: [],
    proccode,
    argumentids: JSON.stringify(argIds),
    argumentnames: JSON.stringify(argNames),
    argumentdefaults: JSON.stringify(argNames.map(() => '')),
    warp: warp ? 'true' : 'false',
  };
  const proto = blk('procedures_prototype', {}, {}, { shadow: true, mutation });
  const def = blk('procedures_definition', {}, { custom_block: [1, proto] }, { topLevel: true, x, y });
  CUR.blocks[proto].parent = def;
  const first = seq(body);
  if (first) {
    CUR.blocks[first].parent = def;
    CUR.blocks[def].next = first;
  }
  PROCS[proccode] = { argNames, argIds, warp: !!warp };
  return def;
}
function callProc(proccode, args = []) {
  const p = PROCS[proccode];
  const inputs = {};
  p.argIds.forEach((id, i) => {
    if (args[i] !== undefined) inputs[id] = inp(args[i]);
  });
  return blk('procedures_call', {}, inputs, {
    mutation: {
      tagName: 'mutation', children: [],
      proccode,
      argumentids: JSON.stringify(p.argIds),
      argumentnames: JSON.stringify(p.argNames),
      argumentdefaults: JSON.stringify(p.argNames.map(() => '')),
      warp: p.warp ? 'true' : 'false',
    },
  });
}
const arg = (name) => blk('argument_reporter_string_number', { VALUE: [name, null] }, {});

// ---------------------------------------------------------------- targets
function newTarget(name, opts = {}) {
  const t = {
    isStage: false, name,
    variables: {}, lists: {}, broadcasts: {},
    blocks: {}, comments: {},
    currentCostume: 0, costumes: [], sounds: [],
    volume: 100, layerOrder: 0,
    visible: false, x: 0, y: 0, size: 100, direction: 90,
    draggable: false, rotationStyle: 'all around',
    ...opts,
  };
  t._n = 0;
  t._lv = 0;
  t._locals = {};
  return t;
}
function addLocal(t, name, value = 0) {
  const id = 'lv' + (++t._lv);
  t.variables[id] = [name, value];
  t._locals[name] = id;
  return id;
}
const LV = (name) => [3, [12, name, CUR._locals[name]], [10, '']];

// ================================================================ STAGE
const stage = newTarget('Stage', {
  isStage: true, layerOrder: 0, visible: true,
  tempo: 60, videoTransparency: 50, videoState: 'on', textToSpeechLanguage: null,
});
setTarget(stage);
stage.costumes = [
  costume('menu', 'menu_bg.png'),
  costume('game', 'game_bg.png'),
  costume('result', 'result_bg.png'),
];
stage.broadcasts = { bc1: 'startcf', bc2: 'show_result', bc3: 'play_music', bc4: 'to_select' };
for (const [id, name, value] of gvOrder) stage.variables[id] = [name, value];
for (const [id, name, value] of glOrder) stage.lists[id] = [name, value];

script(whenFlag(0, 0), [costumeStatic('menu')]);
script(whenBroadcast('startcf', 0, 200), [costumeStatic('game')]);
script(whenBroadcast('show_result', 0, 400), [costumeStatic('result')]);
script(whenBroadcast('to_select', 0, 600), [costumeStatic('menu')]);

// ================================================================ CONDUCTOR
const conductor = newTarget('Conductor', { layerOrder: 10, visible: false });
setTarget(conductor);
conductor.costumes = [costume('blank', 'blank.png')];
conductor.sounds = [sound('music', '9777f999f9f2425c7f21027c232dc139.mp3', 48000, 6483851)];

// ---- reset game
defineProc('reset game', [], true, [
  setVar('score', 0),
  setVar('combo', 0),
  setVar('max_combo', 0),
  setVar('perfect', 0),
  setVar('good', 0),
  setVar('miss', 0),
  setVar('bad', 0),
  setVar('acc', 100),
  setVar('judge_text', ''),
], 0, 0);

// ---- init input
const four = (list, v) => [listDelAll(list), listAdd(list, v), listAdd(list, v), listAdd(list, v), listAdd(list, v)];
defineProc('init input', [], true, [
  ...four('hold_state', 0),
  ...four('press_seq', 0),
  ...four('press_time', 0),
  ...four('used_seq', 0),
], 0, 260);

// ---- parse chart (safety net; lists are normally prefilled)
defineProc('parse chart', [], true, [
  listDelAll('cf-note_data'),
  setVar('real_idx', 1),
  setVar('temp_cell', ''),
  repeat(lengthOf(VIN('cf_chart-text')), [
    ifElse(eq(letterOf(VIN('real_idx'), VIN('cf_chart-text')), ','), [
      listAdd('cf-note_data', VIN('temp_cell')),
      setVar('temp_cell', ''),
    ], [
      setVar('temp_cell', joinOp(VIN('temp_cell'), letterOf(VIN('real_idx'), VIN('cf_chart-text')))),
    ]),
    changeVar('real_idx', 1),
  ]),
  listAdd('cf-note_data', VIN('temp_cell')),
], 0, 520);

// ---- reset text
defineProc('reset text', [], true, [
  setVar('wi', 1),
  repeat(33, [
    listReplace('tx_show', VIN('wi'), 0),
    listReplace('tx_char', VIN('wi'), ''),
    changeVar('wi', 1),
  ]),
], 0, 780);

// ---- write str
defineProc('write str', [], true, [
  setVar('aw', lengthOf(VIN('ws_text'))),
  ifThen(gt(VIN('aw'), VIN('ws_count')), [setVar('aw', VIN('ws_count'))]),
  setVar('wi', 1),
  repeat(VIN('ws_count'), [
    ifThen(lt(subtract(VIN('wi'), 1), VIN('aw')), [
      setVar('ki', add(subtract(VIN('ws_start'), 1), VIN('wi'))),
      listReplace('tx_show', VIN('ki'), 1),
      listReplace('tx_char', VIN('ki'), letterOf(VIN('wi'), VIN('ws_text'))),
      ifElse(eq(VIN('ws_align'), 1), [
        listReplace('tx_x', VIN('ki'), subtract(VIN('ws_x'), multiply(subtract(VIN('aw'), VIN('wi')), VIN('ws_gap')))),
      ], [
        listReplace('tx_x', VIN('ki'), add(VIN('ws_x'), multiply(subtract(subtract(VIN('wi'), 1), divide(subtract(VIN('aw'), 1), 2)), VIN('ws_gap')))),
      ]),
      listReplace('tx_y', VIN('ki'), VIN('ws_y')),
      listReplace('tx_size', VIN('ki'), VIN('ws_size')),
    ]),
    changeVar('wi', 1),
  ]),
], 0, 1040);

// ---- acc string
defineProc('acc string', [], true, [
  setVar('acc_den', add(add(add(VIN('perfect'), VIN('good')), VIN('bad')), VIN('miss'))),
  ifElse(gt(VIN('acc_den'), 0), [
    setVar('acc_num', add(add(VIN('perfect'), multiply(VIN('good'), 0.65)), multiply(VIN('bad'), 0.3))),
    setVar('acc', divide(roundOp(multiply(divide(VIN('acc_num'), VIN('acc_den')), 10000)), 100)),
  ], [
    setVar('acc', 100),
  ]),
  setVar('aw', floorOp(VIN('acc'))),
  setVar('af', roundOp(multiply(subtract(VIN('acc'), VIN('aw')), 100))),
  ifThen(eq(VIN('af'), 100), [
    changeVar('aw', 1),
    setVar('af', 0),
  ]),
  setVar('afs', joinOp('', VIN('af'))),
  ifThen(lt(VIN('af'), 10), [setVar('afs', joinOp('0', VIN('af')))]),
  setVar('as_out', joinOp(joinOp(VIN('aw'), '.'), joinOp(VIN('afs'), '%'))),
], 0, 1300);

// ---- refresh hud
defineProc('refresh hud', [], true, [
  callProc('reset text'),
  setVar('ws_text', joinOp('', VIN('score'))),
  setVar('ws_start', 1), setVar('ws_count', 6),
  setVar('ws_x', 226), setVar('ws_y', 150), setVar('ws_size', 45),
  setVar('ws_gap', 10.8), setVar('ws_align', 1),
  callProc('write str'),
  ifThen(gt(VIN('combo'), 0), [
    setVar('ws_text', joinOp('', VIN('combo'))),
    setVar('ws_start', 7), setVar('ws_count', 4),
    setVar('ws_x', 0), setVar('ws_y', 166), setVar('ws_size', 60),
    setVar('ws_gap', 14.4), setVar('ws_align', 0),
    callProc('write str'),
  ]),
  callProc('acc string'),
  setVar('ws_text', VIN('as_out')),
  setVar('ws_start', 11), setVar('ws_count', 7),
  setVar('ws_x', 226), setVar('ws_y', 112), setVar('ws_size', 45),
  setVar('ws_gap', 10.8), setVar('ws_align', 1),
  callProc('write str'),
], 0, 1560);

// ---- refresh result
const resultRow = (start, count, x, y, size, gap, align, text) => [
  setVar('ws_text', text),
  setVar('ws_start', start), setVar('ws_count', count),
  setVar('ws_x', x), setVar('ws_y', y), setVar('ws_size', size),
  setVar('ws_gap', gap), setVar('ws_align', align),
  callProc('write str'),
];
defineProc('refresh result', [], true, [
  callProc('reset text'),
  ...resultRow(1, 6, 200, 62, 64, 14, 1, joinOp('', VIN('score'))),
  callProc('acc string'),
  ...resultRow(11, 7, 200, 12, 50, 12, 1, VIN('as_out')),
  ...resultRow(18, 4, 200, -34, 44, 10, 1, joinOp('', VIN('perfect'))),
  ...resultRow(22, 4, 200, -80, 44, 10, 1, joinOp('', VIN('good'))),
  ...resultRow(26, 4, 200, -126, 44, 10, 1, joinOp('', VIN('miss'))),
  ...resultRow(30, 4, -120, -40, 56, 12, 0, joinOp('', VIN('max_combo'))),
], 0, 1820);

// ---- input handling
function laneInput(lane, key) {
  return ifElse(orOp(keyPressed(key), eq(VIN('touch_lane'), lane)), [
    ifThen(eq(listItem('hold_state', lane), 0), [
      listReplace('hold_state', lane, 1),
      listReplace('press_seq', lane, add(listItem('press_seq', lane), 1)),
      listReplace('press_time', lane, timer()),
    ]),
  ], [
    listReplace('hold_state', lane, 0),
  ]);
}

const touchUpdate = ifElse(mouseDown(), [
  setVar('touch_f', divide(subtract(VIN('track_top_y'), mouseY()), subtract(VIN('track_top_y'), VIN('judge_line')))),
  ifThen(lt(VIN('touch_f'), 0), [setVar('touch_f', 0)]),
  ifThen(gt(VIN('touch_f'), 1.5), [setVar('touch_f', 1.5)]),
  setVar('touch_ratio', add(VIN('track_far_scale'), multiply(subtract(1, VIN('track_far_scale')), VIN('touch_f')))),
  setVar('touch_x', divide(mouseX(), VIN('touch_ratio'))),
  ifElse(gt(mouseY(), VIN('track_top_y')), [setVar('touch_lane', 0)], [
    ifElse(lt(VIN('touch_x'), -126.5), [setVar('touch_lane', 1)], [
      ifElse(lt(VIN('touch_x'), 0), [setVar('touch_lane', 2)], [
        ifElse(lt(VIN('touch_x'), 126.5), [setVar('touch_lane', 3)], [setVar('touch_lane', 4)]),
      ]),
    ]),
  ]),
], [
  setVar('touch_lane', 0),
]);

// ---- main loop
script(whenFlag(0, 0), [
  hide(),
  setVar('screen', 0),
  setVar('hud_on', 0),
  setVar('result_on', 0),
  setVar('text_mode', 0),
  setVar('result_ready', 0),
  setVar('judge_seq', 0),
  callProc('reset game'),
  callProc('init input'),
  callProc('reset text'),
  forever([
    touchUpdate,
    laneInput(1, 'd'),
    laneInput(2, 'f'),
    laneInput(3, 'j'),
    laneInput(4, 'k'),
    ifThen(eq(VIN('screen'), 2), [callProc('refresh hud')]),
    ifThen(eq(VIN('screen'), 3), [callProc('refresh result')]),
  ]),
]);

// ---- start chart
script(whenBroadcast('startcf', 0, 200), [
  stopSounds(),
  setVar('screen', 2),
  setVar('hud_on', 1),
  setVar('result_on', 0),
  setVar('text_mode', 0),
  setVar('result_ready', 0),
  callProc('reset game'),
  callProc('init input'),
  listDelAll('spawn_queue'),
  setVar('spawn_head', 1),
  setVar('music_started', 0),
  setVar('chart_start', subtract(timer(), listItem('note_time', 1))),
  callProc('reset text'),
  callProc('refresh hud'),
  broadcast('play_music'),
  repeatUntil(gt(VIN('spawn_head'), VIN('note_count')), [
    waitUntil(notOp(lt(subtract(timer(), VIN('chart_start')), listItem('note_time', VIN('spawn_head'))))),
    listAdd('spawn_queue', listItem('note_lane', VIN('spawn_head'))),
    createClone('Note'),
    changeVar('spawn_head', 1),
  ]),
  waitUntil(notOp(lt(subtract(timer(), VIN('chart_start')), add(VIN('chart_end'), 2.5)))),
  broadcast('show_result'),
]);

// ---- music
script(whenBroadcast('play_music', 0, 400), [
  waitUntil(notOp(lt(subtract(timer(), VIN('chart_start')), VIN('music_offset')))),
  ifThen(eq(VIN('music_started'), 0), [
    setVar('music_started', 1),
    playSound('music'),
  ]),
]);

// ---- show result
script(whenBroadcast('show_result', 0, 600), [
  stopSounds(),
  setVar('screen', 3),
  setVar('hud_on', 0),
  setVar('result_on', 1),
  setVar('text_mode', 1),
  setVar('result_ready', 0),
  ifElse(notOp(lt(VIN('acc'), 98)), [setVar('rank', 'S')], [
    ifElse(notOp(lt(VIN('acc'), 95)), [setVar('rank', 'A')], [
      ifElse(notOp(lt(VIN('acc'), 90)), [setVar('rank', 'B')], [
        ifElse(notOp(lt(VIN('acc'), 80)), [setVar('rank', 'C')], [setVar('rank', 'D')]),
      ]),
    ]),
  ]),
  callProc('refresh result'),
  wait(1.5),
  setVar('result_ready', 1),
]);

// ---- back to select
script(whenBroadcast('to_select', 0, 800), [
  stopSounds(),
  setVar('screen', 1),
  setVar('hud_on', 0),
  setVar('result_on', 0),
  setVar('text_mode', 0),
  setVar('result_ready', 0),
  callProc('reset text'),
]);

// ================================================================ NOTE
const whenClone = (x = 0, y = 0) => blk('control_start_as_clone', {}, {}, { topLevel: true, x, y });

const note = newTarget('Note', { layerOrder: 3, visible: false });
setTarget(note);
note.costumes = [
  costume('note1', 'note1.png'), costume('note2', 'note2.png'),
  costume('note3', 'note3.png'), costume('note4', 'note4.png'),
  costume('burst1', 'burst1.png'), costume('burst2', 'burst2.png'),
  costume('burst3', 'burst3.png'), costume('burst4', 'burst4.png'),
];
['lane', 'note_y', 'judged', 't0', 'lane_x', 'p', 'f', 'ratio', 'vis_x', 'vis_y', 'vis_size', 'dist'].forEach((n) => addLocal(note, n, 0));

// burst animation (non-warp so the 10 steps are visible, like the original)
defineProc('burst', [], false, [
  costumeDyn(joinOp('burst', LV('lane')), 'burst1'),
  setY(-97),
  repeat(10, [turnRight(5), changeSize(10), wait(0.02)]),
], 0, 0);

script(whenFlag(0, 0), [hide()]);

script(whenClone(0, 200), [
  setLocal('lane', listItem('spawn_queue', 1)),
  listDel('spawn_queue', 1),
  setLocal('lane_x', 0),
  ifThen(eq(LV('lane'), 1), [setLocal('lane_x', -186)]),
  ifThen(eq(LV('lane'), 2), [setLocal('lane_x', -67)]),
  ifThen(eq(LV('lane'), 3), [setLocal('lane_x', 67)]),
  ifThen(eq(LV('lane'), 4), [setLocal('lane_x', 186)]),
  setLocal('t0', timer()),
  setLocal('judged', 0),
  setLocal('note_y', VIN('spawn_y')),
  costumeDyn(joinOp('note', LV('lane')), 'note1'),
  show(),
  repeatUntil(lt(LV('note_y'), -170), [
    setLocal('note_y', subtract(VIN('spawn_y'), multiply(VIN('fall_speed'), subtract(timer(), LV('t0'))))),
    setLocal('p', divide(subtract(VIN('spawn_y'), LV('note_y')), subtract(VIN('spawn_y'), VIN('judge_line')))),
    setLocal('f', divide(LV('p'), add(VIN('persp_k'), multiply(subtract(1, VIN('persp_k')), LV('p'))))),
    setLocal('ratio', add(VIN('track_far_scale'), multiply(subtract(1, VIN('track_far_scale')), LV('f')))),
    setLocal('vis_x', multiply(LV('lane_x'), LV('ratio'))),
    setLocal('vis_y', add(VIN('track_top_y'), multiply(subtract(VIN('judge_line'), VIN('track_top_y')), LV('f')))),
    setLocal('vis_size', multiply(add(VIN('note_far_scale'), multiply(subtract(VIN('note_near_scale'), VIN('note_far_scale')), LV('f'))), 100)),
    gotoXY(LV('vis_x'), LV('vis_y')),
    setSize(LV('vis_size')),
    // judgement
    ifThen(eq(LV('judged'), 0), [
      ifThen(gt(listItem('press_seq', LV('lane')), listItem('used_seq', LV('lane'))), [
        ifThen(notOp(gt(subtract(timer(), listItem('press_time', LV('lane'))), VIN('press_expire'))), [
          setLocal('dist', absOp(subtract(LV('note_y'), VIN('judge_line')))),
          ifElse(notOp(gt(LV('dist'), VIN('perfect_window'))), [
            setLocal('judged', 1),
            listReplace('used_seq', LV('lane'), listItem('press_seq', LV('lane'))),
            changeVar('score', 300),
            changeVar('combo', 1),
            ifThen(gt(VIN('combo'), VIN('max_combo')), [setVar('max_combo', VIN('combo'))]),
            changeVar('perfect', 1),
            setVar('judge_text', 'PERFECT'),
            changeVar('judge_seq', 1),
            callProc('burst'),
            deleteClone(),
          ], [
            ifThen(notOp(gt(LV('dist'), VIN('good_window'))), [
              setLocal('judged', 1),
              listReplace('used_seq', LV('lane'), listItem('press_seq', LV('lane'))),
              changeVar('score', 100),
              changeVar('combo', 1),
              ifThen(gt(VIN('combo'), VIN('max_combo')), [setVar('max_combo', VIN('combo'))]),
              changeVar('good', 1),
              setVar('judge_text', 'GOOD'),
              changeVar('judge_seq', 1),
              callProc('burst'),
              deleteClone(),
            ]),
          ]),
        ]),
      ]),
    ]),
    // miss
    ifThen(eq(LV('judged'), 0), [
      ifThen(lt(LV('note_y'), subtract(VIN('judge_line'), VIN('good_window'))), [
        setLocal('judged', 1),
        setVar('combo', 0),
        changeVar('miss', 1),
        setVar('judge_text', 'MISS'),
        changeVar('judge_seq', 1),
        deleteClone(),
      ]),
    ]),
  ]),
  deleteClone(),
]);

// ================================================================ TRACK
const track = newTarget('Track', { layerOrder: 1, visible: false });
setTarget(track);
track.costumes = [costume('track', 'track.png')];
script(whenFlag(0, 0), [
  hide(),
  gotoXY(0, 0),
  setSize(100),
  forever([ifElse(eq(VIN('screen'), 2), [show()], [hide()])]),
]);

// ================================================================ LANE GLOW
const glow = newTarget('LaneGlow', { layerOrder: 2, visible: false });
setTarget(glow);
glow.costumes = [
  costume('glow1', 'glow1.png'), costume('glow2', 'glow2.png'),
  costume('glow3', 'glow3.png'), costume('glow4', 'glow4.png'),
];
addLocal(glow, 'lane', 0);
addLocal(glow, 'gx', 0);

script(whenFlag(0, 0), [
  hide(),
  setLocal('lane', 0),
  repeat(4, [
    changeLocal('lane', 1),
    createClone('LaneGlow'),
  ]),
]);

script(whenClone(0, 200), [
  hide(),
  costumeDyn(joinOp('glow', LV('lane')), 'glow1'),
  setLocal('gx', 0),
  ifThen(eq(LV('lane'), 1), [setLocal('gx', -186)]),
  ifThen(eq(LV('lane'), 2), [setLocal('gx', -67)]),
  ifThen(eq(LV('lane'), 3), [setLocal('gx', 67)]),
  ifThen(eq(LV('lane'), 4), [setLocal('gx', 186)]),
  forever([
    ifElse(andOp(eq(VIN('screen'), 2), eq(listItem('hold_state', LV('lane')), 1)), [
      gotoXY(LV('gx'), -112),
      setSize(100),
      show(),
    ], [hide()]),
  ]),
]);

// ================================================================ HUD
const hud = newTarget('HUD', { layerOrder: 4, visible: false });
setTarget(hud);
hud.costumes = [costume('hud', 'hud.png')];
script(whenFlag(0, 0), [
  hide(),
  gotoXY(0, 0),
  setSize(100),
  forever([ifElse(eq(VIN('screen'), 2), [show()], [hide()])]),
]);

// ================================================================ TEXT
const text = newTarget('Text', { layerOrder: 6, visible: false });
setTarget(text);
text.costumes = [];
for (let i = 0; i < 10; i++) text.costumes.push(costume('g' + i, 'g' + i + '.png'));
text.costumes.push(costume('gdot', 'gdot.png'));
text.costumes.push(costume('gpct', 'gpct.png'));
addLocal(text, 'slot', 0);
addLocal(text, 'last', '');
addLocal(text, 'ch', '');
addLocal(text, 'cst', '');

script(whenFlag(0, 0), [
  hide(),
  setLocal('slot', 0),
  repeat(33, [
    changeLocal('slot', 1),
    createClone('Text'),
  ]),
]);

script(whenClone(0, 200), [
  setLocal('last', ''),
  hide(),
  forever([
    ifElse(andOp(
      orOp(eq(VIN('screen'), 2), eq(VIN('screen'), 3)),
      eq(listItem('tx_show', LV('slot')), 1)
    ), [
      setSize(listItem('tx_size', LV('slot'))),
      gotoXY(listItem('tx_x', LV('slot')), listItem('tx_y', LV('slot'))),
      setLocal('ch', listItem('tx_char', LV('slot'))),
      ifElse(eq(LV('ch'), '.'), [setLocal('cst', 'gdot')], [
        ifElse(eq(LV('ch'), '%'), [setLocal('cst', 'gpct')], [
          setLocal('cst', joinOp('g', LV('ch'))),
        ]),
      ]),
      ifThen(notOp(eq(LV('cst'), LV('last'))), [
        costumeDyn(LV('cst'), 'g0'),
        setLocal('last', LV('cst')),
      ]),
      show(),
    ], [hide()]),
  ]),
]);

// ================================================================ JUDGE
const judge = newTarget('Judge', { layerOrder: 7, visible: false });
setTarget(judge);
judge.costumes = [
  costume('PERFECT', 'judge_perfect.png'),
  costume('GOOD', 'judge_good.png'),
  costume('MISS', 'judge_miss.png'),
];
addLocal(judge, 'last', 0);
addLocal(judge, 'until', 0);

script(whenFlag(0, 0), [
  hide(),
  setLocal('last', 0),
  setLocal('until', 0),
  forever([
    ifElse(andOp(eq(VIN('screen'), 2), notOp(eq(VIN('judge_text'), ''))), [
      ifThen(notOp(eq(VIN('judge_seq'), LV('last'))), [
        setLocal('last', VIN('judge_seq')),
        setLocal('until', add(timer(), 0.35)),
        costumeDyn(VIN('judge_text'), 'PERFECT'),
        gotoXY(0, -138),
        setSize(50),
        setEffect('GHOST', 0),
        show(),
      ]),
      ifThen(gt(timer(), LV('until')), [hide()]),
    ], [
      hide(),
      setLocal('last', VIN('judge_seq')),
    ]),
  ]),
]);

// ================================================================ RANK
const rank = newTarget('Rank', { layerOrder: 8, visible: false });
setTarget(rank);
rank.costumes = [
  costume('S', 'rank_S.png'), costume('A', 'rank_A.png'),
  costume('B', 'rank_B.png'), costume('C', 'rank_C.png'),
  costume('D', 'rank_D.png'),
];
script(whenFlag(0, 0), [
  hide(),
  forever([
    ifElse(eq(VIN('screen'), 3), [
      costumeDyn(VIN('rank'), 'D'),
      gotoXY(-120, 50),
      setSize(100),
      show(),
    ], [hide()]),
  ]),
]);

// ================================================================ MENU
const menu = newTarget('Menu', { layerOrder: 9, visible: false });
setTarget(menu);
menu.costumes = [costume('title', 'menu_title.png'), costume('select', 'menu_select.png')];
script(whenFlag(0, 0), [
  gotoXY(0, 0),
  setSize(100),
  forever([
    ifElse(eq(VIN('screen'), 0), [
      costumeStatic('title'),
      show(),
    ], [
      ifElse(eq(VIN('screen'), 1), [
        costumeStatic('select'),
        show(),
      ], [hide()]),
    ]),
  ]),
]);

// ================================================================ RESULT PANEL
const resultPanel = newTarget('Result', { layerOrder: 5, visible: false });
setTarget(resultPanel);
resultPanel.costumes = [costume('panel', 'result_panel.png')];
script(whenFlag(0, 0), [
  hide(),
  gotoXY(0, 0),
  setSize(100),
  forever([ifElse(eq(VIN('screen'), 3), [show()], [hide()])]),
]);

// ================================================================ INPUT (click catcher)
const input = newTarget('Input', { layerOrder: 11, visible: false });
setTarget(input);
input.costumes = [costume('click', 'click.png')];
script(whenFlag(0, 0), [
  gotoXY(0, 0),
  setSize(100),
  show(),
  goFront(),
  forever([ifElse(eq(VIN('screen'), 2), [hide()], [show()])]),
]);
script(whenClicked(0, 200), [
  ifElse(eq(VIN('screen'), 0), [
    setVar('screen', 1),
  ], [
    ifElse(eq(VIN('screen'), 1), [
      broadcast('startcf'),
    ], [
      ifThen(andOp(eq(VIN('screen'), 3), eq(VIN('result_ready'), 1)), [
        broadcast('to_select'),
      ]),
    ]),
  ]),
]);

// ================================================================ ASSEMBLE
const targets = [stage, track, glow, note, hud, resultPanel, text, judge, rank, menu, conductor, input];

function cleanTarget(t) {
  const o = {
    isStage: t.isStage,
    name: t.name,
    variables: t.variables,
    lists: t.lists,
    broadcasts: t.broadcasts,
    blocks: t.blocks,
    comments: t.comments,
    currentCostume: t.currentCostume,
    costumes: t.costumes,
    sounds: t.sounds,
    volume: t.volume,
    layerOrder: t.layerOrder,
  };
  if (t.isStage) {
    o.tempo = t.tempo;
    o.videoTransparency = t.videoTransparency;
    o.videoState = t.videoState;
    o.textToSpeechLanguage = t.textToSpeechLanguage;
  } else {
    o.visible = t.visible;
    o.x = t.x;
    o.y = t.y;
    o.size = t.size;
    o.direction = t.direction;
    o.draggable = t.draggable;
    o.rotationStyle = t.rotationStyle;
  }
  return o;
}

const project = {
  targets: targets.map(cleanTarget),
  monitors: [],
  extensions: [],
  meta: {
    semver: '3.0.0',
    vm: '0.2.0',
    agent: '',
    platform: { name: 'TurboWarp', url: 'https://turbowarp.org/' },
  },
};

// write project + referenced assets under md5 names
const sb3Dir = path.join(OUT, 'sb3');
fs.rmSync(sb3Dir, { recursive: true, force: true });
fs.mkdirSync(sb3Dir, { recursive: true });
fs.writeFileSync(path.join(sb3Dir, 'project.json'), JSON.stringify(project));

// build a source map from the asset cache (filename -> md5ext)
const fileToMd5 = {};
for (const [file, a] of Object.entries(assetCache)) fileToMd5[`${a.id}.${a.ext}`] = file;
let copied = 0;
for (const t of targets) {
  for (const c of [...t.costumes, ...t.sounds]) {
    const src = fileToMd5[c.md5ext];
    if (!src) throw new Error('missing source for ' + c.md5ext);
    const dst = path.join(sb3Dir, c.md5ext);
    if (!fs.existsSync(dst)) {
      fs.copyFileSync(path.join(ASSETS, src), dst);
      copied++;
    }
  }
}

// zip it into an sb3
const { spawnSync } = require('child_process');
const base = path.join(OUT, 'LUMEN_REFRACT');
const py = spawnSync('python', [
  '-c',
  'import shutil,sys; shutil.make_archive(sys.argv[2], "zip", sys.argv[1])',
  sb3Dir, base,
], { encoding: 'utf8' });
if (py.status !== 0) {
  console.error(py.stdout, py.stderr);
  throw new Error('zip failed');
}
fs.rmSync(base + '.sb3', { force: true });
fs.renameSync(base + '.zip', base + '.sb3');

console.log('cells', CELLS.length, 'notes', N_NOTE, 'lead0', LEAD0, 'click', CLICK);
console.log('targets', targets.length, 'assets copied', copied);
console.log('wrote', path.join(OUT, 'LUMEN_REFRACT.sb3'), fs.statSync(base + '.sb3').size, 'bytes');


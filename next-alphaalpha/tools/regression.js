/*
 * Headless regression harness for Scratch 3 rhythm-game projects.
 *
 * Runs a project under scratch-vm with a deterministic clock (no wall-clock
 * waiting), records gameplay statistics and screen-state transitions, and
 * prints a single JSON object so two builds can be diffed mechanically.
 *
 * Usage:
 *   node regression.js <project.sb3> <logic|auto|ui|clicks> [out.json]
 *
 * Modes:
 *   logic  - no input, natural chart end (MISS baseline)
 *   auto   - deterministic D/F/J/K key stream (judging baseline)
 *   ui     - full click flow: title -> select -> play -> result -> select -> play
 *   clicks - real artwork hit regions (BACK / PLAY pills) + full chart
 */
const fs = require('fs');
const path = require('path');

let VM;
for (const p of [
  'scratch-vm',
  path.join(__dirname, '..', '..', '_d', 'node_modules', 'scratch-vm')
]) {
  try { VM = require(p); break; } catch (e) { /* try next */ }
}
if (!VM) { console.error('scratch-vm not found'); process.exit(2); }

const FILE = process.argv[2];
const MODE = process.argv[3] || 'logic';
const OUT = process.argv[4];

const ALIAS = {
  play: ['go_play', 'startcf'],
  result: ['go_result', 'show_result'],
  select: ['go_select', 'start_game']
};

const vm = new VM();
const warnings = [];
const origWarn = console.warn, origError = console.error;
console.warn = (...a) => { const s = a.join(' '); if (!/No storage module/.test(s)) warnings.push(s); };
console.error = (...a) => { warnings.push(a.join(' ')); };

(async () => {
  const buf = fs.readFileSync(FILE);
  await vm.loadProject(buf);
  const rt = vm.runtime;
  const stage = rt.getTargetForStage();
  rt.currentStepTime = 1000 / 30;                 // deterministic 30 fps
  for (const k of ['sound_stopallsounds', 'sound_play', 'sound_playuntildone', 'sound_setvolumeto']) {
    rt._primitives[k] = () => {};
  }
  let sim = Date.now();
  rt.currentMSecs = sim;
  rt.updateCurrentMSecs = () => { sim += rt.currentStepTime; rt.currentMSecs = sim; };

  // Discover the broadcast names actually used by this build.
  const bc = {};
  for (const t of rt.targets.filter(t => t.isOriginal)) {
    for (const v of Object.values(t.variables)) if (v.type === 'broadcast_msg') bc[v.name] = v.id;
  }
  const pick = key => ALIAS[key].find(n => n in bc) || ALIAS[key][0];
  const B = { play: pick('play'), result: pick('result'), select: pick('select') };

  const V = n => { const v = stage.lookupVariableByNameAndType(n, ''); return v ? v.value : null; };
  const L = names => {
    for (const n of names) {
      const v = stage.lookupVariableByNameAndType(n, 'list');
      if (v) return v.value;
    }
    return null;
  };
  const clones = () => rt.targets.filter(t => !t.isOriginal).length;
  const noteClones = () => rt.targets.filter(t => !t.isOriginal && t.sprite &&
    /^(Note|角色2|note)/.test(t.sprite.name)).length;
  const backdrop = () => stage.currentCostume;

  const fired = [];
  const origStartHats = rt.startHats.bind(rt);
  rt.startHats = function (...a) {
    if (a[0] === 'event_whenbroadcastreceived' && a[1] && a[1].BROADCAST_OPTION) {
      fired.push(a[1].BROADCAST_OPTION);
    }
    return origStartHats(...a);
  };

  let frame = 0;
  const step = n => { for (let i = 0; i < n; i++) { rt._step(); frame++; } };
  const click = (x, y, down) => vm.postIOData('mouse', {
    isDown: down, x, y, canvasWidth: 480, canvasHeight: 360
  });
  const tap = (x, y) => { click(x, y, true); step(2); click(x, y, false); step(2); };
  const press = (k, down) => vm.postIOData('keyboard', { key: k, isDown: down });

  const out = { file: path.basename(FILE), mode: MODE, broadcasts: B };
  const snap = tag => ({
    tag, frame, backdrop: backdrop(), phase: V('state.phase'),
    hud_on: V('hud_on'), score: V('score'), combo: V('combo'),
    acc: V('acc'), p: V('perfect'), g: V('good'), m: V('miss'),
    clones: clones(), noteClones: noteClones()
  });
  const snapshots = [];

  vm.greenFlag();
  step(3);
  snapshots.push(snap('boot'));

  if (MODE === 'ui') {
    // Full real-input flow: title -> select -> play -> result -> select -> play.
    tap(240, 180);
    step(10);
    snapshots.push(snap('after_title_click'));
    tap(240, 180);                       // song card is centred
    step(10);
    snapshots.push(snap('after_card_click'));
  } else if (MODE === 'clicks') {
    // Verify the click router against the actual artwork hit regions.
    tap(240, 180);                       // title  -> select
    step(10);
    snapshots.push(snap('title_to_select'));
    tap(60, 318);                        // BACK pill -> title
    step(10);
    snapshots.push(snap('back_button'));
    tap(240, 180);                       // title  -> select
    step(10);
    snapshots.push(snap('select_again'));
    tap(268, 311);                       // PLAY pill -> play
    step(10);
    snapshots.push(snap('play_button'));
  } else {
    origStartHats('event_whenbroadcastreceived', { BROADCAST_OPTION: B.play });
    step(4);
    snapshots.push(snap('play_start'));
  }

  const keys = ['d', 'f', 'j', 'k'];
  let endFrame = -1, resultFrame = -1, maxCombo = 0, notePeak = 0;
  for (let i = 0; i < 12000; i++) {
    if (MODE === 'auto') {
      // Toggle all four lanes every other frame: a deterministic, reproducible
      // key stream that exercises both PERFECT/GOOD judging and MISS handling.
      const down = frame % 2 === 0;
      for (const k of keys) press(k, down);
    }
    step(1);
    const c = V('combo'); if (typeof c === 'number' && c > maxCombo) maxCombo = c;
    const nc = noteClones(); if (nc > notePeak) notePeak = nc;
    if (resultFrame < 0 && fired.includes(B.result)) { resultFrame = frame; break; }
  }
  endFrame = resultFrame;
  snapshots.push(snap('at_result'));
  step(220);
  snapshots.push(snap('result_settled'));

  if (MODE === 'ui') {
    tap(240, 180);
    step(30);
    snapshots.push(snap('after_result_click'));
    tap(240, 180);
    step(30);
    snapshots.push(snap('second_play'));
    step(90);
    snapshots.push(snap('second_play_later'));
  }

  const cells = L(['chart.cells', 'cf-note_data']);
  out.summary = {
    endFrame, endSeconds: +(endFrame / 30).toFixed(3),
    cells: cells ? cells.length : null,
    maxCombo, notePeak,
    score: V('score'), acc: V('acc'),
    perfect: V('perfect'), good: V('good'), miss: V('miss'), bad: V('bad'),
    hud_on: V('hud_on'), backdrop: backdrop(),
    resultClones: clones(), fired: [...new Set(fired)],
    runtimeWarnings: [...new Set(warnings)].slice(0, 20)
  };
  out.snapshots = snapshots;
  console.warn = origWarn; console.error = origError;
  origWarn(JSON.stringify(out, null, 2));
  if (OUT) fs.writeFileSync(OUT, JSON.stringify(out, null, 2));
  process.exit(0);
})().catch(e => {
  console.warn = origWarn; console.error = origError;
  origError('FATAL ' + (e && e.stack || e));
  process.exit(1);
});

'use strict';
const fs = require('fs');
const path = require('path');
const VM = require('C:/Users/Administrator/AppData/Local/Temp/opencode/vmtest/node_modules/scratch-vm');

const SB3 = path.resolve(__dirname, '..', 'build', 'LUMEN_REFRACT.sb3');
const FRAME = 1000 / 60;
const KEYS = { 1: 'd', 2: 'f', 3: 'j', 4: 'k' };

function findVar(target, name, type) {
  for (const v of Object.values(target.variables)) {
    if (v.name === name && v.type === type) return v;
  }
  return null;
}
const sv = (vm, name) => {
  const v = findVar(vm.runtime.getTargetForStage(), name, '');
  return v ? v.value : undefined;
};
const sl = (vm, name) => {
  const v = findVar(vm.runtime.getTargetForStage(), name, 'list');
  return v ? v.value : undefined;
};

async function main() {
  const vm = new VM();
  await vm.loadProject(fs.readFileSync(SB3));
  vm.runtime.currentStepTime = FRAME;
  vm.greenFlag();
  // deterministic clock: advance the project timer by exactly one frame per step
  vm.runtime.currentMSecs = 0;
  vm.runtime.updateCurrentMSecs = function () { this.currentMSecs += this.currentStepTime; };
  vm.runtime.ioDevices.clock.resetProjectTimer();
  const step = () => vm.runtime._step();

  for (let i = 0; i < 10; i++) step();
  vm.runtime.startHats('event_whenthisspriteclicked'); // title -> select
  for (let i = 0; i < 2; i++) step();
  vm.runtime.startHats('event_whenthisspriteclicked'); // select -> game
  for (let i = 0; i < 2; i++) step();

  const kb = vm.runtime.ioDevices.keyboard;
  const down = { d: false, f: false, j: false, k: false };
  const setKey = (k, v) => {
    if (down[k] === v) return;
    down[k] = v;
    kb.postData({ key: k, isDown: v });
  };

  let maxClones = 0;
  let frames = 0;
  let lastPrint = 0;
  const maxFrames = 60 * 145;
  while (frames < maxFrames && Number(sv(vm, 'screen')) !== 3) {
    const want = { 1: false, 2: false, 3: false, 4: false };
    const notes = vm.runtime.targets.filter((t) => t.sprite.name === 'Note' && !t.isOriginal);
    if (notes.length > maxClones) maxClones = notes.length;
    for (const n of notes) {
      const j = findVar(n, 'judged', '');
      const y = findVar(n, 'note_y', '');
      const lane = findVar(n, 'lane', '');
      if (!j || !y || !lane) continue;
      if (Number(j.value) === 0 && Math.abs(Number(y.value) + 92) <= 22) {
        want[Number(lane.value)] = true;
      }
    }
    for (const lane of [1, 2, 3, 4]) setKey(KEYS[lane], want[lane]);
    step();
    frames++;
    if (frames - lastPrint >= 60 * 20) {
      lastPrint = frames;
      console.log(`t=${(frames / 60).toFixed(0)}s screen=${sv(vm, 'screen')} head=${sv(vm, 'spawn_head')} chart_start=${Number(sv(vm, 'chart_start')).toFixed(2)} timer=${Number(vm.runtime.ioDevices.clock.projectTimer()).toFixed(2)} score=${sv(vm, 'score')} P=${sv(vm, 'perfect')} G=${sv(vm, 'good')} M=${sv(vm, 'miss')} combo=${sv(vm, 'combo')} notes=${notes.length}`);
    }
  }
  for (const k of Object.keys(down)) setKey(k, false);
  console.log('--- game ended ---');
  console.log('frames', frames, 'sim seconds', (frames / 60).toFixed(2), 'maxClones', maxClones);
  console.log('spawn_head', sv(vm, 'spawn_head'), 'note_count', sv(vm, 'note_count'), 'chart_end', sv(vm, 'chart_end'), 'timer', vm.runtime.ioDevices.clock.projectTimer());
  console.log('screen', sv(vm, 'screen'), 'score', sv(vm, 'score'), 'perfect', sv(vm, 'perfect'), 'good', sv(vm, 'good'), 'miss', sv(vm, 'miss'));
  console.log('max_combo', sv(vm, 'max_combo'), 'acc', sv(vm, 'acc'), 'rank', sv(vm, 'rank'), 'note_count', sv(vm, 'note_count'));

  // let result settle
  for (let i = 0; i < 100; i++) step();
  console.log('result_ready', sv(vm, 'result_ready'));
  const chars = sl(vm, 'tx_char');
  const show = sl(vm, 'tx_show');
  const xs = sl(vm, 'tx_x');
  const ys = sl(vm, 'tx_y');
  const sizes = sl(vm, 'tx_size');
  console.log('result score slots', chars.slice(0, 6).join(''), show.slice(0, 6).join(''), xs.slice(0, 6).map((x) => Number(x).toFixed(1)).join(','));
  console.log('result acc slots', chars.slice(10, 17).join(''));
  console.log('result perfect slots', chars.slice(17, 21).join(''));
  console.log('result good slots', chars.slice(21, 25).join(''));
  console.log('result miss slots', chars.slice(25, 29).join(''));
  console.log('result maxcombo slots', chars.slice(29, 33).join(''));
  console.log('ys', ys.slice(0, 33).map((y) => Number(y).toFixed(0)).join(','));

  // click -> select
  vm.runtime.startHats('event_whenthisspriteclicked');
  for (let i = 0; i < 3; i++) step();
  console.log('after result click: screen', sv(vm, 'screen'));
  vm.stopAll();
}

main().then(() => process.exit(0)).catch((e) => { console.error(e); process.exit(1); });

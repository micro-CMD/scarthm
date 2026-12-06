'use strict';
const fs = require('fs');
const path = require('path');
const VM = require('C:/Users/Administrator/AppData/Local/Temp/opencode/vmtest/node_modules/scratch-vm');

const SB3 = path.resolve(__dirname, '..', 'build', 'LUMEN_REFRACT.sb3');
const FRAME = 1000 / 60;

function listOf(target, name) {
  for (const v of Object.values(target.variables)) {
    if (v.name === name && v.type === 'list') return v;
  }
  return null;
}
function varOf(target, name) {
  for (const v of Object.values(target.variables)) {
    if (v.name === name && v.type === '') return v;
  }
  return null;
}
function stageVar(vm, name) {
  const s = vm.runtime.getTargetForStage();
  const v = varOf(s, name);
  return v ? v.value : undefined;
}

async function main() {
  const vm = new VM();
  vm.setTurboMode(false);
  const buf = fs.readFileSync(SB3);
  await vm.loadProject(buf);
  vm.runtime.currentStepTime = FRAME;

  const targets = vm.runtime.targets.filter((t) => t.isOriginal);
  console.log('targets:', targets.map((t) => `${t.getName()}@${t.layerOrder}`).join(', '));

  const stage = vm.runtime.getTargetForStage();
  for (const n of ['cf-note_data', 'note_time', 'note_lane', 'tx_char', 'tx_show', 'spawn_queue']) {
    const l = listOf(stage, n);
    console.log('list', n, l ? l.value.length : 'MISSING');
  }
  console.log('note_time[0..3]', listOf(stage, 'note_time').value.slice(0, 4));
  console.log('note_lane[0..3]', listOf(stage, 'note_lane').value.slice(0, 4));
  console.log('cf-note_data[0..10]', listOf(stage, 'cf-note_data').value.slice(0, 11));

  vm.greenFlag();
  const step = () => vm.runtime._step();
  const frames = (n) => { for (let i = 0; i < n; i++) step(); };

  frames(10);
  console.log('after flag: screen', stageVar(vm, 'screen'), 'notes', countClones(vm, 'Note'), 'text', countClones(vm, 'Text'));

  // click title -> select
  vm.runtime.startHats('event_whenthisspriteclicked');
  frames(3);
  console.log('click1: screen', stageVar(vm, 'screen'));

  // click select -> game
  vm.runtime.startHats('event_whenthisspriteclicked');
  frames(3);
  console.log('click2: screen', stageVar(vm, 'screen'), 'chart_start', stageVar(vm, 'chart_start'));

  // run 1 second
  frames(60);
  console.log('t=1s: spawn_head', stageVar(vm, 'spawn_head'), 'notes', countClones(vm, 'Note'), 'music', stageVar(vm, 'music_started'));

  // run 3 more seconds, no input -> some misses
  frames(180);
  console.log('t=4s: score', stageVar(vm, 'score'), 'perfect', stageVar(vm, 'perfect'), 'miss', stageVar(vm, 'miss'), 'combo', stageVar(vm, 'combo'));

  // dump a few note positions
  const notes = vm.runtime.targets.filter((t) => t.sprite.name === 'Note' && !t.isOriginal);
  console.log('note clones', notes.length);
  for (const n of notes.slice(0, 4)) {
    const y = varOf(n, 'note_y');
    const lane = varOf(n, 'lane');
    console.log('  lane', lane && lane.value, 'y', y && y.value);
  }

  console.log('tx_show nonzero', listOf(stage, 'tx_show').value.filter((x) => Number(x) === 1).length);
  console.log('score text', listOf(stage, 'tx_char').value.slice(0, 6).join(''));

  vm.stopAll();
}

function countClones(vm, name) {
  return vm.runtime.targets.filter((t) => t.sprite.name === name && !t.isOriginal).length;
}

main().then(() => process.exit(0)).catch((e) => { console.error(e); process.exit(1); });

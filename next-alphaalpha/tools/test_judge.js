'use strict';
const fs = require('fs');
const path = require('path');
const VM = require('C:/Users/Administrator/AppData/Local/Temp/opencode/vmtest/node_modules/scratch-vm');
const SB3 = path.resolve(__dirname, '..', 'build', 'LUMEN_REFRACT.sb3');
const FRAME = 1000 / 60;
function fv(t, n, ty) { for (const v of Object.values(t.variables)) if (v.name === n && v.type === ty) return v; return null; }
const sv = (vm, n) => { const v = fv(vm.runtime.getTargetForStage(), n, ''); return v && v.value; };
const sl = (vm, n) => { const v = fv(vm.runtime.getTargetForStage(), n, 'list'); return v && v.value; };
function costumeName(t) { const c = t.getCostumes()[t.currentCostume]; return c ? c.name : '?'; }
const clones = (vm, name) => vm.runtime.targets.filter((t) => t.sprite.name === name && !t.isOriginal);

async function main() {
  const vm = new VM();
  await vm.loadProject(fs.readFileSync(SB3));
  vm.runtime.currentStepTime = FRAME;
  vm.greenFlag();
  vm.runtime.currentMSecs = 0;
  vm.runtime.updateCurrentMSecs = function () { this.currentMSecs += this.currentStepTime; };
  vm.runtime.ioDevices.clock.resetProjectTimer();
  const step = () => vm.runtime._step();
  const frames = (n) => { for (let i = 0; i < n; i++) step(); };
  frames(5);
  vm.runtime.startHats('event_whenthisspriteclicked');
  frames(2);
  vm.runtime.startHats('event_whenthisspriteclicked');
  frames(2);

  const kb = vm.runtime.ioDevices.keyboard;
  const glow = () => clones(vm, 'LaneGlow');
  const judge = () => vm.runtime.targets.find((t) => t.sprite.name === 'Judge' && t.isOriginal);
  const note = () => clones(vm, 'Note');

  // find a lane-1 note near the judge line
  let found = null;
  for (let i = 0; i < 60 * 20 && !found; i++) {
    step();
    for (const n of note()) {
      const lane = fv(n, 'lane', ''), y = fv(n, 'note_y', ''), j = fv(n, 'judged', '');
      if (lane && y && j && Number(lane.value) === 1 && Number(j.value) === 0 && Math.abs(Number(y.value) + 92) <= 22) {
        found = { y: Number(y.value), frame: i };
        break;
      }
    }
  }
  console.log('found lane1 note', found);
  const glowsBefore = glow().map((g) => ({ lane: fv(g, 'lane', '').value, visible: g.visible, y: g.y }));
  console.log('glow before', JSON.stringify(glowsBefore));
  console.log('judge before', costumeName(judge()), judge().visible);

  kb.postData({ key: 'd', isDown: true });
  step();
  console.log('hold_state', JSON.stringify(sl(vm, 'hold_state')));
  console.log('press_seq', JSON.stringify(sl(vm, 'press_seq')));
  console.log('glow after press', JSON.stringify(glow().map((g) => ({ lane: fv(g, 'lane', '').value, visible: g.visible, y: g.y }))));
  console.log('judge after press', costumeName(judge()), judge().visible, judge().size);
  console.log('perfect', sv(vm, 'perfect'), 'score', sv(vm, 'score'), 'combo', sv(vm, 'combo'));

  // let the judge fade for a few frames
  frames(4);
  console.log('judge mid-fade ghost?', costumeName(judge()), judge().visible);

  kb.postData({ key: 'd', isDown: false });
  step();
  console.log('hold_state release', JSON.stringify(sl(vm, 'hold_state')));
  console.log('glow after release', JSON.stringify(glow().map((g) => ({ lane: fv(g, 'lane', '').value, visible: g.visible }))));

  frames(12);
  console.log('judge after fade', costumeName(judge()), judge().visible);
  vm.stopAll();
}
main().then(() => process.exit(0)).catch((e) => { console.error(e); process.exit(1); });

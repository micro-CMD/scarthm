'use strict';
const fs = require('fs');
const path = require('path');
const VM = require('C:/Users/Administrator/AppData/Local/Temp/opencode/vmtest/node_modules/scratch-vm');
const SB3 = path.resolve(__dirname, '..', 'build', 'LUMEN_REFRACT.sb3');
function fv(t, n, ty) { for (const v of Object.values(t.variables)) if (v.name === n && v.type === ty) return v; return null; }
const sv = (vm, n) => { const v = fv(vm.runtime.getTargetForStage(), n, ''); return v && v.value; };
const jt = (vm) => { const t = vm.runtime.targets.find((x) => x.sprite.name === 'Judge' && x.isOriginal); return { vis: t.visible, cos: t.getCostumes()[t.currentCostume].name, last: fv(t, 'last', '') && fv(t, 'last', '').value, until: fv(t, 'until', '') && fv(t, 'until', '').value }; };
(async () => {
  const vm = new VM();
  await vm.loadProject(fs.readFileSync(SB3));
  vm.runtime.currentStepTime = 1000 / 60;
  vm.greenFlag();
  vm.runtime.currentMSecs = 0;
  vm.runtime.updateCurrentMSecs = function () { this.currentMSecs += this.currentStepTime; };
  vm.runtime.ioDevices.clock.resetProjectTimer();
  const step = () => vm.runtime._step();
  for (let i = 0; i < 5; i++) step();
  console.log('menu', jt(vm), 'text', JSON.stringify(sv(vm, 'judge_text')), 'seq', sv(vm, 'judge_seq'));
  vm.runtime.startHats('event_whenthisspriteclicked');
  for (let i = 0; i < 2; i++) step();
  console.log('select', jt(vm), 'text', JSON.stringify(sv(vm, 'judge_text')), 'seq', sv(vm, 'judge_seq'));
  vm.runtime.startHats('event_whenthisspriteclicked');
  for (let i = 0; i < 2; i++) step();
  console.log('game start', jt(vm), 'text', JSON.stringify(sv(vm, 'judge_text')), 'seq', sv(vm, 'judge_seq'));
  for (let f = 0; f < 220; f++) {
    step();
    if (f % 20 === 0) console.log('f' + f, 'screen', sv(vm, 'screen'), 'text', JSON.stringify(sv(vm, 'judge_text')), 'seq', sv(vm, 'judge_seq'), 'miss', sv(vm, 'miss'), jt(vm));
  }
  process.exit(0);
})();

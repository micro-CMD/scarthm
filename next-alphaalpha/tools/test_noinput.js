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
  console.log('screen', sv(vm, 'screen'));
  let n = 0;
  while (Number(sv(vm, 'screen')) !== 3 && n < 60 * 160) { step(); n++; }
  console.log('frames', n, 'screen', sv(vm, 'screen'));
  console.log('score', sv(vm, 'score'), 'perfect', sv(vm, 'perfect'), 'good', sv(vm, 'good'), 'miss', sv(vm, 'miss'), 'max_combo', sv(vm, 'max_combo'));
  console.log('acc', sv(vm, 'acc'), 'rank', sv(vm, 'rank'), 'note_count', sv(vm, 'note_count'));
  frames(100);
  console.log('result_ready', sv(vm, 'result_ready'));
  const chars = sl(vm, 'tx_char'), show = sl(vm, 'tx_show');
  console.log('score text', chars.slice(0, 6).join(''), show.slice(0, 6).join(''));
  console.log('acc text', chars.slice(10, 17).join(''));
  console.log('perfect text', chars.slice(17, 21).join(''));
  console.log('good text', chars.slice(21, 25).join(''));
  console.log('miss text', chars.slice(25, 29).join(''));
  console.log('maxcombo text', chars.slice(29, 33).join(''));
  const rank = vm.runtime.targets.find((t) => t.sprite.name === 'Rank' && t.isOriginal);
  console.log('rank costume', costumeName(rank), 'visible', rank.visible, 'pos', rank.x, rank.y);
  const input = vm.runtime.targets.find((t) => t.sprite.name === 'Input' && t.isOriginal);
  console.log('input visible', input.visible);
  vm.runtime.startHats('event_whenthisspriteclicked');
  frames(3);
  console.log('after click screen', sv(vm, 'screen'));
  vm.stopAll();
}
main().then(() => process.exit(0)).catch((e) => { console.error(e); process.exit(1); });

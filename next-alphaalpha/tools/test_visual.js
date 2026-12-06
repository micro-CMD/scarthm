'use strict';
const fs = require('fs');
const path = require('path');
const VM = require('C:/Users/Administrator/AppData/Local/Temp/opencode/vmtest/node_modules/scratch-vm');
const SB3 = path.resolve(__dirname, '..', 'build', 'LUMEN_REFRACT.sb3');
const FRAME = 1000 / 60;
function fv(t, n, ty) { for (const v of Object.values(t.variables)) if (v.name === n && v.type === ty) return v; return null; }
const sv = (vm, n) => { const v = fv(vm.runtime.getTargetForStage(), n, ''); return v && v.value; };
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
  console.log('screen', sv(vm, 'screen'), 'menu costume', costumeName(vm.runtime.targets.find((t) => t.sprite.name === 'Menu' && t.isOriginal)));
  console.log('laneglow clones', vm.runtime.targets.filter((t) => t.sprite.name === 'LaneGlow' && !t.isOriginal).length);
  console.log('text clones', vm.runtime.targets.filter((t) => t.sprite.name === 'Text' && !t.isOriginal).length);
  vm.runtime.startHats('event_whenthisspriteclicked');
  frames(2);
  console.log('screen', sv(vm, 'screen'), 'menu costume', costumeName(vm.runtime.targets.find((t) => t.sprite.name === 'Menu' && t.isOriginal)));
  vm.runtime.startHats('event_whenthisspriteclicked');
  frames(2);
  console.log('screen', sv(vm, 'screen'), 'backdrop', costumeName(vm.runtime.getTargetForStage()));
  // run 4s
  frames(240);
  const notes = vm.runtime.targets.filter((t) => t.sprite.name === 'Note' && !t.isOriginal);
  console.log('note costumes', notes.slice(0, 8).map(costumeName).join(','));
  console.log('note sizes', notes.slice(0, 8).map((n) => n.size.toFixed(0)).join(','));
  const texts = vm.runtime.targets.filter((t) => t.sprite.name === 'Text' && !t.isOriginal);
  console.log('text costumes', texts.map(costumeName).join(''));
  console.log('text sizes', texts.slice(0, 12).map((t) => t.size.toFixed(0)).join(','));
  console.log('hud visible', vm.runtime.targets.find((t) => t.sprite.name === 'HUD' && t.isOriginal).visible);
  console.log('track visible', vm.runtime.targets.find((t) => t.sprite.name === 'Track' && t.isOriginal).visible);
  console.log('input visible', vm.runtime.targets.find((t) => t.sprite.name === 'Input' && t.isOriginal).visible);
  // judge check: press d at the right moment for the next lane-1 note
  // just run to result with autoplay quickly (reuse simple logic)
  const KEYS = { 1: 'd', 2: 'f', 3: 'j', 4: 'k' };
  const kb = vm.runtime.ioDevices.keyboard;
  const down = { d: false, f: false, j: false, k: false };
  const setKey = (k, v) => { if (down[k] !== v) { down[k] = v; kb.postData({ key: k, isDown: v }); } };
  for (let i = 0; i < 60 * 140 && Number(sv(vm, 'screen')) !== 3; i++) {
    const want = { 1: false, 2: false, 3: false, 4: false };
    for (const n of vm.runtime.targets.filter((t) => t.sprite.name === 'Note' && !t.isOriginal)) {
      const j = fv(n, 'judged', ''), y = fv(n, 'note_y', ''), l = fv(n, 'lane', '');
      if (j && y && l && Number(j.value) === 0 && Math.abs(Number(y.value) + 92) <= 22) want[Number(l.value)] = true;
    }
    for (const l of [1, 2, 3, 4]) setKey(KEYS[l], want[l]);
    step();
  }
  frames(100);
  const rank = vm.runtime.targets.find((t) => t.sprite.name === 'Rank' && t.isOriginal);
  console.log('result screen', sv(vm, 'screen'), 'rank costume', costumeName(rank), 'rank visible', rank.visible, 'pos', rank.x, rank.y, 'size', rank.size);
  console.log('result panel visible', vm.runtime.targets.find((t) => t.sprite.name === 'Result' && t.isOriginal).visible);
  console.log('input visible', vm.runtime.targets.find((t) => t.sprite.name === 'Input' && t.isOriginal).visible);
  vm.stopAll();
}
main().then(() => process.exit(0)).catch((e) => { console.error(e); process.exit(1); });

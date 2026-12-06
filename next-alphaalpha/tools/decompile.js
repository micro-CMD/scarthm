// Decompile Scratch 3 project.json scripts into readable pseudo-code.
const fs = require('fs');

const j = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const only = process.argv[3];
let CURT = null;

function findBlock(id) {
  return CURT && CURT.blocks ? CURT.blocks[id] : null;
}

function inputVal(inp, indent) {
  if (!inp) return '?';
  const [type, val] = inp;
  if (type === 1 || type === 2) return blockVal(val, indent);
  if (type === 3) {
    if (typeof val === 'string') return blockVal(val, indent);
    const code = val[0];
    if (typeof code === 'string') return blockVal(code, indent);
    if (code === 4 || code === 5 || code === 6 || code === 7 || code === 8) return JSON.stringify(val[1]);
    if (code === 9) return 'color(' + val[1] + ')';
    if (code === 10) return 'str(' + JSON.stringify(val[1]) + ')';
    if (code === 11) return 'broadcast(' + JSON.stringify(val[1]) + ')';
    if (code === 12) return 'var(' + JSON.stringify(val[1]) + ')';
    if (code === 13) return 'list(' + JSON.stringify(val[1]) + ')';
    return JSON.stringify(val);
  }
  return JSON.stringify(inp);
}

function blockVal(b, indent) {
  if (typeof b === 'string') {
    const found = findBlock(b);
    if (found) return renderBlock(found, indent);
    return JSON.stringify(b);
  }
  if (typeof b !== 'object' || b === null) return JSON.stringify(b);
  if (!b.opcode) return JSON.stringify(b);
  return renderBlock(b, indent);
}

function fieldStr(f) {
  if (!f) return '?';
  return f.value !== undefined ? f.value : f[0];
}

function renderBlock(b, indent) {
  const op = b.opcode;
  const f = b.fields || {};
  const inp = b.inputs || {};
  const v = (name) => inputVal(inp[name], indent);
  const fd = (name) => fieldStr(f[name]);
  switch (op) {
    case 'event_whenflagclicked': return 'when green flag clicked';
    case 'event_whenbroadcastreceived': return 'when I receive ' + fd('BROADCAST_OPTION');
    case 'event_broadcast': return 'broadcast ' + v('BROADCAST_INPUT');
    case 'event_broadcastandwait': return 'broadcast and wait ' + v('BROADCAST_INPUT');
    case 'event_whenthisspriteclicked': return 'when this sprite clicked';
    case 'event_whenkeypressed': return 'when key ' + fd('KEY_OPTION') + ' pressed';
    case 'event_whenstageclicked': return 'when stage clicked';
    case 'event_whenclonecreated': return 'when I start as a clone';
    case 'control_wait': return 'wait ' + v('DURATION') + ' secs';
    case 'control_repeat': return 'repeat ' + v('TIMES') + ' {\n' + renderSub(inp.SUBSTACK, indent + 1) + '  '.repeat(indent) + '}';
    case 'control_forever': return 'forever {\n' + renderSub(inp.SUBSTACK, indent + 1) + '  '.repeat(indent) + '}';
    case 'control_if': return 'if ' + v('CONDITION') + ' {\n' + renderSub(inp.SUBSTACK, indent + 1) + '  '.repeat(indent) + '}';
    case 'control_if_else': return 'if ' + v('CONDITION') + ' {\n' + renderSub(inp.SUBSTACK, indent + 1) + '  '.repeat(indent) + '} else {\n' + renderSub(inp.SUBSTACK2, indent + 1) + '  '.repeat(indent) + '}';
    case 'control_repeat_until': return 'repeat until ' + v('CONDITION') + ' {\n' + renderSub(inp.SUBSTACK, indent + 1) + '  '.repeat(indent) + '}';
    case 'control_wait_until': return 'wait until ' + v('CONDITION');
    case 'control_stop': return 'stop ' + fd('STOP_OPTION');
    case 'control_start_as_clone': return 'when I start as a clone';
    case 'control_create_clone_of': return 'create clone of ' + (inp.CLONE_OPTION ? v('CLONE_OPTION') : fd('CLONE_OPTION'));
    case 'control_delete_this_clone': return 'delete this clone';
    case 'data_variable': return 'var(' + fd('VARIABLE') + ')';
    case 'data_listcontents': return 'list(' + fd('LIST') + ')';
    case 'data_setvariableto': return 'set ' + fd('VARIABLE') + ' to ' + v('VALUE');
    case 'data_changevariableby': return 'change ' + fd('VARIABLE') + ' by ' + v('VALUE');
    case 'data_showvariable': return 'show variable ' + fd('VARIABLE');
    case 'data_hidevariable': return 'hide variable ' + fd('VARIABLE');
    case 'data_addtolist': return 'add ' + v('ITEM') + ' to ' + fd('LIST');
    case 'data_deleteoflist': return 'delete ' + v('INDEX') + ' of ' + fd('LIST');
    case 'data_deletealloflist': return 'delete all of ' + fd('LIST');
    case 'data_insertatlist': return 'insert ' + v('ITEM') + ' at ' + v('INDEX') + ' of ' + fd('LIST');
    case 'data_replaceitemoflist': return 'replace item ' + v('INDEX') + ' of ' + fd('LIST') + ' with ' + v('ITEM');
    case 'data_itemoflist': return 'item ' + v('INDEX') + ' of ' + fd('LIST');
    case 'data_itemnumoflist': return 'item # of ' + v('ITEM') + ' in ' + fd('LIST');
    case 'data_lengthoflist': return 'length of ' + fd('LIST');
    case 'data_listcontainsitem': return fd('LIST') + ' contains ' + v('ITEM') + '?';
    case 'data_showlist': return 'show list ' + fd('LIST');
    case 'data_hidelist': return 'hide list ' + fd('LIST');
    case 'looks_sayforsecs': return 'say ' + v('MESSAGE') + ' for ' + v('SECS') + ' secs';
    case 'looks_say': return 'say ' + v('MESSAGE');
    case 'looks_thinkforsecs': return 'think ' + v('MESSAGE') + ' for ' + v('SECS') + ' secs';
    case 'looks_switchcostumeto': return 'switch costume to ' + v('COSTUME');
    case 'looks_nextcostume': return 'next costume';
    case 'looks_switchbackdropto': return 'switch backdrop to ' + v('BACKDROP');
    case 'looks_show': return 'show';
    case 'looks_hide': return 'hide';
    case 'looks_changeeffectby': return 'change ' + fd('EFFECT') + ' effect by ' + v('CHANGE');
    case 'looks_seteffectto': return 'set ' + fd('EFFECT') + ' effect to ' + v('VALUE');
    case 'looks_cleargraphiceffects': return 'clear graphic effects';
    case 'looks_changesizeby': return 'change size by ' + v('CHANGE');
    case 'looks_setsizeto': return 'set size to ' + v('SIZE') + '%';
    case 'looks_gotofrontback': return 'go to ' + fd('FRONT_BACK') + ' layer';
    case 'looks_goforwardbackward': return 'go ' + fd('FORWARD_BACKWARD') + ' ' + v('NUM') + ' layers';
    case 'looks_costumenumbername': return 'costume ' + fd('NUMBER_NAME');
    case 'looks_backdropnumbername': return 'backdrop ' + fd('NUMBER_NAME');
    case 'motion_gotoxy': return 'go to x:' + v('X') + ' y:' + v('Y');
    case 'motion_goto': return 'go to ' + v('TO');
    case 'motion_glideto': return 'glide ' + v('SECS') + ' secs to ' + v('TO');
    case 'motion_glidesecstoxy': return 'glide ' + v('SECS') + ' secs to x:' + v('X') + ' y:' + v('Y');
    case 'motion_pointindirection': return 'point in direction ' + v('DIRECTION');
    case 'motion_pointtowards': return 'point towards ' + v('TOWARDS');
    case 'motion_changexby': return 'change x by ' + v('DX');
    case 'motion_setx': return 'set x to ' + v('X');
    case 'motion_changeyby': return 'change y by ' + v('DY');
    case 'motion_sety': return 'set y to ' + v('Y');
    case 'motion_ifonedgebounce': return 'if on edge, bounce';
    case 'motion_setrotationstyle': return 'set rotation style ' + fd('STYLE');
    case 'motion_xposition': return 'x position';
    case 'motion_yposition': return 'y position';
    case 'motion_direction': return 'direction';
    case 'sound_play': return 'start sound ' + v('SOUND_MENU');
    case 'sound_playuntildone': return 'play sound ' + v('SOUND_MENU') + ' until done';
    case 'sound_stopallsounds': return 'stop all sounds';
    case 'sound_setvolumeto': return 'set volume to ' + v('VOLUME') + '%';
    case 'sensing_touchingobject': return 'touching ' + v('TOUCHINGOBJECTMENU') + '?';
    case 'sensing_touchingcolor': return 'touching color ' + v('COLOR') + '?';
    case 'sensing_mousedown': return 'mouse down?';
    case 'sensing_mousex': return 'mouse x';
    case 'sensing_mousey': return 'mouse y';
    case 'sensing_keypressed': return 'key ' + v('KEY_OPTION') + ' pressed?';
    case 'sensing_timer': return 'timer';
    case 'sensing_resettimer': return 'reset timer';
    case 'sensing_of': return fd('PROPERTY') + ' of ' + v('OBJECT');
    case 'sensing_distanceto': return 'distance to ' + v('DISTANCETOMENU');
    case 'operator_add': return '(' + v('NUM1') + ' + ' + v('NUM2') + ')';
    case 'operator_subtract': return '(' + v('NUM1') + ' - ' + v('NUM2') + ')';
    case 'operator_multiply': return '(' + v('NUM1') + ' * ' + v('NUM2') + ')';
    case 'operator_divide': return '(' + v('NUM1') + ' / ' + v('NUM2') + ')';
    case 'operator_random': return 'pick random ' + v('FROM') + ' to ' + v('TO');
    case 'operator_gt': return '(' + v('OPERAND1') + ' > ' + v('OPERAND2') + ')';
    case 'operator_lt': return '(' + v('OPERAND1') + ' < ' + v('OPERAND2') + ')';
    case 'operator_equals': return '(' + v('OPERAND1') + ' = ' + v('OPERAND2') + ')';
    case 'operator_and': return '(' + v('OPERAND1') + ' and ' + v('OPERAND2') + ')';
    case 'operator_or': return '(' + v('OPERAND1') + ' or ' + v('OPERAND2') + ')';
    case 'operator_not': return '(not ' + v('OPERAND') + ')';
    case 'operator_join': return 'join(' + v('STRING1') + ', ' + v('STRING2') + ')';
    case 'operator_letter_of': return 'letter ' + v('LETTER') + ' of ' + v('STRING');
    case 'operator_length': return 'length of ' + v('STRING');
    case 'operator_contains': return v('STRING1') + ' contains ' + v('STRING2') + '?';
    case 'operator_mod': return '(' + v('NUM1') + ' mod ' + v('NUM2') + ')';
    case 'operator_round': return 'round ' + v('NUM');
    case 'operator_mathop': return fd('OPERATOR') + '(' + v('NUM') + ')';
    case 'procedures_definition': return 'define ' + (inp.CUSTOM_BLOCK ? v('CUSTOM_BLOCK') : '?');
    case 'procedures_call': return 'call ' + fd('PROCCode');
    case 'procedures_prototype': return 'prototype ' + fd('PROCCode');
    case 'argument_reporter_string_number': return 'arg ' + fd('VALUE');
    case 'argument_reporter_boolean': return 'arg? ' + fd('VALUE');
    case 'looks_backdrops': return 'backdrop ' + fd('BACKDROP');
    case 'pen_clear': return 'pen clear';
    case 'pen_penDown': return 'pen down';
    case 'pen_penUp': return 'pen up';
    case 'pen_setPenColorToColor': return 'set pen color ' + v('COLOR');
    case 'pen_setPenSizeTo': return 'set pen size ' + v('SIZE');
    case 'pen_stamp': return 'stamp';
    case 'sensing_username': return 'username';
    case 'looks_think': return 'think ' + v('MESSAGE');
    case 'sensing_dayssince2000': return 'days since 2000';
    case 'sensing_current': return fd('CURRENTMENU') + ' of current date';
    case 'sensing_keyoptions': return 'key ' + fd('KEY_OPTION');
    case 'looks_costume': return 'costume ' + fd('COSTUME');
    case 'looks_backdrops': return 'backdrop ' + fd('BACKDROP');
    case 'sound_sounds_menu': return 'sound ' + fd('SOUND_MENU');
    case 'sensing_touchingobjectmenu': return fd('TOUCHINGOBJECTMENU');
    case 'control_create_clone_of_menu': return fd('CLONE_OPTION');
    case 'motion_goto_menu': return fd('TO');
    case 'motion_glideto_menu': return fd('TO');
    case 'motion_pointtowards_menu': return fd('TOWARDS');
    case 'sensing_distancetomenu': return fd('DISTANCETOMENU');
    case 'sensing_of_object_menu': return fd('OBJECT');
    default:
      return op + ' fields=' + JSON.stringify(f) + ' inputs=' + JSON.stringify(inp).slice(0, 500);
  }
}

function renderSub(inp, indent) {
  if (!inp) return '';
  let cur = inp[1];
  let out = '';
  while (cur) {
    const blk = typeof cur === 'string' ? findBlock(cur) : cur;
    if (!blk) break;
    out += '  '.repeat(indent) + renderBlock(blk, indent) + '\n';
    cur = blk.next;
  }
  return out;
}

for (const t of j.targets) {
  if (only && t.name !== only && !(only === 'stage' && t.isStage)) continue;
  CURT = t;
  console.log('\n######## TARGET ' + t.name + (t.isStage ? ' (stage)' : '') + ' ########');
  const b = t.blocks;
  for (const id of Object.keys(b)) {
    const blk = b[id];
    if (!blk.topLevel) continue;
    console.log('\n-- @' + id + '  (' + blk.x + ',' + blk.y + ') --');
    let cur = blk;
    let n = 0;
    while (cur && n++ < 5000) {
      console.log(renderBlock(cur, 0));
      cur = cur.next ? b[cur.next] : null;
    }
  }
}

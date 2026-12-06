# -*- coding: utf-8 -*-
"""
sb3kit - a tiny, explicit builder for Scratch 3 project.json block graphs.

The point of this module is to let a project be *generated* from readable code
instead of being patched block-by-block.  Expressions are lazily materialised
into reporter blocks only when a statement is emitted, so call sites read like
ordinary Python:

    with s.if_(gt(var('combo'), num(0))):
        s.changevar('score', num(300))

All ids are deterministic and scoped to one target's block container.
"""
from contextlib import contextmanager

FALLBACK_NUM = [4, ""]
FALLBACK_TEXT = [10, ""]


class Registry:
    """Name -> id maps shared by the builder and the project writer."""

    def __init__(self, prefix):
        self.prefix = prefix
        self.vars = {}       # name -> id
        self.lists = {}      # name -> id
        self.broadcasts = {} # name -> id
        self.values = {}     # name -> initial scalar value
        self.list_values = {}  # name -> initial list

    def var(self, name, value=0, vid=None):
        self.vars[name] = vid or self._new('v')
        self.values[name] = value
        return self.vars[name]

    def lst(self, name, value=None, lid=None):
        self.lists[name] = lid or self._new('l')
        self.list_values[name] = list(value or [])
        return self.lists[name]

    def bc(self, name, bid=None):
        self.broadcasts[name] = bid or self._new('b')
        return self.broadcasts[name]

    def _new(self, kind):
        return '%s_%s%03d' % (self.prefix, kind, len(self.vars) + len(self.lists) + len(self.broadcasts) + 1)

    def export(self):
        variables = {vid: [n, self.values[n]] for n, vid in self.vars.items()}
        lists = {lid: [n, self.list_values[n]] for n, lid in self.lists.items()}
        broadcasts = {bid: n for n, bid in self.broadcasts.items()}
        return variables, lists, broadcasts


class Expr:
    """A reporter block, or an inline primitive, used as a block input."""

    def __init__(self, opcode=None, prim=None, inputs=None, fields=None,
                 menus=None, bool_inputs=(), fallback=None):
        self.opcode = opcode
        self.prim = prim
        self.inputs = inputs or {}
        self.fields = fields or {}
        self.menus = menus or {}
        self.bool_inputs = set(bool_inputs)
        self.fallback = fallback

    def _materialise(self, B, parent, force_bool=False):
        if self.prim is not None:
            if force_bool:
                # A primitive cannot directly fill a boolean socket; wrap it in
                # an equality-true reporter so the shape stays valid.
                wrapper = Expr('operator_equals',
                               inputs={'OPERAND1': self, 'OPERAND2': num(1)})
                return [2, wrapper._block_id(B, parent)]
            return [1, self.prim]
        bid = self._block_id(B, parent)
        return [2 if force_bool else 3, bid] + ([] if force_bool else [self.fallback or FALLBACK_NUM])

    def _block_id(self, B, parent):
        bid = B.new_id()
        ins = {}
        for name, val in self.inputs.items():
            ins[name] = _resolve(val, B, bid, name in self.bool_inputs)
        for name, (menu_op, menu_fields) in self.menus.items():
            sid = B.new_id()
            B.put(sid, {
                'opcode': menu_op, 'next': None, 'parent': bid, 'inputs': {},
                'fields': menu_fields, 'shadow': True, 'topLevel': False
            })
            ins[name] = [1, sid]
        B.put(bid, {
            'opcode': self.opcode, 'next': None, 'parent': parent,
            'inputs': ins, 'fields': self.fields,
            'shadow': False, 'topLevel': False
        })
        return bid


def _resolve(val, B, parent, as_bool=False):
    if isinstance(val, Expr):
        return val._materialise(B, parent, as_bool)
    if isinstance(val, (list, tuple)) and len(val) in (2, 3) and isinstance(val[0], int):
        return list(val)                       # already a raw input array
    if isinstance(val, str):
        return [2, val]                        # raw block id (boolean socket)
    raise TypeError('unsupported input: %r' % (val,))


# --------------------------------------------------------------------------
# primitives
# --------------------------------------------------------------------------
def num(v):
    return Expr(prim=[4, str(v)])


def text(s):
    return Expr(prim=[10, str(s)])


def var(name, R=None):
    vid = R.vars[name] if R else NAME_IDS['vars'].get(name, name)
    return Expr(prim=[12, name, vid])


def list_prim(name, R=None):
    lid = R.lists[name] if R else NAME_IDS['lists'].get(name, name)
    return Expr(prim=[13, name, lid])


def bc_prim(name, R=None):
    bid = R.broadcasts[name] if R else NAME_IDS['broadcasts'].get(name, name)
    return Expr(prim=[11, name, bid])


NAME_IDS = {'vars': {}, 'lists': {}, 'broadcasts': {}}


def bind_registry(R):
    NAME_IDS['vars'].update(R.vars)
    NAME_IDS['lists'].update(R.lists)
    NAME_IDS['broadcasts'].update(R.broadcasts)


# --------------------------------------------------------------------------
# reporters
# --------------------------------------------------------------------------
def _op(opcode, **kw):
    return Expr(opcode, inputs={k.upper(): v for k, v in kw.items()})


def add(a, b): return Expr('operator_add', inputs={'NUM1': a, 'NUM2': b})
def sub(a, b): return Expr('operator_subtract', inputs={'NUM1': a, 'NUM2': b})
def mul(a, b): return Expr('operator_multiply', inputs={'NUM1': a, 'NUM2': b})
def div(a, b): return Expr('operator_divide', inputs={'NUM1': a, 'NUM2': b})
def mod(a, b): return Expr('operator_mod', inputs={'NUM1': a, 'NUM2': b})
def gt(a, b): return Expr('operator_gt', inputs={'OPERAND1': a, 'OPERAND2': b})
def lt(a, b): return Expr('operator_lt', inputs={'OPERAND1': a, 'OPERAND2': b})
def eq(a, b): return Expr('operator_equals', inputs={'OPERAND1': a, 'OPERAND2': b})
def and_(a, b): return Expr('operator_and', inputs={'OPERAND1': a, 'OPERAND2': b}, bool_inputs=('OPERAND1', 'OPERAND2'))
def or_(a, b): return Expr('operator_or', inputs={'OPERAND1': a, 'OPERAND2': b}, bool_inputs=('OPERAND1', 'OPERAND2'))
def not_(a): return Expr('operator_not', inputs={'OPERAND': a}, bool_inputs=('OPERAND',))
def join(a, b): return Expr('operator_join', inputs={'STRING1': a, 'STRING2': b}, fallback=FALLBACK_TEXT)
def letter(i, s): return Expr('operator_letter_of', inputs={'LETTER': i, 'STRING': s}, fallback=FALLBACK_TEXT)
def strlen(s): return Expr('operator_length', inputs={'STRING': s})
def round_(x): return Expr('operator_round', inputs={'NUM': x})
def mathop(kind, x): return Expr('operator_mathop', inputs={'NUM': x}, fields={'OPERATOR': [kind, None]})
def abs_(x): return mathop('abs', x)
def floor_(x): return mathop('floor', x)
def ln_(x): return mathop('ln', x)
def pow10(x): return mathop('10 ^', x)


def timer(): return Expr('sensing_timer')
def mouse_x(): return Expr('sensing_mousex')
def mouse_y(): return Expr('sensing_mousey')
def mouse_down(): return Expr('sensing_mousedown')
def key_pressed(k):
    return Expr('sensing_keypressed',
                menus={'KEY_OPTION': ('sensing_keyoptions', {'KEY_OPTION': [k, None]})})
def touching_mouse():
    return Expr('sensing_touchingobject',
                menus={'TOUCHINGOBJECTMENU': ('sensing_touchingobjectmenu',
                                              {'TOUCHINGOBJECTMENU': ['_mouse_', None]})})


def item(lst, idx, R=None):
    lid = R.lists[lst] if R else NAME_IDS['lists'].get(lst, lst)
    return Expr('data_itemoflist', inputs={'INDEX': idx}, fields={'LIST': [lst, lid]})


def listlen(lst, R=None):
    lid = R.lists[lst] if R else NAME_IDS['lists'].get(lst, lst)
    return Expr('data_lengthoflist', fields={'LIST': [lst, lid]})


# --------------------------------------------------------------------------
# block container
# --------------------------------------------------------------------------
class Blocks:
    def __init__(self, prefix='b'):
        self.d = {}
        self.prefix = prefix
        self.n = 0
        self.comments = {}

    def new_id(self):
        self.n += 1
        return '%s%05d' % (self.prefix, self.n)

    def put(self, bid, b):
        base = {'opcode': '?', 'next': None, 'parent': None,
                'inputs': {}, 'fields': {}, 'shadow': False, 'topLevel': False}
        base.update(b)
        self.d[bid] = base
        return bid

    def comment(self, block_id, text_value, x=0, y=0, width=280, height=110):
        cid = 'cmt%03d' % (len(self.comments) + 1)
        self.comments[cid] = {
            'blockId': block_id, 'x': x, 'y': y,
            'width': width, 'height': height,
            'minimized': False, 'text': text_value
        }


class Frame:
    def __init__(self, root=None, container=None):
        self.first = None
        self.last = root
        self.container = container

    def emit(self, B, bid):
        if self.first is None:
            self.first = bid
            if self.container is None:
                B.d[self.last]['next'] = bid
                B.d[bid]['parent'] = self.last
            else:
                B.d[bid]['parent'] = self.container
            self.last = bid
        else:
            B.d[self.last]['next'] = bid
            B.d[bid]['parent'] = self.last
            self.last = bid


class Branch:
    def __init__(self, script, bid):
        self.script = script
        self.bid = bid

    def then(self):
        return self.script.body(self.bid, 'SUBSTACK')

    def else_(self):
        return self.script.body(self.bid, 'SUBSTACK2')

    def __enter__(self):
        # Allows `with s.if_else(cond) as br:` followed by `with br.then():`
        # / `with br.else_():`.  The frames themselves are owned by then/else_.
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class Script:
    """One hat block plus its statement chain."""

    def __init__(self, B, hat, fields=None, x=0, y=0, comment=None, mutation=None):
        self.B = B
        bid = B.new_id()
        B.put(bid, {'opcode': hat, 'fields': fields or {}, 'topLevel': True,
                    'x': x, 'y': y, **({'mutation': mutation} if mutation else {})})
        self.hat = bid
        self.frames = [Frame(root=bid)]
        if comment:
            B.comment(bid, comment, x=x + 20, y=y - 130)

    def emit(self, bid):
        self.frames[-1].emit(self.B, bid)

    def stmt(self, opcode, inputs=None, fields=None, mutation=None):
        bid = self.B.new_id()
        ins = {k: _resolve(v, self.B, bid) for k, v in (inputs or {}).items()}
        b = {'opcode': opcode, 'inputs': ins, 'fields': fields or {}}
        if mutation:
            b['mutation'] = mutation
        self.B.put(bid, b)
        self.emit(bid)
        return bid

    @contextmanager
    def body(self, container, name='SUBSTACK'):
        self.frames.append(Frame(container=container))
        yield self
        f = self.frames.pop()
        if f.first:
            self.B.d[container]['inputs'][name] = [2, f.first]

    # -- data -------------------------------------------------------------
    def setvar(self, name, val, R=None):
        vid = R.vars[name] if R else NAME_IDS['vars'][name]
        return self.stmt('data_setvariableto', {'VALUE': val}, {'VARIABLE': [name, vid]})

    def changevar(self, name, val, R=None):
        vid = R.vars[name] if R else NAME_IDS['vars'][name]
        return self.stmt('data_changevariableby', {'VALUE': val}, {'VARIABLE': [name, vid]})

    def add_to_list(self, name, val, R=None):
        lid = R.lists[name] if R else NAME_IDS['lists'][name]
        return self.stmt('data_addtolist', {'ITEM': val}, {'LIST': [name, lid]})

    def clear_list(self, name, R=None):
        lid = R.lists[name] if R else NAME_IDS['lists'][name]
        return self.stmt('data_deletealloflist', fields={'LIST': [name, lid]})

    def replace_list(self, name, idx, val, R=None):
        lid = R.lists[name] if R else NAME_IDS['lists'][name]
        return self.stmt('data_replaceitemoflist', {'INDEX': idx, 'ITEM': val}, {'LIST': [name, lid]})

    def delete_list_item(self, name, idx, R=None):
        lid = R.lists[name] if R else NAME_IDS['lists'][name]
        return self.stmt('data_deleteoflist', {'INDEX': idx}, {'LIST': [name, lid]})

    # -- control ----------------------------------------------------------
    def if_(self, cond):
        bid = self.stmt('control_if', {'CONDITION': _resolve(cond, self.B, 'PENDING', True)})
        # CONDITION was materialised with a placeholder parent; fix it below.
        _fix_parent(self.B, bid, 'CONDITION')
        return self.body(bid, 'SUBSTACK')

    def if_else(self, cond):
        bid = self.stmt('control_if_else', {'CONDITION': _resolve(cond, self.B, 'PENDING', True)})
        _fix_parent(self.B, bid, 'CONDITION')
        return Branch(self, bid)

    def repeat(self, times):
        bid = self.stmt('control_repeat', {'TIMES': times})
        return self.body(bid, 'SUBSTACK')

    def repeat_until(self, cond):
        bid = self.stmt('control_repeat_until', {'CONDITION': _resolve(cond, self.B, 'PENDING', True)})
        _fix_parent(self.B, bid, 'CONDITION')
        return self.body(bid, 'SUBSTACK')

    def forever(self):
        bid = self.stmt('control_forever')
        return self.body(bid, 'SUBSTACK')

    def wait(self, secs):
        return self.stmt('control_wait', {'DURATION': secs})

    def wait_until(self, cond):
        bid = self.stmt('control_wait_until', {'CONDITION': _resolve(cond, self.B, 'PENDING', True)})
        _fix_parent(self.B, bid, 'CONDITION')
        return bid

    def broadcast(self, name, R=None):
        return self.stmt('event_broadcast', {'BROADCAST_INPUT': bc_prim(name, R)})

    def broadcast_wait(self, name, R=None):
        return self.stmt('event_broadcastandwait', {'BROADCAST_INPUT': bc_prim(name, R)})

    def stop_script(self, option='this script'):
        return self.stmt('control_stop', fields={'STOP_OPTION': [option, None]},
                         mutation={'tagName': 'mutation', 'hasnext': 'true', 'children': []})

    # -- looks / motion ---------------------------------------------------
    def switch_backdrop(self, name):
        bid = self.B.new_id()
        sid = self.B.new_id()
        self.B.put(sid, {'opcode': 'looks_backdrops', 'fields': {'BACKDROP': [name, None]},
                         'shadow': True, 'topLevel': False, 'parent': bid})
        self.B.put(bid, {'opcode': 'looks_switchbackdropto', 'inputs': {'BACKDROP': [1, sid]}})
        self.emit(bid)
        return bid

    def switch_costume(self, name):
        bid = self.B.new_id()
        sid = self.B.new_id()
        self.B.put(sid, {'opcode': 'looks_costume', 'fields': {'COSTUME': [name, None]},
                         'shadow': True, 'topLevel': False, 'parent': bid})
        self.B.put(bid, {'opcode': 'looks_switchcostumeto', 'inputs': {'COSTUME': [1, sid]}})
        self.emit(bid)
        return bid

    def switch_costume_expr(self, expr, fallback='d0'):
        """switch costume to a reporter (used by digit clones and lane bursts).

        `fallback` is the costume name shown by the shadow/menu block in the
        editor; at runtime only the reporter's value is used.
        """
        bid = self.B.new_id()
        sid = self.B.new_id()
        self.B.put(sid, {'opcode': 'looks_costume',
                         'fields': {'COSTUME': [fallback, None]},
                         'shadow': True, 'topLevel': False, 'parent': bid})
        raw = expr._materialise(self.B, bid)
        # [3, primitive-or-block, shadowId] - the shadow is a real block here.
        ins = [3, raw[1], sid]
        self.B.put(bid, {'opcode': 'looks_switchcostumeto', 'inputs': {'COSTUME': ins}})
        self.emit(bid)
        return bid

    def show(self): return self.stmt('looks_show')
    def hide(self): return self.stmt('looks_hide')
    def goto_front(self): return self.stmt('looks_gotofrontback', fields={'FRONT_BACK': ['front', None]})
    def set_size(self, v): return self.stmt('looks_setsizeto', {'SIZE': v})
    def change_size(self, v): return self.stmt('looks_changesizeby', {'CHANGE': v})
    def goto_xy(self, x, y): return self.stmt('motion_gotoxy', {'X': x, 'Y': y})
    def set_y(self, y): return self.stmt('motion_sety', {'Y': y})
    def turn_right(self, deg): return self.stmt('motion_turnright', {'DEGREES': deg})

    # -- clones / sound ---------------------------------------------------
    def create_clone(self, sprite='_myself_'):
        bid = self.B.new_id()
        sid = self.B.new_id()
        self.B.put(sid, {'opcode': 'control_create_clone_of_menu',
                         'fields': {'CLONE_OPTION': [sprite, None]},
                         'shadow': True, 'topLevel': False, 'parent': bid})
        self.B.put(bid, {'opcode': 'control_create_clone_of',
                         'inputs': {'CLONE_OPTION': [1, sid]}})
        self.emit(bid)
        return bid

    def delete_clone(self): return self.stmt('control_delete_this_clone')

    def play_sound(self, name):
        bid = self.B.new_id()
        sid = self.B.new_id()
        self.B.put(sid, {'opcode': 'sound_sounds_menu',
                         'fields': {'SOUND_MENU': [name, None]},
                         'shadow': True, 'topLevel': False, 'parent': bid})
        self.B.put(bid, {'opcode': 'sound_play', 'inputs': {'SOUND_MENU': [1, sid]}})
        self.emit(bid)
        return bid

    def stop_all_sounds(self): return self.stmt('sound_stopallsounds')


def _fix_parent(B, bid, input_name):
    """Reporter blocks built before their parent id existed get reparented."""
    arr = B.d[bid]['inputs'][input_name]
    target = arr[1] if isinstance(arr[1], str) else None
    if target and target in B.d and B.d[target].get('parent') == 'PENDING':
        B.d[target]['parent'] = bid
    # also fix nested reporters that point at 'PENDING'
    for k, blk in B.d.items():
        if blk.get('parent') == 'PENDING':
            blk['parent'] = bid


def make_hat(B, opcode, fields=None, x=0, y=0, comment=None):
    return Script(B, opcode, fields, x, y, comment)

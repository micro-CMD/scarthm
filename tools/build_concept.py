#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the 0-extension concept build from the extension build.

The concept build keeps every gameplay script but replaces the three custom
extension blocks with native blocks and rebuilds the SC1 settings-code
import/export on top of native Scratch blocks.

Usage:
    python tools/build_concept.py [--src scarthm.sb3] [--dst scarthm_concept.sb3]
"""
import argparse
import json
import sys
import zipfile

P = "p10_"

EXTENSIONS = ("scarthmWheel", "scarthmCrypto", "scarthmAudio")


def nb(opcode, next=None, parent=None, inputs=None, fields=None, shadow=False):
    return {"opcode": opcode, "next": next, "parent": parent,
            "inputs": inputs or {}, "fields": fields or {},
            "shadow": shadow, "topLevel": False}


def var_ref(stage, name):
    for vid, v in stage["variables"].items():
        if v[0] == name:
            return vid
    raise KeyError(name)


def vinput(name, vid):
    return [3, [12, name, vid], [10, ""]]


def lit(s):
    return [1, [10, str(s)]]


def binput(bid):
    return [2, bid]


def delete_chain(blocks, start):
    stack = [start]
    while stack:
        cid = stack.pop()
        while cid and cid in blocks:
            b = blocks.pop(cid)
            for v in b.get("inputs", {}).values():
                if isinstance(v, list) and len(v) > 1 and isinstance(v[1], str):
                    stack.append(v[1])
            cid = b.get("next")


def add(blocks, bid, block):
    assert bid not in blocks, bid
    blocks[bid] = block
    return bid


def chain(blocks, ids):
    for a, b in zip(ids, ids[1:]):
        blocks[a]["next"] = b
        blocks[b]["parent"] = a
    return ids[0]


def build_export(stage):
    blocks = stage["blocks"]
    vid = var_ref(stage, "设置码")
    parts = [("lit", "SC1|v1|")]
    for n in ("判定偏移", "谱面流速", "音乐音量", "音效音量",
              "key_lane1", "key_lane2", "key_lane3", "key_lane4"):
        parts.append(("var", n))
        parts.append(("lit", "|"))
    parts = parts[:-1]
    cur = None
    for i, (kind, val) in enumerate(parts):
        jid = P + "ex_j%02d" % i
        if kind == "lit":
            add(blocks, jid, nb("operator_join", fields={},
                                inputs={"STRING1": [2, cur] if cur else lit(""),
                                        "STRING2": lit(val)}))
        else:
            add(blocks, jid, nb("operator_join", fields={},
                                inputs={"STRING1": [2, cur] if cur else lit(""),
                                        "STRING2": vinput(val, var_ref(stage, val))}))
        cur = jid
    set_id = P + "ex_set"
    add(blocks, set_id, nb("data_setvariableto", inputs={"VALUE": [2, cur]},
                           fields={"VARIABLE": ["设置码", vid]}))
    show_id = P + "ex_show"
    add(blocks, show_id, nb("data_showvariable", fields={"VARIABLE": ["设置码", vid]}))
    return [set_id, show_id]


def build_import(stage):
    blocks = stage["blocks"]
    vid_code = var_ref(stage, "设置码")
    vid_plain = var_ref(stage, "sc_plain")
    vid_tmp = var_ref(stage, "sc_tmp2")
    vid_j = var_ref(stage, "sc_j")
    app_id = None
    for b in blocks.values():
        if (b.get("opcode") == "event_whenbroadcastreceived"
                and b.get("fields", {}).get("BROADCAST_OPTION", [None])[0] == "应用设置码"):
            app_id = b["fields"]["BROADCAST_OPTION"][1]
            break
    assert app_id, "no 应用设置码 broadcast"

    ask = P + "im_ask"
    add(blocks, ask, nb("sensing_askandwait", inputs={"QUESTION": lit("请输入设置码")}))
    setp = P + "im_setp"
    add(blocks, setp, nb("data_setvariableto", inputs={"VALUE": [2, "im_answer"]},
                         fields={"VARIABLE": ["sc_plain", vid_plain]}))
    ans = P + "im_answer"
    add(blocks, ans, nb("sensing_answer"))

    has_sc1 = P + "im_has_sc1"
    add(blocks, has_sc1, nb("operator_contains",
                            inputs={"STRING1": vinput("sc_plain", vid_plain),
                                    "STRING2": lit("SC1|")}))
    if_sc1 = P + "im_if_sc1"
    add(blocks, if_sc1, nb("control_if", inputs={"CONDITION": binput(has_sc1)}))
    s0 = P + "im_tmp0"
    add(blocks, s0, nb("data_setvariableto", inputs={"VALUE": lit("")},
                       fields={"VARIABLE": ["sc_tmp2", vid_tmp]}))
    sj = P + "im_j5"
    add(blocks, sj, nb("data_setvariableto", inputs={"VALUE": lit("5")},
                       fields={"VARIABLE": ["sc_j", vid_j]}))
    lenb = P + "im_len"
    add(blocks, lenb, nb("operator_length", inputs={"STRING": vinput("sc_plain", vid_plain)}))
    sub = P + "im_sub"
    add(blocks, sub, nb("operator_subtract",
                        inputs={"NUM1": binput(lenb), "NUM2": lit("4")}))
    rep = P + "im_rep"
    add(blocks, rep, nb("control_repeat", inputs={"TIMES": binput(sub)}))
    letter = P + "im_letter"
    add(blocks, letter, nb("operator_letter_of",
                           inputs={"STRING": vinput("sc_plain", vid_plain),
                                   "LETTER": vinput("sc_j", vid_j)}))
    joinb = P + "im_join"
    add(blocks, joinb, nb("operator_join",
                          inputs={"STRING1": vinput("sc_tmp2", vid_tmp),
                                  "STRING2": binput(letter)}))
    stmp = P + "im_stmp"
    add(blocks, stmp, nb("data_setvariableto", inputs={"VALUE": binput(joinb)},
                         fields={"VARIABLE": ["sc_tmp2", vid_tmp]}))
    incj = P + "im_incj"
    add(blocks, incj, nb("data_changevariableby", inputs={"VALUE": lit("1")},
                         fields={"VARIABLE": ["sc_j", vid_j]}))
    chain(blocks, [stmp, incj])
    blocks[rep]["inputs"]["SUBSTACK"] = binput(stmp)
    blocks[stmp]["parent"] = rep
    chain(blocks, [s0, sj, rep])
    blocks[if_sc1]["inputs"]["SUBSTACK"] = binput(s0)
    blocks[s0]["parent"] = if_sc1
    setback = P + "im_setback"
    add(blocks, setback, nb("data_setvariableto", inputs={"VALUE": vinput("sc_tmp2", vid_tmp)},
                            fields={"VARIABLE": ["sc_plain", vid_plain]}))

    has_v1 = P + "im_has_v1"
    add(blocks, has_v1, nb("operator_contains",
                           inputs={"STRING1": vinput("sc_plain", vid_plain),
                                   "STRING2": lit("v1|")}))
    ifelse = P + "im_ifelse"
    add(blocks, ifelse, nb("control_if_else", inputs={"CONDITION": binput(has_v1)}))
    bcaw = P + "im_bcaw"
    add(blocks, bcaw, nb("event_broadcastandwait",
                         inputs={"BROADCAST_INPUT": [1, [11, "应用设置码", app_id]]}))
    ok = P + "im_ok"
    add(blocks, ok, nb("data_setvariableto", inputs={"VALUE": lit("设置码已应用 ✓")},
                       fields={"VARIABLE": ["设置码", vid_code]}))
    ok_show = P + "im_ok_show"
    add(blocks, ok_show, nb("data_showvariable", fields={"VARIABLE": ["设置码", vid_code]}))
    bad = P + "im_bad"
    add(blocks, bad, nb("data_setvariableto", inputs={"VALUE": lit("设置码无效，请检查后重试")},
                        fields={"VARIABLE": ["设置码", vid_code]}))
    bad_show = P + "im_bad_show"
    add(blocks, bad_show, nb("data_showvariable", fields={"VARIABLE": ["设置码", vid_code]}))
    chain(blocks, [bcaw, ok, ok_show])
    chain(blocks, [bad, bad_show])
    blocks[ifelse]["inputs"]["SUBSTACK"] = binput(bcaw)
    blocks[ifelse]["inputs"]["SUBSTACK2"] = binput(bad)
    blocks[bcaw]["parent"] = ifelse
    blocks[bad]["parent"] = ifelse

    chain(blocks, [ask, setp, if_sc1, setback, ifelse])
    blocks[setp]["inputs"]["VALUE"] = binput(ans)
    return [ask]


HINT_NORMAL = "导出后自动复制到剪贴板，导入时粘贴"
HINT_CONCEPT = "点导出显示设置码；点导入粘贴设置码"


def set_concept_hint(data):
    """The concept build cannot copy to the clipboard, so fix the hint text."""
    for target in data["targets"]:
        for b in target["blocks"].values():
            if not isinstance(b, dict) or b.get("opcode") != "data_setvariableto":
                continue
            if b.get("fields", {}).get("VARIABLE", [None])[0] != "设置码":
                continue
            value = b.get("inputs", {}).get("VALUE")
            if (isinstance(value, list) and len(value) > 1
                    and isinstance(value[1], list) and value[1][:2] == [10, HINT_NORMAL]):
                value[1] = [10, HINT_CONCEPT]


def patch(data):
    stage = next(t for t in data["targets"] if t["name"] == "Stage")
    for target in data["targets"]:
        blocks = target["blocks"]
        for b in list(blocks.values()):
            if not isinstance(b, dict):
                continue
            op = b.get("opcode")
            nxt, par = b.get("next"), b.get("parent")
            if op == "scarthmAudio_pauseAll":
                b.clear()
                b.update(nb("sound_stopallsounds", next=nxt, parent=par))
            elif op in ("scarthmAudio_resumeAll", "scarthmWheel_wheelReset"):
                b.clear()
                b.update(nb("control_wait", next=nxt, parent=par,
                            inputs={"DURATION": lit("0")}))
            elif op == "scarthmWheel_wheelDelta":
                b.clear()
                b.update(nb("math_number", next=None, parent=par,
                            fields={"NUM": ["0", None]}))
    blocks = stage["blocks"]
    for name, builder in (("导出设置码", build_export), ("导入设置码", build_import)):
        hat = None
        for bid, b in blocks.items():
            if (b.get("opcode") == "event_whenbroadcastreceived"
                    and b.get("fields", {}).get("BROADCAST_OPTION", [None])[0] == name):
                hat = bid
                break
        if not hat:
            print("WARN no hat for", name)
            continue
        if blocks[hat].get("next"):
            delete_chain(blocks, blocks[hat]["next"])
        blocks[hat]["next"] = None
        ids = builder(stage)
        chain(blocks, ids)
        blocks[hat]["next"] = ids[0]
        blocks[ids[0]]["parent"] = hat
    set_concept_hint(data)
    data["extensions"] = []
    for t in data["targets"]:
        if "extensions" in t:
            t["extensions"] = []
    return data


def validate(data):
    problems = []
    for t in data["targets"]:
        blocks = t["blocks"]
        for bid, blk in blocks.items():
            if not isinstance(blk, dict):
                continue
            n = blk.get("next")
            if n is not None and (not isinstance(n, str) or n not in blocks):
                problems.append((t["name"], bid, "bad next"))
            op = blk.get("opcode", "")
            if op.startswith("scarthm"):
                problems.append((t["name"], bid, "extension block " + op))

            def check(v):
                if not isinstance(v, list):
                    return
                if len(v) > 1 and v[0] in (2, 3) and isinstance(v[1], str) and v[1] not in blocks:
                    problems.append((t["name"], bid, "dangling " + v[1]))
                for item in v:
                    if isinstance(item, list):
                        check(item)

            for inp in blk.get("inputs", {}).values():
                check(inp)
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="scarthm.sb3")
    ap.add_argument("--dst", default="scarthm_concept.sb3")
    args = ap.parse_args()

    with zipfile.ZipFile(args.src) as z:
        data = json.loads(z.read("project.json").decode("utf-8"))
        assets = {n: z.read(n) for n in z.namelist() if n != "project.json"}
    patch(data)
    problems = validate(data)
    if problems:
        print("VALIDATION FAILED", problems[:20])
        return 1
    with zipfile.ZipFile(args.dst, "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr("project.json", json.dumps(data, ensure_ascii=False,
                                                separators=(",", ":")))
        for n, blob in assets.items():
            out.writestr(n, blob)
    print("ok ->", args.dst)
    return 0


if __name__ == "__main__":
    sys.exit(main())

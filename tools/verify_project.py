#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regression checks for both scarthm builds.

Run before publishing:

    python tools/verify_project.py

Exits non-zero when anything that must stay stable has drifted: note counts,
full-score configuration, extension policy, result-screen layout, settings-code
handlers or broken block references.
"""
import json
import os
import sys
import zipfile

EXPECTED_NOTES = {"cf": 868, "yx": 1263, "nul": 1050, "rip": 1156}
EXPECTED_EXTS = {"scarthmWheel", "scarthmCrypto", "scarthmAudio"}

failures = []
notes_ok = []


def fail(msg):
    failures.append(msg)


def load(path):
    if not os.path.exists(path):
        fail("missing file: " + path)
        return None, None
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        data = json.loads(z.read("project.json").decode("utf-8"))
    return data, names


def stage_of(data):
    return next(t for t in data["targets"] if t["isStage"])


def check_blocks(label, data):
    for t in data["targets"]:
        blocks = t["blocks"]
        for bid, b in blocks.items():
            if not isinstance(b, dict):
                continue
            n = b.get("next")
            if n is not None and (not isinstance(n, str) or n not in blocks):
                fail("%s: %s/%s bad next %r" % (label, t["name"], bid, n))
            for key, val in b.get("inputs", {}).items():
                if (isinstance(val, list) and len(val) > 1
                        and isinstance(val[1], str) and val[1] not in blocks):
                    fail("%s: %s/%s bad input %s" % (label, t["name"], bid, key))


def check_costumes(label, data, names):
    for t in data["targets"]:
        for c in t["costumes"]:
            if c["md5ext"] not in names:
                fail("%s: missing costume asset %s (%s)" % (label, t["name"], c["name"]))


def check_notes(label, data):
    st = stage_of(data)
    variables = {v[0]: v[1] for v in st["variables"].values()}
    for song, expected in EXPECTED_NOTES.items():
        key = song + "_chart-text"
        if key not in variables:
            fail("%s: missing chart %s" % (label, key))
            continue
        tokens = [x for x in str(variables[key]).split(",") if x not in ("", "0")]
        lanes = sum(len(x.split("+")) for x in tokens)
        if lanes != expected:
            fail("%s: %s notes %d != %d" % (label, song.upper(), lanes, expected))
        else:
            notes_ok.append("%s %s=%d" % (label, song.upper(), lanes))


def check_result_layout(label, data):
    st = stage_of(data)
    lists = {v[0]: v[1] for v in st["lists"].values()}
    needed = ["res_vals", "res_widths", "res_x", "res_y", "res_size"]
    for k in needed:
        if k not in lists:
            fail("%s: missing list %s" % (label, k))
            return
    widths = lists["res_widths"]
    total = sum(int(w) for w in widths)
    for k in ("res_x", "res_y", "res_size"):
        if len(lists[k]) != total:
            fail("%s: %s has %d cells, expected %d" % (label, k, len(lists[k]), total))
    if len(widths) < 13:
        fail("%s: result screen lost stat rows (widths=%s)" % (label, widths))
    if "best_scores" not in lists or len(lists["best_scores"]) != 4:
        fail("%s: best_scores list missing/!=4" % label)
    num = next((t for t in data["targets"] if t["name"] == "num"), None)
    if num is None:
        fail("%s: num sprite missing" % label)
        return
    costumes = {c["name"] for c in num["costumes"]}
    for ch in "0123456789":
        if "d" + ch not in costumes:
            fail("%s: num missing digit costume d%s" % (label, ch))
    for ch in "SABC":
        if "d" + ch not in costumes:
            fail("%s: num missing rank letter costume d%s" % (label, ch))


def check_settings_handlers(label, data, concept):
    st = stage_of(data)
    hats = {}
    for b in st["blocks"].values():
        if isinstance(b, dict) and b.get("opcode") == "event_whenbroadcastreceived":
            name = b.get("fields", {}).get("BROADCAST_OPTION", [None])[0]
            hats[name] = b
    for name in ("导入设置码", "导出设置码"):
        if name not in hats:
            fail("%s: missing broadcast %s" % (label, name))
    ops = [b.get("opcode", "") for b in st["blocks"].values() if isinstance(b, dict)]
    if concept:
        if any(op.startswith("scarthm") for op in ops):
            fail("%s: concept still contains extension blocks" % label)
        if "scarthmCrypto_enc" in ops or "scarthmCrypto_dec" in ops:
            fail("%s: concept still uses crypto extension" % label)
        plain = json.dumps(st["blocks"], ensure_ascii=False)
        if "SC1|v1|" not in plain:
            fail("%s: concept SC1 export missing" % label)
    else:
        if "scarthmCrypto_enc" not in ops:
            fail("%s: normal build lost SC2 encrypted export" % label)


def check_settings_ui(label, data):
    """Export must reveal the code, and the buttons must sit above the panel."""
    st = stage_of(data)
    ops = []
    for b in st["blocks"].values():
        if isinstance(b, dict) and b.get("opcode") == "event_whenbroadcastreceived" \
                and b.get("fields", {}).get("BROADCAST_OPTION", [None])[0] == "导出设置码":
            cur = b.get("next")
            seen = set()
            while cur and cur in st["blocks"] and cur not in seen:
                seen.add(cur)
                blk = st["blocks"][cur]
                ops.append(blk.get("opcode"))
                cur = blk.get("next")
    if "data_showvariable" not in ops:
        fail("%s: export never shows the settings-code monitor" % label)
    for name in ("导出设置码", "导入设置码"):
        target = next((t for t in data["targets"] if t["name"] == name), None)
        if target is None:
            continue
        for b in target["blocks"].values():
            if not (isinstance(b, dict) and b.get("opcode") == "event_whenbroadcastreceived"
                    and b.get("fields", {}).get("BROADCAST_OPTION", [None])[0] == "打开设置"):
                continue
            chain_ops = []
            cur = b.get("next")
            seen = set()
            while cur and cur in target["blocks"] and cur not in seen:
                seen.add(cur)
                blk = target["blocks"][cur]
                chain_ops.append(blk.get("opcode"))
                cur = blk.get("next")
            if "control_wait" not in chain_ops:
                fail("%s: %s does not wait before going to front" % (label, name))
            elif "looks_gotofrontback" in chain_ops:
                if chain_ops.index("control_wait") > chain_ops.index("looks_gotofrontback"):
                    fail("%s: %s goes to front before the wait" % (label, name))


def check_extensions(label, data, concept):
    exts = set(data.get("extensions") or [])
    if concept:
        if exts:
            fail("%s: concept extensions != [] -> %s" % (label, sorted(exts)))
    elif not EXPECTED_EXTS.issubset(exts):
        fail("%s: normal build missing extensions %s" % (label, sorted(EXPECTED_EXTS - exts)))
    for t in data["targets"]:
        if t.get("extensions"):
            fail("%s: target %s declares extensions %s" % (label, t["name"], t["extensions"]))


def main():
    normal, names = load("scarthm.sb3")
    concept, cnames = load("scarthm_concept.sb3")

    if normal:
        check_extensions("normal", normal, False)
        check_blocks("normal", normal)
        check_costumes("normal", normal, names)
        check_notes("normal", normal)
        check_result_layout("normal", normal)
        check_settings_handlers("normal", normal, False)
        check_settings_ui("normal", normal)

    if concept:
        check_extensions("concept", concept, True)
        check_blocks("concept", concept)
        check_costumes("concept", concept, cnames)
        check_notes("concept", concept)
        check_result_layout("concept", concept)
        check_settings_handlers("concept", concept, True)
        check_settings_ui("concept", concept)

    print("note counts: " + ", ".join(notes_ok))
    if failures:
        print("FAILED (%d):" % len(failures))
        for f in failures:
            print("  - " + f)
        return 1
    print("PASS: note counts, result screen, settings codes and extension policy OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

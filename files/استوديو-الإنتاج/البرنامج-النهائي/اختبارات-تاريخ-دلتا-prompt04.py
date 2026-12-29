#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات تاريخ دلتا Prompt04: undo/redo دلتا بدل نسخ مشروع كاملة.

تكافؤ الحالة قبل/بعد مقابل نموذج لقطات مرجعي، خطوات متعددة، إعادة
فتح، مشروع كبير (حجم ملف التاريخ)، هجرة ملف لقطات قديم، كشف تعديل
خارجي بالبصمة، سقف القيود، وملف تالف. تشغيل:
python3 اختبارات-تاريخ-دلتا-prompt04.py"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import copy
import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


adv = _load("delta_hist_adv", "وحدة-تحرير-متقدم.py")
scale = _load("delta_hist_scale", "حدود-توسع-prompt04.py")
prog = scale.program()

results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(f"{'✓' if cond else '✗'} {name} {detail}")


def raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False


# ------------------------------------------------ 1) تكافؤ متعدد الخطوات
# تسلسل حتمي يمسّ: تعيين متداخل، إضافة/حذف مفتاح، إدراج/حذف/إعادة
# ترتيب قائمة، splice، وتغيير نوع قيمة — مقابل لقطات مرجعية حرفيًا.
states = [{"name": "أ", "timeline": {"tracks": [
    {"id": "V", "clips": [{"id": f"c{i}", "start": float(i)}
                          for i in range(6)]}]},
    "notes": [], "gain": 1}]
for step in range(12):
    s = copy.deepcopy(states[-1])
    clips = s["timeline"]["tracks"][0]["clips"]
    if step % 4 == 0:
        clips[step % len(clips)]["start"] = 100.0 + step
    elif step % 4 == 1:
        clips.insert(2, {"id": f"جديد-{step}", "start": 2.5})
    elif step % 4 == 2:
        clips.pop(1)
        s["notes"].append(f"ملاحظة {step}")
    else:
        clips.reverse()
        s["gain"] = step
        if step == 7:
            s["extra"] = {"nested": [1, 2, 3]}
        if step == 11:
            del s["extra"]
    states.append(s)

with tempfile.TemporaryDirectory() as td:
    pp = os.path.join(td, "مشروع.json")
    h = adv.PersistentHistory(pp, cap=50)
    for before, after in zip(states, states[1:]):
        h.push(before, after)
    check("قيود دلتا لا لقطات بعد push بbefore/after",
          all("d" in e for e in h.undo) and h.can_undo
          and h.matches(states[-1]))
    ok = True
    current = states[-1]
    for expected in reversed(states[:-1]):
        current = h.undo_step(current)
        ok = ok and current == expected
    check("undo متعدد الخطوات يطابق اللقطات المرجعية حرفيًا",
          ok and h.undo_step(current) is None and h.can_redo)
    ok = True
    for expected in states[1:]:
        current = h.redo_step(current)
        ok = ok and current == expected
    check("redo متعدد الخطوات يطابق اللقطات المرجعية حرفيًا",
          ok and h.redo_step(current) is None and h.matches(states[-1]))
    # تحرير جديد بعد undo يمسح redo كما قبل
    current = h.undo_step(current)
    branched = copy.deepcopy(current)
    branched["gain"] = 999
    h.push(current, branched)
    check("push جديد بعد undo يمسح redo", not h.can_redo
          and h.undo_step(branched) == current)

    # ------------------------------------------ 2) إعادة فتح من القرص
    h2 = adv.PersistentHistory(pp, cap=50)
    raw = read_json(pp + ".history.json")
    check("إعادة فتح: صيغة delta/1 وقيود دلتا وبصمة مطابقة",
          raw.get("history_format") == "delta/1"
          and all("d" in e for e in raw["undo"] + raw["redo"])
          and h2.matches(current) and h2.can_undo)
    check("إعادة فتح: undo بعدها يطابق المرجع",
          h2.peek_undo(current) == states[-3]
          and h2.undo_step(current) == states[-3])

# ------------------------------------------------ 3) هجرة ملف لقطات قديم
with tempfile.TemporaryDirectory() as td:
    pp = os.path.join(td, "قديم.json")
    legacy = {"schema": adv.HISTORY_SCHEMA, "project": pp,
              "undo": states[:5], "redo": [],
              "last_hash": adv._hash_dict(states[5]), "cap": 50}
    with open(pp + ".history.json", "w", encoding="utf-8") as f:
        json.dump(legacy, f, ensure_ascii=False)
    h = adv.PersistentHistory(pp)
    check("هجرة قديم: كل القيود إلا القمة دلتا والقمة لقطة واحدة",
          all("d" in e for e in h.undo[:-1]) and "s" in h.undo[-1]
          and h.matches(states[5]))
    check("هجرة قديم: قيود غير القمة بلا بصمة هدف (لا 49 بصمة عند الفتح)",
          all("h" not in e for e in h.undo[:-1]))
    cur = h.undo_step(states[5])
    diverged = copy.deepcopy(cur)
    diverged["name"] = "خارجي"
    check("هجرة قديم: انحراف بعد أول undo يُرفض بسلسلة last_hash",
          cur == states[4] and raises(lambda: h.undo_step(diverged))
          and h.can_undo)
    cur, ok = states[4], True
    for expected in reversed(states[:4]):
        cur = h.undo_step(cur)
        ok = ok and cur == expected
    raw = read_json(pp + ".history.json")
    check("هجرة قديم: undo كامل يطابق المرجع والملف صار delta/1",
          ok and raw.get("history_format") == "delta/1"
          and all("d" in e for e in raw["undo"] + raw["redo"]))

# ------------------------------------------------ 4) تعديل خارجي وبصمة
with tempfile.TemporaryDirectory() as td:
    pp = os.path.join(td, "مشروع.json")
    h = adv.PersistentHistory(pp)
    h.push(states[0], states[1])
    diverged = copy.deepcopy(states[1])
    diverged["name"] = "عُدّل خارجيًا"          # حقل لا تمسّه الدلتا
    check("تعديل خارجي: matches تكشفه وundo يُرفض بلا تغيير المكدس",
          h.matches(diverged) is False
          and raises(lambda: h.undo_step(diverged))
          and h.can_undo and not h.can_redo)
    touched = copy.deepcopy(states[1])
    touched["timeline"]["tracks"][0]["clips"][0]["start"] = 777.0
    check("اختلاف في الحقل الممسوس فقط: undo يستعيد الهدف حرفيًا",
          h.undo_step(touched) == states[0])

# ------------------------------------------------ 5) سقف + push بلا after
with tempfile.TemporaryDirectory() as td:
    pp = os.path.join(td, "مشروع.json")
    h = adv.PersistentHistory(pp, cap=3)
    h.push({"v": 0})                            # بلا after: قيد لقطة
    for i in range(1, 6):
        h.push({"v": i}, {"v": i + 1})
    cur, seen = {"v": 6}, []
    while h.can_undo:
        cur = h.undo_step(cur)
        seen.append(cur["v"])
    check("سقف 3: أقدم القيود تُطرد والباقي متسلسل صحيح",
          seen == [5, 4, 3], f"seen={seen}")

# ------------------------------------------------ 6) ملف تالف
with tempfile.TemporaryDirectory() as td:
    pp = os.path.join(td, "مشروع.json")
    with open(pp + ".history.json", "w", encoding="utf-8") as f:
        json.dump({"schema": adv.HISTORY_SCHEMA,
                   "history_format": "delta/1",
                   "undo": [{"d": "ليست قائمة"}], "redo": []}, f)
    h = adv.PersistentHistory(pp)
    bad = [n for n in os.listdir(td) if ".bad-" in n]
    check("قيد دلتا تالف: يُنقل .bad وتحذير وتاريخ فارغ",
          bool(bad) and h.warning and not h.can_undo)

# ------------------------------------------------ 7) مشروع كبير: حجم الملف
with tempfile.TemporaryDirectory() as td:
    pp = os.path.join(td, "كبير.json")
    data = scale.build_project_dict(1000, 16)
    h = adv.PersistentHistory(pp, cap=50)
    cur = data
    for i in range(50):
        nxt = copy.deepcopy(cur)
        nxt["timeline"]["tracks"][0]["clips"][0]["timeline_start"] = \
            5000.0 + i
        h.push(cur, nxt)
        cur = nxt
    hist_bytes = os.path.getsize(pp + ".history.json")
    legacy_bytes = 50 * len(json.dumps(
        data, ensure_ascii=False).encode("utf-8"))
    check("1000 كليب ×50 تحريرًا: ملف دلتا أصغر من 1% من اللقطات",
          hist_bytes < legacy_bytes // 100,
          f"delta={hist_bytes} legacy≈{legacy_bytes}")
    h2 = adv.PersistentHistory(pp, cap=50)
    ok = True
    for i in reversed(range(50)):
        cur = h2.undo_step(cur)
        want = 5000.0 + i - 1 if i else \
            data["timeline"]["tracks"][0]["clips"][0]["timeline_start"]
        got = cur["timeline"]["tracks"][0]["clips"][0]["timeline_start"]
        ok = ok and got == want
    check("1000 كليب: undo خمسين خطوة بعد إعادة فتح يطابق المرجع", ok)

# ------------------------------------------------ 8) UiState فعلي + إعادة فتح
with tempfile.TemporaryDirectory() as td:
    pp = os.path.join(td, "مشروع.json")
    with open(pp, "w", encoding="utf-8") as f:
        json.dump(scale.build_project_dict(200, 8), f,
                  ensure_ascii=False, indent=2)
    kw = dict(base_dir=td, projects_dir=td,
              diag_notes_path=os.path.join(td, "تشخيص.json"),
              legacy_notes_path=os.path.join(td, "قديم.json"),
              legacy_project_path=os.path.join(td, "قديم-مشروع.json"))
    st = prog.UiState(pp, os.path.join(td, "ناتج"), **kw)
    snapshots = [st.project.to_dict()]
    st.edit({"op": "move", "clip_id": "كليب-199", "start": 90000.0})
    snapshots.append(st.project.to_dict())
    st.edit({"op": "split", "clip_id": "كليب-0", "at": 1.0})
    snapshots.append(st.project.to_dict())
    st.edit({"op": "delete", "clip_id": "كليب-5"})
    snapshots.append(st.project.to_dict())
    hist_bytes = os.path.getsize(pp + ".history.json")
    proj_bytes = os.path.getsize(pp)
    check("UiState 200 كليب: ملف التاريخ أصغر من ملف مشروع واحد",
          hist_bytes < proj_bytes,
          f"history={hist_bytes} project={proj_bytes}")
    st2 = prog.UiState(pp, os.path.join(td, "ناتج2"), **kw)   # إعادة فتح
    ok = st2.project.to_dict() == snapshots[-1]
    for expected in reversed(snapshots[:-1]):
        st2.edit({"op": "undo"})
        ok = ok and st2.project.to_dict() == expected
    for expected in snapshots[1:]:
        st2.edit({"op": "redo"})
        ok = ok and st2.project.to_dict() == expected
    check("UiState: undo/redo متعدد بعد إعادة فتح يطابق اللقطات", ok)
    # تعديل خارجي على ملف المشروع ثم إعادة فتح: تحذير + رفض undo
    data = read_json(pp)
    data["name"] = "تعديل خارجي"
    with open(pp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    st3 = prog.UiState(pp, os.path.join(td, "ناتج3"), **kw)
    warned = any("خارج البرنامج" in w for w in st3.warnings)
    before_disk = open(pp, encoding="utf-8").read()
    refused = raises(lambda: st3.edit({"op": "undo"}))
    check("UiState: تعديل خارجي يُحذَّر منه وundo يُرفض والملف كما هو",
          warned and refused
          and open(pp, encoding="utf-8").read() == before_disk)

# -------------------------------------- نسخ JSON سريع (حد 2000 كليب)
_src = {"a": [1, 1.5, "نص", True, None, {"b": [2]}], "c": {"d": []}}
_copied = adv._json_deepcopy(_src)
_copied["a"][5]["b"].append(99)
_copied["c"]["d"].append(1)
check("_json_deepcopy: مساوٍ ومعزول عن الأصل كdeepcopy",
      adv._json_deepcopy(_src) == copy.deepcopy(_src)
      and _src["a"][5]["b"] == [2] and _src["c"]["d"] == [])
check("_json_deepcopy: نوع غير JSON يرجع لdeepcopy",
      adv._json_deepcopy({"t": (1, [2])}) == {"t": (1, [2])})
import hashlib as _hashlib
_sample = {"ب": [1, 1.0, "أ, ب: ج", {"z": None, "a": True}], "a": 2}
check("_hash_dict: بصمة مطابقة لصيغة dumps القائمة حرفيًا",
      adv._hash_dict(_sample) == _hashlib.sha256(json.dumps(
          _sample, ensure_ascii=False, sort_keys=True
      ).encode("utf-8")).hexdigest())
_cyclic = {}
_cyclic["self"] = _cyclic
check("_hash_dict: دورة ترفع ValueError كما قبل",
      raises(lambda: adv._hash_dict(_cyclic)))

# --------------------------- كاش بصمة push (عنق history.push عند 2000)
# الإصابة تعيد بصمة _hash_dict حرفيًا، والأنواع الملتبسة قيمتها
# (1/1.0/True و-0.0/0.0) لا تتشارك مدخلًا، وترتيب مفاتيح مختلف
# إخفاق آمن بنفس البصمة، وتعديل الحالة بعد push لا يفسد الكاش.
with tempfile.TemporaryDirectory(prefix="prompt04-pushcache-") as td:
    _h = adv.PersistentHistory(os.path.join(td, "مشروع.json"), cap=50)
    _s0 = {"name": "أ", "v": [1, 1.0, True, -0.0], "t": {"x": 1}}
    _s1 = {"name": "ب", "v": [1, 1.0, True, -0.0], "t": {"x": 2}}
    _h.push(_s0, _s1)
    _ok = (_h.undo[-1]["h"] == adv._hash_dict(_s0)
           and _h.last_hash == adv._hash_dict(_s1))
    _s1_before = copy.deepcopy(_s1)          # before التحرير التالي
    _s2 = {"name": "ج", "v": [2], "t": {"x": 3}}
    _h.push(_s1_before, _s2)                 # إصابة: بصمة _s1 من الكاش
    _ok = _ok and _h.undo[-1]["h"] == adv._hash_dict(_s1) \
        and _h.last_hash == adv._hash_dict(_s2)
    _s1["name"] = "عُدّلت بعد push"           # لا يفسد مفتاحًا منسوخًا
    _h.push(copy.deepcopy(_s2), copy.deepcopy(_s1_before))
    _ok = _ok and _h.last_hash == adv._hash_dict(_s1_before)
    check("كاش push: بصمات h/last_hash مطابقة _hash_dict في الإصابة",
          _ok)
    _amb = [{"a": 1}, {"a": 1.0}, {"a": True}, {"a": -0.0}, {"a": 0.0}]
    check("كاش push: 1/1.0/True/-0.0/0.0 بصمات متميزة كما _hash_dict",
          [_h._cached_hash(x) for x in _amb]
          == [adv._hash_dict(x) for x in _amb]
          and len({_h._cached_hash(x) for x in _amb}) == 5)
    check("كاش push: ترتيب مفاتيح مختلف نفس البصمة (إخفاق آمن)",
          _h._cached_hash({"b": 2, "a": 1})
          == _h._cached_hash({"a": 1, "b": 2})
          == adv._hash_dict({"a": 1, "b": 2}))
    _bad = {"a": {1, 2}}                     # marshal يقبله وJSON لا
    check("كاش push: set/dورة/كائن مخصص يرفع خطأ _hash_dict نفسه",
          raises(lambda: _h._cached_hash(_bad), TypeError)
          and raises(lambda: _h._cached_hash(_cyclic))
          and raises(lambda: _h._cached_hash({"a": object()}), TypeError)
          and len(_h._hash_cache) <= 4)
    # undo/redo فوق قيود كُتبت بالكاش: دلالات القائم كما هي
    _h2 = adv.PersistentHistory(os.path.join(td, "ثانٍ.json"), cap=50)
    _a, _b = {"v": [1, 2]}, {"v": [1, 9]}
    _h2.push(_a, _b)
    _h2.push(copy.deepcopy(_b), {"v": [7, 9]})
    check("كاش push: undo/redo وmatches فوق قيود الكاش سليمة",
          _h2.undo_step({"v": [7, 9]}) == _b and _h2.matches(_b)
          and _h2.redo_step(_b) == {"v": [7, 9]}
          and _h2.matches({"v": [7, 9]})
          and not _h2.matches({"v": [0, 0]}))

print(f"\n{sum(results)}/{len(results)} ناجح")
sys.exit(0 if all(results) else 1)

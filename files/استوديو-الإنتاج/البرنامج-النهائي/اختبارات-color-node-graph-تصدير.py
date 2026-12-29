#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات Color Node Graph للتصدير: صيغة حالة/payload واجهة
برنامج.py، تحقق صارم برفض مسمّى وصفر ناتج، هوية opt-in بلا
ملفات (None/الكل Bypass/محايد)، رياضيات بايثون مقابل
ColorNodeGraphLogic وColorCurvesLogic وColorWheelsLogic JS حرفية
مستخرجة بـnode من برنامج.py (تطبيع/حياد/جداول منحنيات/درجة
عجلات)، برهان بكسلي رقع معلومة عبر سلسلة ffmpeg كاملة مقابل
الصيغة النقية بسماحية معلنة ±5 (تكميم YUV)، ترتيب عقدتين
مفعّلتين يختلف عن عكسهما، إحلال ذري بلا كتابة فوق قائم وصوت
منسوخ ببصمة framemd5 وHDR مرفوض، وcrossfade_adjacent opt-in
(غائب/False حرفيًا بلا مفتاح، وTrue مزج مباشر بلا هوية).
التشغيل: python3 اختبارات-color-node-graph-تصدير.py"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "color_node_graph_export",
    os.path.join(HERE, "color-node-graph-تصدير.py"))
q = importlib.util.module_from_spec(_spec)
sys.modules["color_node_graph_export"] = q
_spec.loader.exec_module(q)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def rejects(name, spec, needle=""):
    try:
        q.color_node_graph_plan(spec)
    except q.Reject as e:
        check(name, needle in str(e), f"سبب غير متوقع: {e}")
        return
    check(name, False, "لم يُرفض")


TMP = tempfile.mkdtemp(prefix="color-node-graph-اختبار-")
GRADE1 = {"bright": 110, "contrast": 105, "sat": 120, "hue": 10,
          "wheels": {"lift": {"x": 0.2, "y": 0.1, "master": 5},
                     "gamma": {"x": 0, "y": 0, "master": -10},
                     "gain": {"x": 0, "y": 0, "master": 20},
                     "offset": {"x": -0.1, "y": 0.2, "master": 0}},
          "curves": {"y": [[0, 0], [0.5, 0.6], [1, 1]],
                     "r": [[0, 0.02], [1, 0.98]],
                     "g": [[0, 0], [1, 1]],
                     "b": [[0, 0], [0.25, 0.2], [1, 1]]}}
GRADE2 = {"bright": 95, "sat": 80, "hue": -15,
          "wheels": {"offset": {"x": 0, "y": 0, "master": 10}}}
SPEC = {"nodes": [{"id": "n1", "enabled": True, "grade": GRADE1},
                  {"id": "n2", "enabled": True, "grade": GRADE2},
                  {"id": "n3", "enabled": False,
                   "grade": {"bright": 150}}],
        "activeId": "n1", "seq": 3}
PAYLOAD = {"kind": "storynox-color-node-graph", "version": 1,
           "previewOnly": True, "activeId": "n1",
           "activeLabel": "01", "order": ["01", "02", "03"],
           "nodes": [dict(n, label=f"{i + 1:02d}", type="serial")
                     for i, n in enumerate(SPEC["nodes"])],
           "note": "عقد تلوين Serial للمعاينة"}

# ------------------------------------------------------------ خطة/هوية
plan = q.color_node_graph_plan(SPEC)
check("خطة حالة: مطبقة وسلسلة ومراحل معلنة",
      plan["applied"] and plan["chain"] == "01 ON > 02 ON > 03 BYPASS"
      and plan["stages"][0]["steps"] == ["sliders-linear", "saturate",
                                         "hue-rotate", "wheels",
                                         "curves-table17"]
      and plan["stages"][2]["applied"] is False
      and "colorchannelmixer" in plan["filter"]
      and "lutrgb" in plan["filter"])
check("payload الواجهة حرفيًا مقبول ونفس الخطة",
      q.color_node_graph_plan(PAYLOAD)["filter"] == plan["filter"])
check("JSON نصي مقبول ونفس الخطة",
      q.color_node_graph_plan(json.dumps(SPEC))["filter"]
      == plan["filter"])
for name, spec in (
        ("None", None),
        ("الكل Bypass", {"nodes": [{"id": "n1", "enabled": False,
                                    "grade": GRADE1}]}),
        ("محايد صريح", {"nodes": [{"id": "n1", "enabled": True,
                                   "grade": {}}]}),
        ("عقدتان محايدتان", {"nodes": [{"id": "a"}, {"id": "b"}]})):
    p = q.color_node_graph_plan(spec)
    check(f"هوية {name}: applied=False بلا فلتر",
          p["applied"] is False and p["identity"] and p["filter"] == "")

# ------------------------------------------------------------ رفض صارم
rejects("فارغ مرفوض", {}, "غير فارغ")
rejects("nodes فارغة مرفوضة", {"nodes": []}, "غير فارغة")
rejects("13 عقدة مرفوضة",
        {"nodes": [{"id": f"n{i}"} for i in range(13)]}, "سقف")
rejects("id مكرر مرفوض",
        {"nodes": [{"id": "n1"}, {"id": "n1"}]}, "مكرر")
rejects("id فارغ مرفوض", {"nodes": [{"id": ""}]}, "غير فارغ")
rejects("enabled غير bool مرفوض",
        {"nodes": [{"id": "n1", "enabled": 1}]}, "bool")
rejects("مفتاح عقدة مجهول مرفوض",
        {"nodes": [{"id": "n1", "parallel": True}]}, "مجهول")
rejects("label متناقضة مرفوضة",
        {"nodes": [{"id": "n1", "label": "02"}]}, "متناقضة")
rejects("type غير serial مرفوضة",
        {"nodes": [{"id": "n1", "type": "parallel"}]}, "serial")
rejects("activeId غائبة مرفوضة",
        {"nodes": [{"id": "n1"}], "activeId": "n9"}, "activeId")
rejects("kind غريب مرفوض", dict(PAYLOAD, kind="x"), "kind")
rejects("order متناقضة مرفوضة",
        dict(PAYLOAD, order=["02", "01", "03"]), "order")
rejects("activeLabel متناقضة مرفوضة",
        dict(PAYLOAD, activeLabel="02"), "activeLabel")
rejects("منزلق خارج النطاق مرفوض",
        {"nodes": [{"id": "n1", "grade": {"bright": 200}}]},
        "خارج [50,150]")
rejects("منزلق غير صحيح مرفوض",
        {"nodes": [{"id": "n1", "grade": {"sat": 100.5}}]},
        "عددًا صحيحًا")
rejects("hue خارج النطاق مرفوض",
        {"nodes": [{"id": "n1", "grade": {"hue": 90}}]},
        "خارج [-60,60]")
rejects("عجلة خارج القرص مرفوضة",
        {"nodes": [{"id": "n1", "grade": {
            "wheels": {"gain": {"x": 0.9, "y": 0.9, "master": 0}}}}]}, "قرص")
rejects("عجلة جزئية مرفوضة (فخ JS ‎-0.7071)",
        {"nodes": [{"id": "n1", "grade": {
            "wheels": {"gain": {"master": 20}}}}]}, "جزئية")
rejects("عجلة مجهولة مرفوضة",
        {"nodes": [{"id": "n1", "grade": {
            "wheels": {"shadow": {}}}}]}, "مجهولة")
rejects("منحنى بلا طرف x=1 مرفوض",
        {"nodes": [{"id": "n1", "grade": {
            "curves": {"y": [[0, 0], [0.9, 1]]}}}]}, "طرفاها")
rejects("منحنى نقاط متقاربة مرفوض",
        {"nodes": [{"id": "n1", "grade": {
            "curves": {"y": [[0, 0], [0.005, 0.5], [1, 1]]}}}]},
        "أقرب من 0.01")
rejects("منحنى 13 نقطة مرفوض",
        {"nodes": [{"id": "n1", "grade": {"curves": {
            "y": [[i / 12, i / 12] for i in range(13)]}}}]},
        "خارج [2,12]")
rejects("قناة منحنى مجهولة مرفوضة",
        {"nodes": [{"id": "n1", "grade": {
            "curves": {"a": [[0, 0], [1, 1]]}}}]}, "مجهولة")
rejects("JSON بمفتاح مكرر مرفوض",
        '{"nodes":[{"id":"n1","id":"n2"}]}', "مكرر")
rejects("JSON بثابت NaN مرفوض",
        '{"nodes":[{"id":"n1","grade":{"bright":NaN}}]}', "غير منتهٍ")
rejects("bool منزلق مرفوض",
        {"nodes": [{"id": "n1", "grade": {"bright": True}}]},
        "ليست عددًا")

# ------------------------------------------------- مطابقة JS بـnode
node = shutil.which("node")
if node:
    src = open(os.path.join(HERE, "برنامج.py"), encoding="utf-8").read()
    import re
    scripts = re.findall(r"<script>(.*?)</script>", src, re.S)

    def grab(marker, end_marker):
        for s in scripts:
            if marker in s:
                i = s.index(marker)
                j = s.index(end_marker, i) + len(end_marker)
                return s[i:j]
        return ""

    js = ("global.window={};"
          + grab("var ColorWheelsLogic=",
                 "window.__rzColorWheels=ColorWheelsLogic;")
          + grab("var ColorCurvesLogic=",
                 "window.__rzColorCurves=ColorCurvesLogic;")
          + grab("var ColorNodeGraphLogic=",
                 "window.__rzColorNodeGraphLogic=ColorNodeGraphLogic;")
          + """
var L=window.__rzColorNodeGraphLogic;
var spec=JSON.parse(process.argv[1]);
var st=L.normalizeState(spec);
var out={chain:L.chainSummary(st),hasGrade:L.hasGrade(st),
 neutral:st.nodes.map(function(n){return L.isNeutralGrade(n.grade)}),
 grades:st.nodes.map(function(n){return n.grade}),
 luts:window.__rzColorCurves.channelLuts(st.nodes[0].grade.curves,17),
 wheelsGrade:window.__rzColorWheels.grade(st.nodes[0].grade.wheels),
 svg:L.svgInner(st,{wheelsGrade:function(w){
   return window.__rzColorWheels.grade(w)},
  curvesLuts:function(c){
   return window.__rzColorCurves.channelLuts(c,17)}})};
console.log(JSON.stringify(out));""")
    r = subprocess.run([node, "-e", js, json.dumps(SPEC)],
                       capture_output=True, text=True)
    check("node يستخرج منطق العقد/المنحنيات/العجلات من برنامج.py",
          r.returncode == 0, r.stderr[:400])
    if r.returncode == 0:
        jsout = json.loads(r.stdout)
        check("سلسلة وحياد JS = بايثون",
              jsout["chain"] == plan["chain"] and jsout["hasGrade"]
              and jsout["neutral"] == [False, False, False])
        check("درجات منظّفة JS = بايثون حرفيًا",
              jsout["grades"] == [n["grade"] for n in plan["nodes"]],
              json.dumps(jsout["grades"])[:300])
        pyluts = q.channel_luts(plan["nodes"][0]["grade"]["curves"])
        check("جداول منحنيات 17 JS = بايثون حرفيًا",
              jsout["luts"] == pyluts)
        pygrade = q.grade_from_wheels(
            plan["nodes"][0]["grade"]["wheels"])
        check("درجة عجلات JS = بايثون حرفيًا",
              jsout["wheelsGrade"] == pygrade)
        check("svgInner JS فيه مراحل العقدتين المفعّلتين فقط",
              jsout["svg"].count("feColorMatrix") == 4
              and jsout["svg"].count("feComponentTransfer") >= 4)
else:
    check("node متاح لمطابقة JS", False, "node غير متاح")

# ------------------------------------------------- ترتيب العقد مهم
fwd = q.transform_rgb((128, 64, 32), plan["nodes"])
rev_spec = {"nodes": [SPEC["nodes"][1], SPEC["nodes"][0]]}
rev = q.transform_rgb((128, 64, 32),
                      q.color_node_graph_plan(rev_spec)["nodes"])
check("ترتيب Serial مؤثر (عكس العقدتين يغيّر البكسل)",
      max(abs(a - b) for a, b in zip(fwd, rev)) > 1.0,
      f"{fwd} vs {rev}")
check("Bypass لا يغيّر البكسل",
      q.transform_rgb((10, 200, 90),
                      q.color_node_graph_plan(
                          {"nodes": [{"id": "n1", "enabled": False,
                                      "grade": GRADE1}]})["nodes"])
      == (10.0, 200.0, 90.0))

# ------------------------------------------------- ملف ffmpeg فعلي
PATCHES = [(128, 64, 32), (40, 160, 90), (200, 190, 170),
           (20, 30, 120)]


def make_src(path, hdr=False):
    w, h = 192, 128
    frame = bytearray()
    for y in range(h):
        for x in range(w):
            frame += bytes(PATCHES[(y >= h // 2) * 2 + (x >= w // 2)])
    vf = ("scale=in_range=pc:out_range=tv:out_color_matrix=bt709,"
          "format=yuv420p")
    if hdr:
        vf = ("scale=in_range=pc:out_range=tv:"
              "out_color_matrix=bt2020,format=yuv420p10le,"
              "setparams=range=limited:color_primaries=bt2020"
              ":color_trc=smpte2084:colorspace=bt2020nc")
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
           "-r", "10", "-i", "-",
           "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
           "-t", "0.5", "-vf", vf, "-c:v", "libx264", "-crf", "10",
           "-color_primaries", "bt2020" if hdr else "bt709",
           "-colorspace", "bt2020nc" if hdr else "bt709",
           "-color_range", "tv",
           "-color_trc", "smpte2084" if hdr else "bt709",
           "-c:a", "aac", "-shortest", path]
    subprocess.run(cmd, input=bytes(frame) * 5, check=True,
                   capture_output=True)


def patch_centers(path):
    w, h = 192, 128
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1",
         "-vf", "scale=in_range=tv:out_range=pc:"
                "in_color_matrix=bt709:out_color_matrix=bt709,"
         "format=rgb24", "-f", "rawvideo", "-"],
        capture_output=True, check=True)
    data = r.stdout
    out = []
    for cy, cx in ((h // 4, w // 4), (h // 4, 3 * w // 4),
                   (3 * h // 4, w // 4), (3 * h // 4, 3 * w // 4)):
        i = (cy * w + cx) * 3
        out.append(tuple(data[i:i + 3]))
    return out


def audio_md5(path):
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-map", "0:a",
         "-f", "framemd5", "-"], capture_output=True, text=True)
    return hashlib.sha256(r.stdout.encode()).hexdigest()


src = os.path.join(TMP, "src.mp4")
make_src(src)
before = patch_centers(src)
dst = os.path.join(TMP, "dst.mp4")
rep = q.apply_color_node_graph(src, dst, SPEC, preset="veryfast")
after = patch_centers(dst)
expected = [q.transform_rgb(p, plan["nodes"]) for p in before]
errs = [max(abs(a - e) for a, e in zip(got, exp))
        for got, exp in zip(after, expected)]
check("برهان بكسل: 4 رقع بعد عقدتين ضمن ±5 من الصيغة النقية",
      rep["applied"] and os.path.isfile(dst) and max(errs) <= 5,
      f"before={before} after={after} expected={expected} errs={errs}")
check("صوت منسوخ حرفيًا (framemd5 مطابق)",
      rep["audio"] == "copy" and audio_md5(src) == audio_md5(dst))
check("لا tmp متبقٍّ بعد التطبيق",
      not [f for f in os.listdir(TMP) if f.startswith(".عقد")])

# هوية: لا ملفات ولا لمس
src_hash = hashlib.sha256(open(src, "rb").read()).hexdigest()
listing = sorted(os.listdir(TMP))
id_dst = os.path.join(TMP, "identity.mp4")
rep_id = q.apply_color_node_graph(
    src, id_dst, {"nodes": [{"id": "n1", "enabled": False,
                             "grade": GRADE1}]})
check("هوية تطبيق: بلا ناتج وبلا لمس المصدر أو المجلد",
      rep_id["applied"] is False and not os.path.exists(id_dst)
      and sorted(os.listdir(TMP)) == listing
      and hashlib.sha256(open(src, "rb").read()).hexdigest()
      == src_hash)

# رفض بصفر ناتج: spec فاسد وdst قائم وHDR
bad_dst = os.path.join(TMP, "bad.mp4")
try:
    q.apply_color_node_graph(src, bad_dst,
                             {"nodes": [{"id": "n1", "grade":
                                         {"bright": 999}}]})
    check("spec فاسد عند التطبيق مرفوض", False)
except q.Reject as e:
    check("spec فاسد عند التطبيق مرفوض بصفر ناتج",
          "خارج" in str(e) and not os.path.exists(bad_dst))
try:
    q.apply_color_node_graph(src, dst, SPEC)
    check("dst قائم مرفوض", False)
except q.Reject as e:
    check("dst قائم مرفوض ولا يُكتب فوقه",
          "لا يُكتب فوقه" in str(e)
          and patch_centers(dst) == after)
hdr_src = os.path.join(TMP, "hdr.mp4")
make_src(hdr_src, hdr=True)
hdr_dst = os.path.join(TMP, "hdr-out.mp4")
try:
    q.apply_color_node_graph(hdr_src, hdr_dst, SPEC)
    check("HDR مرفوض", False)
except q.Reject as e:
    check("HDR مرفوض مسمّى بصفر ناتج",
          "HDR" in str(e) and not os.path.exists(hdr_dst))

# تطبيق في المكان ذريًا
inplace = os.path.join(TMP, "inplace.mp4")
shutil.copyfile(src, inplace)
rep_in = q.apply_color_node_graph_file(inplace, SPEC,
                                       preset="veryfast")
check("تطبيق في المكان: نفس البكسل المتوقع وبلا tmp",
      rep_in["applied"] and patch_centers(inplace) == after
      and not [f for f in os.listdir(TMP) if f.startswith(".عقد")])

# CLI خطة
cli = subprocess.run(
    [sys.executable, os.path.join(HERE, "color-node-graph-تصدير.py"),
     "خطة", "--spec-json", json.dumps(SPEC)],
    capture_output=True, text=True)
check("CLI خطة يخرج 0 بخطة مطبقة",
      cli.returncode == 0
      and json.loads(cli.stdout)["applied"] is True)
cli_bad = subprocess.run(
    [sys.executable, os.path.join(HERE, "color-node-graph-تصدير.py"),
     "خطة", "--spec-json", '{"nodes":[]}'],
    capture_output=True, text=True)
check("CLI رفض يخرج 2 بسبب مسمّى",
      cli_bad.returncode == 2 and "error" in cli_bad.stdout)

# ------------------------------------------------- ربط قانوني فعلي
_prog_spec = importlib.util.spec_from_file_location(
    "prog_cng_wire", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(_prog_spec)
sys.modules["prog_cng_wire"] = prog
_prog_spec.loader.exec_module(prog)
NG = {"nodes": [{"id": "n1", "enabled": True,
                 "grade": {"bright": 120, "sat": 130}}]}
wire_tmp = os.path.join(TMP, "wire")
os.makedirs(wire_tmp)
for _f in ("خام-صغير.mp4", "بطاقة-باب.png"):
    shutil.copy(os.path.join(HERE, "عينة", _f),
                os.path.join(wire_tmp, _f))
_proj = read_json(os.path.join(HERE, "عينة", "مشروع-صغير.json"))
for _t in _proj["timeline"]["tracks"]:
    _t["clips"] = [c for c in _t["clips"] if c.get("kind") != "text"]
    for _c in _t["clips"]:
        if _c.get("kind") == "video":
            _c["duration"] = 1.0
            _c["source_out"] = 1.0
_proj_path = os.path.join(wire_tmp, "مشروع.json")
json.dump(_proj, open(_proj_path, "w", encoding="utf-8"),
          ensure_ascii=False)
try:
    prog.export_project_file(
        _proj_path, os.path.join(wire_tmp, "out-conflict"),
        color_node_graph=NG,
        color_wheels={"gain": {"x": 0, "y": 0, "master": 20}})
    check("تعارض عقد+عجلات مرفوض قبل الرندر", False)
except ValueError as e:
    check("تعارض عقد+عجلات مرفوض قبل الرندر بصفر ناتج",
          "مرتين" in str(e)
          and not os.path.exists(os.path.join(wire_tmp,
                                              "out-conflict")))
try:
    prog.export_project_file(
        os.path.join(HERE, "عينة", "مشروع-صغير.json"),
        os.path.join(wire_tmp, "out-cap"), color_node_graph=NG)
    check("كابشن ثابت محروق مرفوض قبل الرندر", False)
except ValueError as e:
    check("كابشن ثابت محروق مرفوض قبل الرندر بصفر ناتج",
          "كابشن ثابت" in str(e)
          and not os.path.exists(os.path.join(wire_tmp, "out-cap")))
_summ = prog.export_project_file(
    _proj_path, os.path.join(wire_tmp, "out"),
    color_node_graph=NG, preset="veryfast")
check("تصدير قانوني فعلي: ملخص color_node_graph مطبق ونهائي موجود "
      "(ok قد يحجبه sign-off بوابات معلن لا مرحلة العقد)",
      _summ["color_node_graph"]["applied"] is True
      and _summ["color_node_graph"]["chain"] == "01 ON"
      and os.path.isfile(_summ["final"]))
_html = prog.HTML
check("واجهة: مفتاح opt-in مطفأ وrefresh وجسم تصدير موصول",
      all(x in _html for x in (
          "rzColorNodeGraphExportToggle",
          "__rzRefreshColorNodeGraphExport",
          "color_node_graph:(window.__rzRefreshColorNodeGraphExport",
          "تطبيق عقد التلوين على التصدير (opt-in، "
          "كل كليب في نافذته فقط)"))
      and 'id="rzColorNodeGraphExportToggle" checked' not in _html
      and "قريبًا" not in _html)

# ------------------------------------------------- لكل كليب في نافذته
NG_A = {"nodes": [{"id": "n1", "enabled": True,
                   "grade": {"bright": 120, "sat": 130}}]}
NG_B = {"nodes": [{"id": "n1", "enabled": True,
                   "grade": {"hue": -30, "contrast": 110}},
                  {"id": "n2", "enabled": False,
                   "grade": {"bright": 150}}]}
CLIPS = {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": NG_A},
    {"clip": "b", "start": 1, "end": 2, "state": NG_B}]}
cp = q.color_node_graph_plan(CLIPS)
check("خطة clips: مطبقة غير legacy وسلسلة لكل كليب وsummary",
      cp["applied"] and cp["legacy"] is False
      and cp["spec_format"] == "clips"
      and cp["summary"]["clips"] == 2
      and cp["summary"]["applied_clips"] == 2
      and "a[0-1]: 01 ON" in cp["chain"]
      and "b[1-2]: 01 ON > 02 BYPASS" in cp["chain"]
      and q.color_node_graph_plan(json.dumps(CLIPS))["chain"]
      == cp["chain"])
check("خطة قديمة: legacy=True وسلسلتها حرفيًا core_filter",
      plan["legacy"] is True and plan["clips"] == []
      and plan["filter"] == q.core_filter(plan["nodes"]))
for name, spec, needle in (
        ("خلط clips مع nodes", dict(CLIPS, nodes=[]), "خلط"),
        ("مفتاح مجهول بجانب clips", dict(CLIPS, x=1), "مجهولة"),
        ("clips ليست قائمة", {"clips": {}}, "ليست قائمة"),
        ("65 كليبًا", {"clips": [
            {"clip": f"c{i}", "start": i, "end": i + 0.5,
             "state": None} for i in range(65)]}, "حد 64"),
        ("معرف مكرر", {"clips": [
            {"clip": "a", "start": 0, "end": 1, "state": None},
            {"clip": "a", "start": 1, "end": 2, "state": None}]},
         "مكرر"),
        ("مفتاح كليب مجهول", {"clips": [
            {"clip": "a", "start": 0, "end": 1, "state": None,
             "x": 1}]}, "مجهولة"),
        ("نافذة فارغة", {"clips": [
            {"clip": "a", "start": 1, "end": 1, "state": None}]},
         "فارغة"),
        ("start سالب", {"clips": [
            {"clip": "a", "start": -1, "end": 1, "state": None}]},
         "خارج [0,86400]"),
        ("end غير منتهٍ", {"clips": [
            {"clip": "a", "start": 0, "end": float("inf"),
             "state": None}]}, "غير منتهية"),
        ("نوافذ متداخلة", {"clips": [
            {"clip": "a", "start": 0, "end": 2, "state": None},
            {"clip": "b", "start": 1, "end": 3, "state": None}]},
         "متداخلة"),
        ("حالة كليب فاسدة باسمه", {"clips": [
            {"clip": "a", "start": 0, "end": 1, "state": {
                "nodes": [{"id": "n1",
                           "grade": {"bright": 999}}]}}]},
         "a: ")):
    rejects(f"clips {name} مرفوض", spec, needle)


def make_src3(path):
    w, h = 192, 128
    frame = bytearray()
    for y in range(h):
        for x in range(w):
            frame += bytes(PATCHES[(y >= h // 2) * 2 + (x >= w // 2)])
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
           "-r", "10", "-i", "-",
           "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
           "-t", "3", "-vf",
           "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,"
           "format=yuv420p",
           "-c:v", "libx264", "-crf", "10",
           "-color_primaries", "bt709", "-colorspace", "bt709",
           "-color_range", "tv", "-color_trc", "bt709",
           "-c:a", "aac", "-shortest", path]
    subprocess.run(cmd, input=bytes(frame) * 30, check=True,
                   capture_output=True)


def patch_centers_at(path, t):
    w, h = 192, 128
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(t), "-i", path,
         "-frames:v", "1",
         "-vf", "scale=in_range=tv:out_range=pc:"
                "in_color_matrix=bt709:out_color_matrix=bt709,"
         "format=rgb24", "-f", "rawvideo", "-"],
        capture_output=True, check=True)
    data = r.stdout
    return [tuple(data[((cy) * w + cx) * 3:((cy) * w + cx) * 3 + 3])
            for cy, cx in ((h // 4, w // 4), (h // 4, 3 * w // 4),
                           (3 * h // 4, w // 4),
                           (3 * h // 4, 3 * w // 4))]


src3 = os.path.join(TMP, "src3.mp4")
make_src3(src3)
base3 = patch_centers_at(src3, 2.5)
# هوية clips: الكل محايد/None بلا ملفات ولا لمس
listing3 = sorted(os.listdir(TMP))
id3 = os.path.join(TMP, "clips-identity.mp4")
rep_id3 = q.apply_color_node_graph(src3, id3, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": None},
    {"clip": "b", "start": 1, "end": 2,
     "state": {"nodes": [{"id": "n1", "enabled": False,
                          "grade": GRADE1}]}}]})
check("هوية clips: applied=False بلا ناتج وبلا لمس المجلد",
      rep_id3["applied"] is False and not os.path.exists(id3)
      and sorted(os.listdir(TMP)) == listing3)
# برهان بكسل: A في [0,1] وB في [1,2] وفجوة [2,3] هوية
dst3 = os.path.join(TMP, "clips-out.mp4")
rep3 = q.apply_color_node_graph(src3, dst3, CLIPS,
                                preset="veryfast")
exp_a = [q.transform_rgb(p, cp["clips"][0]["nodes"]) for p in base3]
exp_b = [q.transform_rgb(p, cp["clips"][1]["nodes"]) for p in base3]
got_a = patch_centers_at(dst3, 0.5)
got_b = patch_centers_at(dst3, 1.5)
got_gap = patch_centers_at(dst3, 2.5)
err_a = max(max(abs(x - y) for x, y in zip(g, e))
            for g, e in zip(got_a, exp_a))
err_b = max(max(abs(x - y) for x, y in zip(g, e))
            for g, e in zip(got_b, exp_b))
err_gap = max(max(abs(x - y) for x, y in zip(g, e))
              for g, e in zip(got_gap, base3))
check("برهان بكسل clips: A وB كلٌّ في نافذته ضمن ±5 من الصيغة",
      rep3["applied"] and err_a <= 5 and err_b <= 5,
      f"err_a={err_a} err_b={err_b} got_a={got_a} got_b={got_b}")
check("برهان بكسل clips: الفجوة خارج النوافذ هوية ضمن ±3",
      err_gap <= 3, f"err_gap={err_gap} gap={got_gap} base={base3}")
check("clips: A تختلف عن B وعن الفجوة فعلًا (لا سلسلة عالمية)",
      max(abs(x - y) for g, e in zip(got_a, got_b)
          for x, y in zip(g, e)) > 5
      and max(abs(x - y) for g, e in zip(got_a, got_gap)
              for x, y in zip(g, e)) > 5)
_probe3 = json.loads(subprocess.run(
    ["ffprobe", "-v", "error", "-show_streams", "-show_format",
     "-of", "json", dst3], capture_output=True, text=True,
    check=True).stdout)
_v3 = [s for s in _probe3["streams"]
       if s["codec_type"] == "video"][0]
check("clips ffprobe: مدة ~3ث و30 إطارًا ووسوم bt709 وصوت copy",
      abs(float(_probe3["format"]["duration"]) - 3.0) < 0.15
      and _v3.get("nb_frames") == "30"
      and _v3.get("color_space") == "bt709"
      and rep3["audio"] == "copy"
      and audio_md5(src3) == audio_md5(dst3)
      and rep3["summary"]["segments"] == [
          {"start": 0.0, "end": 1.0, "clip": "a",
           "rendered": True},
          {"start": 1.0, "end": 2.0, "clip": "b",
           "rendered": True},
          {"start": 2.0, "end": 3.0, "clip": None,
           "rendered": False}]
      and not [f for f in os.listdir(TMP)
               if f.startswith(".عقد")],
      json.dumps(_probe3["format"])[:200])
# رفض تطبيق clips بصفر ناتج: start بعد المدة ونافذة أضيق من إطار
for name, spec, needle in (
        ("start عند/بعد المدة", {"clips": [
            {"clip": "a", "start": 3, "end": 4, "state": NG_A}]},
         "عند/بعد مدة"),
        ("نافذة أضيق من إطار", {"clips": [
            {"clip": "a", "start": 0.01, "end": 0.04,
             "state": NG_A}]}, "أضيق من إطار")):
    bad3 = os.path.join(TMP, "clips-bad.mp4")
    try:
        q.apply_color_node_graph(src3, bad3, spec,
                                 preset="veryfast")
        check(f"clips {name} مرفوض", False)
    except q.Reject as e:
        check(f"clips {name} مرفوض مسمّى بصفر ناتج",
              needle in str(e) and not os.path.exists(bad3))
# end متجاوز يُقص وحد غير مصطف يُقرّب، بتحذيرين مسمّيين
dst3b = os.path.join(TMP, "clips-clip-end.mp4")
rep3b = q.apply_color_node_graph(src3, dst3b, {"clips": [
    {"clip": "a", "start": 0.55, "end": 99, "state": NG_A}]},
    preset="veryfast")
check("clips: end متجاوز قُص وstart غير مصطف قُرّب بتحذيرين",
      rep3b["applied"]
      and any("يتجاوز مدة البرنامج" in w
              for w in rep3b["warnings"])
      and any("غير مصطف" in w for w in rep3b["warnings"])
      and rep3b["summary"]["windows"][0]["start"] == 0.6
      and rep3b["summary"]["windows"][0]["end"] == 3.0,
      json.dumps(rep3b["warnings"], ensure_ascii=False))
# مكافأة: نافذة كاملة واحدة = القديمة بكسليًا ضمن ±2
dst3c = os.path.join(TMP, "clips-full.mp4")
q.apply_color_node_graph(src3, dst3c, {"clips": [
    {"clip": "a", "start": 0, "end": 3, "state": NG_A}]},
    preset="veryfast")
dst3d = os.path.join(TMP, "legacy-full.mp4")
q.apply_color_node_graph(src3, dst3d, NG_A, preset="veryfast")
check("clips نافذة كاملة = القديمة بكسليًا ضمن ±2",
      max(abs(x - y)
          for g, e in zip(patch_centers_at(dst3c, 1.5),
                          patch_centers_at(dst3d, 1.5))
          for x, y in zip(g, e)) <= 2)


# crossfade حدود النوافذ opt-in: غائب/صفر = قطع صلب حرفيًا،
# و400ms منحدر smoothstep مقاس بكسلًا (مرآة عجلات التلوين)
for _bad in (-1, 501, True, "50", float("nan"), float("inf"), None):
    rejects(f"crossfade_ms مرفوضة {_bad!r}",
            {"clips": [], "crossfade_ms": _bad}, "crossfade_ms")
rejects("crossfade_ms بلا clips تُرفض",
        {"crossfade_ms": 50}, "بلا clips")
rejects("crossfade_ms مع صيغة قديمة تُرفض",
        dict(NG_A, crossfade_ms=50), "بلا clips")
rejects("crossfade_ms JSON بلا clips تُرفض",
        '{"crossfade_ms":50}', "بلا clips")
check("crossfade خطة: 50 مقبولة وغائبة/صفر صفر وsummary يحملها",
      q.color_node_graph_plan({"clips": [], "crossfade_ms": 50})
      ["crossfade_ms"] == 50
      and q.color_node_graph_plan({"clips": []})["crossfade_ms"] == 0
      and q.color_node_graph_plan({"clips": [], "crossfade_ms": 0})
      ["crossfade_ms"] == 0
      and q.color_node_graph_plan({"clips": [], "crossfade_ms": 50})
      ["summary"]["crossfade_ms"] == 50)
_color3 = {"matrix": "bt709", "range": "tv", "pix_fmt": "yuv420p"}
_g_absent = q._clips_graph(q.color_node_graph_plan(CLIPS),
                           _color3, 10.0, 3.0, 30)[0]
_g_zero = q._clips_graph(
    q.color_node_graph_plan({**CLIPS, "crossfade_ms": 0}),
    _color3, 10.0, 3.0, 30)[0]
check("crossfade غائب/صفر: الغراف القائم حرفيًا بلا fade/overlay",
      _g_absent == _g_zero and "fade" not in _g_absent
      and "overlay" not in _g_absent)


def _framemd5(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path,
                        "-map", "0:v", "-f", "framemd5", "-"],
                       capture_output=True, text=True)
    return [ln.split(",")[-1].strip()
            for ln in r.stdout.splitlines()
            if ln and not ln.startswith("#")]


_dst_a = os.path.join(TMP, "xf-غائب.mp4")
_dst_z = os.path.join(TMP, "xf-صفر.mp4")
q.apply_color_node_graph(src3, _dst_a, CLIPS, preset="veryfast")
q.apply_color_node_graph(src3, _dst_z,
                         {**CLIPS, "crossfade_ms": 0},
                         preset="veryfast")
check("crossfade غائب/صفر: framemd5 حرفي و30 إطارًا",
      _framemd5(_dst_a) == _framemd5(_dst_z)
      and len(_framemd5(_dst_a)) == 30)
_NG_XF = {"nodes": [{"id": "n1", "enabled": True,
                     "grade": {"bright": 150}}]}
_spec_xf = {"clips": [{"clip": "a", "start": 1, "end": 2,
                       "state": _NG_XF}],
            "crossfade_ms": 400}
_dst_xf = os.path.join(TMP, "xf-400.mp4")
_rep_xf = q.apply_color_node_graph(src3, _dst_xf, _spec_xf,
                                   preset="veryfast")
_exp_xf = [q.transform_rgb(px, _rep_xf["clips"][0]["nodes"])
           for px in base3]


def _ratio(n):
    # استخراج برقم الإطار (البحث الزمني -ss ينزاح إطارًا هنا)
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", _dst_xf, "-vf",
         f"select='eq(n\\,{n})',"
         "scale=in_range=tv:out_range=pc:"
         "in_color_matrix=bt709:out_color_matrix=bt709,"
         "format=rgb24", "-frames:v", "1",
         "-fps_mode", "passthrough", "-f", "rawvideo", "-"],
        capture_output=True, check=True)
    d, w, h = r.stdout, 192, 128
    got = [tuple(d[((cy) * w + cx) * 3:((cy) * w + cx) * 3 + 3])
           for cy, cx in ((h // 4, w // 4), (h // 4, 3 * w // 4),
                          (3 * h // 4, w // 4),
                          (3 * h // 4, 3 * w // 4))]
    vals = [(got[i][c] - base3[i][c])
            / (_exp_xf[i][c] - base3[i][c])
            for i in range(4) for c in range(3)
            if abs(_exp_xf[i][c] - base3[i][c]) > 20]
    return sum(vals) / len(vals)


_r = {n: _ratio(n) for n in (5, 10, 11, 12, 13, 14, 15, 19, 25)}
print("crossfade مقاس نسب:", {n: round(v, 3) for n, v in _r.items()})
check("crossfade 400ms: حافة≈هوية ومنحدر smoothstep صاعد مقاس",
      abs(_r[10] - 0.043) <= 0.08 and abs(_r[11] - 0.316) <= 0.10
      and abs(_r[12] - 0.684) <= 0.10 and abs(_r[13] - 0.957) <= 0.08
      and _r[10] < _r[11] < _r[12] < _r[13], str(_r))
check("crossfade 400ms: وسط كامل وفجوتان هوية ومدة/صوت/تقرير",
      abs(_r[14] - 1.0) <= 0.08 and abs(_r[15] - 1.0) <= 0.08
      and abs(_r[19] - 0.043) <= 0.08
      and abs(_r[5]) <= 0.08 and abs(_r[25]) <= 0.08
      and len(_framemd5(_dst_xf)) == 30
      and audio_md5(src3) == audio_md5(_dst_xf)
      and _rep_xf["summary"]["crossfade_ms"] == 400
      and "crossfade 400ms" in _rep_xf["note"], str(_r))
_sentinel_xf = os.path.join(TMP, "xf-قائم.mp4")
with open(_sentinel_xf, "wb") as fh:
    fh.write(b"sentinel-xf")
try:
    q.apply_color_node_graph(src3, _sentinel_xf,
                             {**CLIPS, "crossfade_ms": 999},
                             preset="veryfast")
    _ok_xf = False
except q.Reject:
    _ok_xf = True
check("crossfade فاسدة عند التطبيق: رفض مسمّى وصفر ناتج",
      _ok_xf and open(_sentinel_xf, "rb").read() == b"sentinel-xf")


# crossfade_adjacent opt-in: غائب/False حرفيًا بلا مفتاح جديد،
# وTrue مزج smoothstep مباشر بين سلسلتي المتجاورين حول الحد
# المشترك بلا مرور بالهوية (مرآة Photo/Fairlight/Transform)
_ADJ_A = {"nodes": [{"id": "n1", "enabled": True,
                     "grade": {"bright": 140, "sat": 130}}]}
_ADJ_B = {"nodes": [{"id": "n1", "enabled": True,
                     "grade": {"bright": 65, "hue": -30}},
                    {"id": "n2", "enabled": True,
                     "grade": {"contrast": 110}}]}
_adj_spec = {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": _ADJ_A},
    {"clip": "b", "start": 1, "end": 2, "state": _ADJ_B}],
    "crossfade_ms": 400}
_p_abs = q.color_node_graph_plan(_adj_spec)
_p_false = q.color_node_graph_plan(
    {**_adj_spec, "crossfade_adjacent": False})
check("adjacent غائب/False: خطة حرفيًا بلا مفتاح جديد",
      _p_abs == _p_false
      and "crossfade_adjacent" not in _p_false
      and "adjacent_pairs" not in _p_false
      and "crossfade_adjacent" not in _p_false["summary"]
      and "adjacent_pairs" not in _p_false["summary"])
_p_true = q.color_node_graph_plan(
    {**_adj_spec, "crossfade_adjacent": True})
check("adjacent True: خطة وsummary يحملان المفتاح والزوج",
      _p_true["crossfade_adjacent"] is True
      and _p_true["adjacent_pairs"] == [["a", "b"]]
      and _p_true["summary"]["crossfade_adjacent"] is True
      and _p_true["summary"]["adjacent_pairs"] == [["a", "b"]])
for _bad in ("yes", 1, 0, None):
    rejects(f"crossfade_adjacent غير bool مرفوضة {_bad!r}",
            {**_adj_spec, "crossfade_adjacent": _bad},
            "crossfade_adjacent ليست bool")
rejects("adjacent True بلا crossfade_ms مرفوضة",
        {"clips": _adj_spec["clips"],
         "crossfade_adjacent": True},
        "crossfade_adjacent=True بلا crossfade_ms>0")
rejects("adjacent True مع crossfade_ms=0 مرفوضة",
        {**_adj_spec, "crossfade_ms": 0,
         "crossfade_adjacent": True},
        "crossfade_adjacent=True بلا crossfade_ms>0")
rejects("adjacent True بلا زوج متجاور (فجوة) مرفوضة",
        {"clips": [
            {"clip": "a", "start": 0, "end": 1, "state": _ADJ_A},
            {"clip": "b", "start": 2, "end": 3, "state": _ADJ_B}],
         "crossfade_ms": 400, "crossfade_adjacent": True},
        "بلا زوج نوافذ متجاورة")
rejects("adjacent True مع clips فارغة مرفوضة",
        {"clips": [], "crossfade_ms": 400,
         "crossfade_adjacent": True},
        "بلا زوج نوافذ متجاورة")
rejects("adjacent True بلا clips (صيغة قديمة) مرفوضة",
        dict(_ADJ_A, crossfade_adjacent=True),
        "crossfade_adjacent بلا clips")
rejects("adjacent False بلا clips مرفوضة (بجانب clips فقط)",
        {"crossfade_adjacent": False},
        "crossfade_adjacent بلا clips")
_adj_id = os.path.join(TMP, "adj-محايد.mp4")
_rep_adj_id = q.apply_color_node_graph(src3, _adj_id, {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"nodes": [{"id": "n1", "enabled": False,
                          "grade": {"bright": 150}}]}},
    {"clip": "b", "start": 1, "end": 2,
     "state": {"nodes": [{"id": "n1", "enabled": True,
                          "grade": {}}]}}],
    "crossfade_ms": 400, "crossfade_adjacent": True})
check("adjacent مع كل محايد: applied=False بلا ملفات ولا لمس",
      _rep_adj_id["applied"] is False
      and not os.path.exists(_adj_id)
      and _rep_adj_id["crossfade_adjacent"] is True
      and _rep_adj_id["adjacent_pairs"] == [["a", "b"]])
for _name, _spec in (
        ("بلا زوج", {"clips": [
            {"clip": "a", "start": 0, "end": 1, "state": _ADJ_A},
            {"clip": "b", "start": 2, "end": 3,
             "state": _ADJ_B}],
         "crossfade_ms": 400, "crossfade_adjacent": True}),
        ("غير bool", {**_adj_spec, "crossfade_adjacent": "yes"})):
    _dst = os.path.join(TMP, f"adj-رفض-{_name}.mp4")
    try:
        q.apply_color_node_graph(src3, _dst, _spec)
        _ok, _msg = False, ""
    except q.Reject as e:
        _ok, _msg = True, str(e)
    check(f"adjacent {_name} عند التطبيق رفض مسمّى وصفر ناتج",
          _ok and "crossfade_adjacent" in _msg
          and not os.path.exists(_dst), _msg)


def _smooth(u):
    return u * u * (3 - 2 * u)


def _patches_frame(path, n):
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf",
         f"select='eq(n\\,{n})',"
         "scale=in_range=tv:out_range=pc:"
         "in_color_matrix=bt709:out_color_matrix=bt709,"
         "format=rgb24", "-frames:v", "1",
         "-fps_mode", "passthrough", "-f", "rawvideo", "-"],
        capture_output=True, check=True)
    d, w, h = r.stdout, 192, 128
    return [tuple(d[((cy) * w + cx) * 3:((cy) * w + cx) * 3 + 3])
            for cy, cx in ((h // 4, w // 4), (h // 4, 3 * w // 4),
                           (3 * h // 4, w // 4),
                           (3 * h // 4, 3 * w // 4))]


def _blend_w(got, x, y):
    """وزن y في got على خط x→y (إسقاط على كل الرقع/القنوات)."""
    num = sum((got[i][c] - x[i][c]) * (y[i][c] - x[i][c])
              for i in range(4) for c in range(3))
    den = sum((y[i][c] - x[i][c]) ** 2
              for i in range(4) for c in range(3))
    return num / den


def _blend_resid(got, x, y, w):
    return (sum(abs(got[i][c]
                    - ((1 - w) * x[i][c] + w * y[i][c]))
                for i in range(4) for c in range(3))
            / sum(abs(y[i][c] - x[i][c])
                  for i in range(4) for c in range(3)))


def _ratio_to(got, want):
    return _blend_w(got, base3, want)


_want_a = [q.transform_rgb(px, _p_true["clips"][0]["nodes"])
           for px in base3]
_want_b = [q.transform_rgb(px, _p_true["clips"][1]["nodes"])
           for px in base3]
# برهان بكسل قبل/بعد على المولد الموسوم: A[0,1] B[1,2] فجوة،
# منحدر 4 إطارات لكل طرف عند 10fps/400ms
_adj_outs = {}
for _name, _spec in (("before", _adj_spec),
                     ("false", {**_adj_spec,
                                "crossfade_adjacent": False}),
                     ("adj", {**_adj_spec,
                              "crossfade_adjacent": True})):
    _out = os.path.join(TMP, f"adj-{_name}.mp4")
    _rep = q.apply_color_node_graph(src3, _out, _spec, crf=0,
                                    preset="veryfast")
    _adj_outs[_name] = (_out, _rep)
check("adjacent False: غراف وframemd5 وتقرير حرفيًا كالغائب",
      _adj_outs["false"][1]["filter"]
      == _adj_outs["before"][1]["filter"]
      and _framemd5(_adj_outs["false"][0])
      == _framemd5(_adj_outs["before"][0])
      and _adj_outs["false"][1]["note"]
      == _adj_outs["before"][1]["note"]
      and "crossfade_adjacent" not in _adj_outs["false"][1]
      and "crossfade_adjacent"
      not in _adj_outs["false"][1]["summary"]
      and all("adjacent_direct" not in s
              for s in _adj_outs["false"][1]["segments"]))
_before = _adj_outs["before"][0]
check("قبل adjacent: الحد عبر الهوية (9≈هوية من A و10≈هوية من B)",
      _ratio_to(_patches_frame(_before, 9), _want_a) <= 0.1
      and _ratio_to(_patches_frame(_before, 10), _want_b) <= 0.1
      and _ratio_to(_patches_frame(_before, 5), _want_a) >= 0.9
      and _ratio_to(_patches_frame(_before, 15), _want_b) >= 0.95)
_adj, _adj_rep = _adj_outs["adj"]
_w = {f: _blend_w(_patches_frame(_adj, f), _want_a, _want_b)
      for f in (6, 7, 8, 9, 10, 11, 12, 13)}
print("adjacent مقاس أوزان B:", {n: round(v, 3)
                                 for n, v in _w.items()})
check("adjacent عند الحد: وزن B ‏9≈0.407 و10≈0.593 ووسطهما نصف "
      "بلا هبوط هوية (قرب متوسط الدرجتين لا الهوية)",
      abs(_w[9] - _smooth(3.5 / 8)) <= 0.06
      and abs(_w[10] - _smooth(4.5 / 8)) <= 0.06
      and abs((_w[9] + _w[10]) / 2 - 0.5) <= 0.05
      and _blend_resid(_patches_frame(_adj, 9), _want_a, _want_b,
                       _w[9]) <= 0.08
      and _blend_resid(_patches_frame(_adj, 10), _want_a, _want_b,
                       _w[10]) <= 0.08
      and all(
          sum(abs(g[c] - (a[c] + b[c]) / 2)
              for g, a, b in zip(_patches_frame(_adj, _f),
                                 _want_a, _want_b)
              for c in range(3))
          < sum(abs(g[c] - base3[i][c])
                for i, g in enumerate(_patches_frame(_adj, _f))
                for c in range(3))
          for _f in (9, 10)),
      str(_w))
_md5_adj = _framemd5(_adj)
_dur = float(json.loads(subprocess.run(
    ["ffprobe", "-v", "error", "-show_format", "-of", "json",
     _adj], capture_output=True,
    text=True).stdout)["format"]["duration"])
check("adjacent منحدر واحد ووسطا النافذتين كاملان وطرفان "
      "خارجيان منحدر هوية وفجوة هوية ومدة/إطارات ثابتة",
      abs(_w[6] - _smooth(0.5 / 8)) <= 0.06
      and abs(_w[7] - _smooth(1.5 / 8)) <= 0.06
      and abs(_w[8] - _smooth(2.5 / 8)) <= 0.06
      and abs(_w[11] - _smooth(5.5 / 8)) <= 0.06
      and abs(_w[12] - _smooth(6.5 / 8)) <= 0.06
      and abs(_w[13] - _smooth(7.5 / 8)) <= 0.06
      and _ratio_to(_patches_frame(_adj, 5), _want_a) >= 0.95
      and _ratio_to(_patches_frame(_adj, 14), _want_b) >= 0.95
      and _ratio_to(_patches_frame(_adj, 15), _want_b) >= 0.95
      and abs(_ratio_to(_patches_frame(_adj, 0), _want_a)
              - 0.043) <= 0.03
      and abs(_ratio_to(_patches_frame(_adj, 19), _want_b)
              - 0.043) <= 0.03
      and max(abs(x - y) for g, e in zip(
          _patches_frame(_adj, 25), base3)
          for x, y in zip(g, e)) <= 2
      and len(_md5_adj) == 30
      and abs(_dur - 3.0) <= 0.1, str(_w))
check("adjacent تقرير: مفاتيح وزوج وadjacent_direct ونوتة "
      "وصوت copy حرفيًا ولا tmp",
      _adj_rep["crossfade_adjacent"] is True
      and _adj_rep["adjacent_pairs"] == [["a", "b"]]
      and _adj_rep["summary"]["crossfade_adjacent"] is True
      and _adj_rep["summary"]["adjacent_pairs"] == [["a", "b"]]
      and [s["adjacent_direct"] for s in _adj_rep["segments"]]
      == [True, True, False]
      and "مباشر" in _adj_rep["note"]
      and "بلا مرور بالهوية" in _adj_rep["note"]
      and audio_md5(src3) == audio_md5(_adj)
      and not [f for f in os.listdir(TMP)
               if f.startswith(".عقد")])
# كليب هوية داخل زوج/سلسلة يشارك بفرع identity: هوية→B→هوية
_dst = os.path.join(TMP, "adj-هوية-سلسلة.mp4")
_rep = q.apply_color_node_graph(src3, _dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"nodes": [{"id": "n1", "enabled": False,
                          "grade": {"bright": 150}}]}},
    {"clip": "b", "start": 1, "end": 2, "state": _ADJ_B},
    {"clip": "c", "start": 2, "end": 3, "state": None}],
    "crossfade_ms": 400, "crossfade_adjacent": True},
    crf=0, preset="veryfast")
check("adjacent هوية→B→هوية: حدان بوزن B ‏0.407/0.593 ووسط "
      "كامل وطرفا هوية",
      abs(_ratio_to(_patches_frame(_dst, 9), _want_b)
          - _smooth(3.5 / 8)) <= 0.07
      and abs(_ratio_to(_patches_frame(_dst, 10), _want_b)
              - _smooth(4.5 / 8)) <= 0.07
      and abs(_ratio_to(_patches_frame(_dst, 19), _want_b)
              - _smooth(4.5 / 8)) <= 0.07
      and abs(_ratio_to(_patches_frame(_dst, 20), _want_b)
              - _smooth(3.5 / 8)) <= 0.07
      and _ratio_to(_patches_frame(_dst, 14), _want_b) >= 0.95
      and _ratio_to(_patches_frame(_dst, 0), _want_b) <= 0.02
      and _ratio_to(_patches_frame(_dst, 29), _want_b) <= 0.02
      and [s["rendered"] for s in _rep["segments"]]
      == [False, True, False]
      and [s["adjacent_direct"] for s in _rep["segments"]]
      == [True, True, True]
      and _rep["adjacent_pairs"] == [["a", "b"], ["b", "c"]])
# سلسلة ثلاث سلاسل مفعّلة: كل حد على حدة بتركيب متتابع
_ADJ_C = {"nodes": [{"id": "n1", "enabled": True,
                     "grade": {"bright": 115, "sat": 60,
                               "hue": 25}}]}
_want_c = [q.transform_rgb(
    px, q.color_node_graph_plan(_ADJ_C)["nodes"]) for px in base3]
_dst = os.path.join(TMP, "adj-سلسلة.mp4")
_rep = q.apply_color_node_graph(src3, _dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": _ADJ_A},
    {"clip": "b", "start": 1, "end": 2, "state": _ADJ_B},
    {"clip": "c", "start": 2, "end": 3, "state": _ADJ_C}],
    "crossfade_ms": 400, "crossfade_adjacent": True},
    crf=0, preset="veryfast")
check("adjacent سلسلة A→B→C: حدان مباشران وثلاثة أوساط كاملة "
      "وطرفان خارجيان منحدر هوية",
      abs(_blend_w(_patches_frame(_dst, 9), _want_a, _want_b)
          - _smooth(3.5 / 8)) <= 0.06
      and abs(_blend_w(_patches_frame(_dst, 10), _want_a, _want_b)
              - _smooth(4.5 / 8)) <= 0.06
      and abs(_blend_w(_patches_frame(_dst, 19), _want_b, _want_c)
              - _smooth(3.5 / 8)) <= 0.06
      and abs(_blend_w(_patches_frame(_dst, 20), _want_b, _want_c)
              - _smooth(4.5 / 8)) <= 0.06
      and _ratio_to(_patches_frame(_dst, 5), _want_a) >= 0.95
      and _ratio_to(_patches_frame(_dst, 14), _want_b) >= 0.95
      and _ratio_to(_patches_frame(_dst, 24), _want_c) >= 0.95
      and abs(_ratio_to(_patches_frame(_dst, 0), _want_a)
              - 0.043) <= 0.03
      and abs(_ratio_to(_patches_frame(_dst, 29), _want_c)
              - 0.043) <= 0.03
      and len(_framemd5(_dst)) == 30
      and _rep["adjacent_pairs"] == [["a", "b"], ["b", "c"]]
      and audio_md5(_dst) == audio_md5(src3))
# منحدرات غير متساوية: A أربعة إطارات (منحدر 2) وB عشرة (4)
_dst = os.path.join(TMP, "adj-غير-متساوٍ.mp4")
q.apply_color_node_graph(src3, _dst, {"clips": [
    {"clip": "a", "start": 0, "end": 0.4, "state": _ADJ_A},
    {"clip": "b", "start": 0.4, "end": 1.4, "state": _ADJ_B}],
    "crossfade_ms": 400, "crossfade_adjacent": True},
    crf=0, preset="veryfast")
check("adjacent منحدرا 2+4: وزن B عند الحد بمنحدرَي الطرفين "
      "وطرف خارجي قصير منحدر هوية",
      abs(_blend_w(_patches_frame(_dst, 2), _want_a, _want_b)
          - _smooth(0.5 / 6)) <= 0.06
      and abs(_blend_w(_patches_frame(_dst, 3), _want_a, _want_b)
              - _smooth(1.5 / 6)) <= 0.06
      and abs(_blend_w(_patches_frame(_dst, 4), _want_a, _want_b)
              - _smooth(2.5 / 6)) <= 0.06
      and abs(_blend_w(_patches_frame(_dst, 7), _want_a, _want_b)
              - _smooth(5.5 / 6)) <= 0.06
      and _ratio_to(_patches_frame(_dst, 8), _want_b) >= 0.95
      and abs(_ratio_to(_patches_frame(_dst, 0), _want_a)
              - _smooth(0.25)) <= 0.07
      and abs(_ratio_to(_patches_frame(_dst, 1), _want_a)
              - _smooth(0.75)) <= 0.08
      and abs(_ratio_to(_patches_frame(_dst, 13), _want_b)
              - 0.043) <= 0.03
      and max(abs(x - y) for g, e in zip(
          _patches_frame(_dst, 20), base3)
          for x, y in zip(g, e)) <= 2)
# إطار واحد بجانب طويل: المنحدر كله في الطويل وB كاملة ثم قطع
_dst = os.path.join(TMP, "adj-إطار-طويل.mp4")
q.apply_color_node_graph(src3, _dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": _ADJ_A},
    {"clip": "b", "start": 1, "end": 1.1, "state": _ADJ_B}],
    "crossfade_ms": 400, "crossfade_adjacent": True},
    crf=0, preset="veryfast")
check("adjacent طويل+إطار واحد: وزن B ‏9≈0.957 و10 كاملة "
      "و11 فجوة هوية",
      abs(_blend_w(_patches_frame(_dst, 9), _want_a, _want_b)
          - _smooth(3.5 / 4)) <= 0.06
      and _ratio_to(_patches_frame(_dst, 10), _want_b) >= 0.95
      and _ratio_to(_patches_frame(_dst, 5), _want_a) >= 0.95
      and max(abs(x - y) for g, e in zip(
          _patches_frame(_dst, 11), base3)
          for x, y in zip(g, e)) <= 2)
# زوج إطار+إطار: لا إطارات منحدر — رفض مسمّى صفر ناتج
_dst = os.path.join(TMP, "adj-إطار-إطار.mp4")
try:
    q.apply_color_node_graph(src3, _dst, {"clips": [
        {"clip": "a", "start": 1, "end": 1.1, "state": _ADJ_A},
        {"clip": "b", "start": 1.1, "end": 1.2,
         "state": _ADJ_B}],
        "crossfade_ms": 400, "crossfade_adjacent": True},
        crf=0, preset="veryfast")
    _ok, _msg = False, ""
except q.Reject as e:
    _ok, _msg = True, str(e)
check("adjacent زوج إطار+إطار رفض مسمّى وصفر ناتج بلا لمس",
      _ok and "إطار واحد" in _msg and not os.path.exists(_dst)
      and not [f for f in os.listdir(TMP)
               if f.startswith(".عقد")], _msg)
# في المكان ذريًا مع adjacent
_inplace = os.path.join(TMP, "adj-في-المكان.mp4")
shutil.copyfile(src3, _inplace)
_rep = q.apply_color_node_graph_file(
    _inplace, {**_adj_spec, "crossfade_adjacent": True},
    crf=0, preset="veryfast")
check("adjacent في المكان ذريًا: حد مباشر وصوت copy بلا tmp",
      _rep["applied"] and _rep["output"] == _inplace
      and abs(_blend_w(_patches_frame(_inplace, 10),
                       _want_a, _want_b)
              - _smooth(4.5 / 8)) <= 0.06
      and audio_md5(_inplace) == audio_md5(src3)
      and not [f for f in os.listdir(TMP)
               if f.startswith(".عقد")])
# واجهة: مفتاح متجاورين مسطح مطفأ ولا يدخل الحمولة إلا موجبًا
check("واجهة adjacent: مفتاح مطفأ افتراضيًا وحمولة مشروطة",
      'id="rzColorNodeCrossfadeAdjacentToggle">' in _html
      and 'id="rzColorNodeCrossfadeAdjacentToggle" checked'
      not in _html
      and "el('rzColorNodeCrossfadeAdjacentToggle')" in _html
      and "out.crossfade_adjacent=true" in _html)
# CLI خطة adjacent وغير bool
_cli_adj = subprocess.run(
    [sys.executable,
     os.path.join(HERE, "color-node-graph-تصدير.py"),
     "خطة", "--spec-json",
     json.dumps({**_adj_spec, "crossfade_adjacent": True})],
    capture_output=True, text=True)
check("CLI خطة adjacent: خروج 0 ومفتاح وزوج في الخطة",
      _cli_adj.returncode == 0
      and json.loads(_cli_adj.stdout)["crossfade_adjacent"]
      is True
      and json.loads(_cli_adj.stdout)["adjacent_pairs"]
      == [["a", "b"]])
_cli_adj_bad = subprocess.run(
    [sys.executable,
     os.path.join(HERE, "color-node-graph-تصدير.py"),
     "خطة", "--spec-json",
     '{"clips":[],"crossfade_ms":400,'
     '"crossfade_adjacent":"yes"}'],
    capture_output=True, text=True)
check("CLI adjacent غير bool: خروج 2 وسبب مسمّى",
      _cli_adj_bad.returncode == 2
      and "crossfade_adjacent" in _cli_adj_bad.stdout)

print(f"\nالمجموع: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)

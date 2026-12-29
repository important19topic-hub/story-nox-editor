#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مميزات تحرير — وحدة ج (جولة مميزات تحسين)
=========================================
ثلاثة أجزاء، كلها محلية مجانية، بلا متصفح مستخدم وبلا ثري دي وبلا نشر:

1. إصلاح سحب الواجهة (patch_html + DRAG_JS_FIXED):
   اختبار DOM/HTTP آلي وجد أن HTML القائم في برنامج.py فيه وسم
   <script> متداخل داخل سكربت الواجهة نفسه (مقتطف وحدة-تحرير-متقدم
   لُصق بوسمه)، فيفشل تحليل JS كله (SyntaxError: Unexpected token '<')
   وتموت الواجهة كلها في متصفح حقيقي رغم نجاح اختبارات HTTP التي لا
   تنفّذ JS. patch_html(html) يزيل الوسم المتداخل ويستبدل attachDragX
   بنسخة مصلحة، دون تعديل برنامج.py من هنا — الدمج سطر واحد عند الأب:
       HTML = مميزات_تحرير.patch_html(HTML)[0]
   إصلاحات السحب في النسخة الجديدة (كلها كانت عيوبًا في القائمة):
   - سحب عمودي صرف بين المسارات كان يُتجاهل (moved يعتمد dx فقط).
   - كشف المسار بالهندسة (مستطيلات .lane) لا elementFromPoint: لا
     يتأثر بـpointer capture ولا بكليب تحت المؤشر، والإفلات بعيدًا عن
     أي مسار يلغي تغيير المسار بدل إبقاء hover قديم لاصق.
   - pointercancel وEscape يلغيان السحب ويعيدان الشكل؛ زر أيمن ومؤشر
     ثانٍ يُتجاهلان؛ نقرة ما بعد السحب تُكتم فلا يقفز lane.onclick
     بالمعاينة بعد كل تحرير.
   - قص الحواف يُقيَّد بصريًا وحسابيًا بحدود الخادم نفسها (MIN_CLIP
     وsource_in وبداية الصفر) فلا يعد الشكلُ بما يرفضه/يقيّده الخادم،
     والنقل يُقيَّد داخل مدة التايملاين، والكليب يتحرك عموديًا مع
     المؤشر أثناء السحب بين المسارات (translateY) كتغذية بصرية.

2. علامات/فصول تلقائية من الكابشن (build_chapters/write_chapters/
   embed_chapters): فصول يوتيوب نصية بقواعد المنصة (أول فصل 00:00،
   3 فصول فأكثر، كل فصل 10ث فأكثر — تُبلَّغ المخالفات لا تُخفى)،
   وعلامات JSON، وffmetadata تُدمج في mp4 بـffmpeg دون إعادة ترميز.
   حدّ فصل عند صمت طويل أو كلمة انتقال قصصي أو عنوان صريح (#/فصل:).

3. تصدير نسخ منصات دفعة واحدة (export_platforms): من ماستر واحد إلى
   يوتيوب 16:9 وشورتس/تيك توك/ريلز 9:16 ومربع 1:1، بوضع pad/crop/
   blurpad، مع manifest ببصمة (حجم+زمن+معاملات) يتخطى الجاهز عند
   إعادة التشغيل، وتحقق ffprobe لكل ناتج (مقاس ومدة).

الدمج المقترح في برنامج.py (عند الأب، لا يُعدَّل من هنا):
   HTML = patch_html(HTML)[0]
   وأمران CLI/نقطتا HTTP اختياريان يستدعيان write_chapters على
   المشروع المفتوح وexport_platforms على نهائي-بكابشن.mp4.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

def _load_q24(name, filename):
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location(name, os.path.join(HERE, filename))
    _mod = _ilu.module_from_spec(_spec)
    import sys as _sys
    _sys.modules[name] = _mod
    _spec.loader.exec_module(_mod)
    return _mod


_design_q2 = _load_q24("design_tokens_q2", "توكنات-تصميم-Q2.py")
TOKENS = _design_q2.load_design_tokens()

MIN_CLIP = 0.1

# ============================================================ 1) إصلاح السحب
DRAG_JS_FIXED = r"""
/*__DRAG_FIXED_START__*/
/* سحب مصلح (وحدة ج): بين المسارات + قص حواف — يستبدل attachDragX القائمة.
   يعتمد فقط على globals الواجهة: $, SEL, editOp, seek, show. */
window.__suppressClickUntil=window.__suppressClickUntil||0;
if(!window.__dragClickGuard){window.__dragClickGuard=1;
 document.addEventListener('click',e=>{
  if(Date.now()<window.__suppressClickUntil){
   e.stopPropagation();e.preventDefault()}},true)}
function laneAtY(y){let best=null,bestD=1e9;
 document.querySelectorAll('.lane').forEach(l=>{
  const r=l.getBoundingClientRect();
  if(y>=r.top-6&&y<=r.bottom+6){best=l.dataset.trackId;bestD=0}
  else{const d=Math.abs(y-(r.top+r.bottom)/2);
   if(d<bestD){bestD=d;best=l.dataset.trackId}}});
 return bestD<=28?best:null}   /* بعيد عن كل المسارات: لا مسار هدف */
function attachDragX(el,c,lane,dur){el.addEventListener('pointerdown',e=>{
 if(e.button!==undefined&&e.button!==0)return;      /* زر أيمن/أوسط */
 if(el.__dragging)return;                            /* مؤشر ثانٍ */
 SEL=c;document.querySelectorAll('.clip.sel').forEach(x=>x.classList.remove('sel'));
 el.classList.add('sel');
 $('selInfo').textContent='المحدد: '+c.id+' · '+c.start+'–'+c.end+'ث';
 const t=e.target,cls=(t&&t.classList)?t.classList:null;
 const mode=cls&&cls.contains('hstart')?'trim-start'
  :cls&&cls.contains('hend')?'trim-end':'move';
 const x0=e.clientX,y0=e.clientY,pid=e.pointerId;
 const w=Math.max(lane.getBoundingClientRect().width,1);
 const orig={right:el.style.right,width:el.style.width,
             transform:el.style.transform||'',zIndex:el.style.zIndex||''};
 let moved=false,dt=0,hoverTrack=c.track_id,done=false;
 el.__dragging=pid;el.style.zIndex=9;
 try{el.setPointerCapture(pid)}catch(_){}
 const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
 const restore=()=>{el.style.right=orig.right;el.style.width=orig.width;
  el.style.transform=orig.transform;el.style.zIndex=orig.zIndex;
  document.querySelectorAll('.lane').forEach(l=>l.style.outline='')};
 const cleanup=()=>{el.removeEventListener('pointermove',mv);
  el.removeEventListener('pointerup',up);
  el.removeEventListener('pointercancel',cancel);
  document.removeEventListener('keydown',esc,true);
  el.__dragging=null};
 const mv=ev=>{if(ev.pointerId!==pid)return;
  const dx=ev.clientX-x0,dy=ev.clientY-y0;
  if(mode==='move'){if(Math.hypot(dx,dy)>4)moved=true}
  else if(Math.abs(dx)>3)moved=true;
  dt=Math.round((-dx/w*dur)*20)/20;        /* RTL ولقط 0.05ث كما القائم */
  if(mode==='move'){
   const start=clamp(c.start+dt,0,Math.max(0,dur-c.duration));
   dt=Math.round((start-c.start)*1000)/1000;
   el.style.right=(start/dur*100)+'%';
   el.style.transform='translateY('+dy+'px)';
   hoverTrack=laneAtY(ev.clientY);
   document.querySelectorAll('.lane').forEach(l=>
    l.style.outline=(l.dataset.trackId===hoverTrack
     &&hoverTrack!==c.track_id)?'2px dashed __DT:colors.ui_accent__':'')}
  else if(mode==='trim-start'){
   dt=clamp(dt,Math.max(-c.start,-(c.source_in||0)),c.duration-MIN_CLIP_JS);
   const ns=c.start+dt;
   el.style.right=(ns/dur*100)+'%';
   el.style.width=((c.duration-dt)/dur*100)+'%'}
  else{dt=clamp(dt,MIN_CLIP_JS-c.duration,Math.max(0,dur-c.end));
   el.style.width=((c.duration+dt)/dur*100)+'%'}};
 const cancel=ev=>{if(ev&&ev.pointerId!==undefined&&ev.pointerId!==pid)return;
  if(done)return;done=true;cleanup();restore()};
 const esc=ev=>{if(ev.key==='Escape')cancel()};
 const up=ev=>{if(ev.pointerId!==pid||done)return;done=true;cleanup();
  const dy=ev.clientY-y0;
  if(mode==='move')hoverTrack=laneAtY(ev.clientY);
  restore();
  if(!moved){seek(c.start);show(c);return}
  window.__suppressClickUntil=Date.now()+350;  /* اكتم نقرة lane.onclick */
  const start=Math.max(0,Math.round((c.start+dt)*1000)/1000);
  if(mode==='move'&&hoverTrack&&hoverTrack!==c.track_id)
   editOp({op:'move_track',clip_id:c.id,track_id:hoverTrack,start:start},
    'نُقل '+c.id+' إلى مسار '+hoverTrack);
  else if(mode==='move'){if(dt===0)return;
   editOp({op:'move',clip_id:c.id,start:start},'نُقل '+c.id)}
  else{if(dt===0)return;
   editOp({op:'trim',clip_id:c.id,
    edge:mode==='trim-start'?'start':'end',delta:dt},'قُصّ '+c.id)}};
 el.addEventListener('pointermove',mv);
 el.addEventListener('pointerup',up);
 el.addEventListener('pointercancel',cancel);
 document.addEventListener('keydown',esc,true);
 e.stopPropagation()})}
const MIN_CLIP_JS=0.1;
/*__DRAG_FIXED_END__*/
""".strip()
# Q2: لون outline السحب من design-tokens.json الواحد
DRAG_JS_FIXED = _design_q2.fill_placeholders(DRAG_JS_FIXED, TOKENS)


def patch_html(html: str) -> tuple[str, dict]:
    """يصلح HTML الواجهة القائم: يزيل <script> المتداخل ويستبدل السحب.

    يرجع (html_مصلح, تقرير). آمن للتكرار (idempotent): تطبيقه على
    ناتجه لا يغيّر شيئًا. لا يلمس أي جزء آخر من الصفحة.
    """
    report = {"nested_script_removed": 0, "drag_replaced": False,
              "drag_inserted": False, "already_patched": False}
    out = html
    if "__DRAG_FIXED_START__" in out and out.count("<script>") == 1:
        report["already_patched"] = True
        return out, report
    # 1) كل <script> بعد الأول داخل السكربت = وسم متداخل يكسر التحليل
    first = out.find("<script>")
    if first >= 0:
        head, tail = out[:first + len("<script>")], out[first + len("<script>"):]
        report["nested_script_removed"] = tail.count("<script>")
        tail = tail.replace("<script>", "")
        out = head + tail
    # 2) استبدل كتلة laneAtPoint+attachDragX القديمة حتى زر split
    pat = re.compile(r"function laneAtPoint.*?(?=\$\('bSplit'\)\.onclick)",
                     re.S)
    if pat.search(out):
        out = pat.sub(lambda _: DRAG_JS_FIXED + "\n", out, count=1)
        report["drag_replaced"] = True
    elif "load().catch" in out:                 # لا كتلة قديمة: أدرج قبل التحميل
        out = out.replace("load().catch",
                          DRAG_JS_FIXED + "\nload().catch", 1)
        report["drag_inserted"] = True
    report["script_open"] = out.count("<script>")
    report["script_close"] = out.count("</script>")
    report["has_fixed_drag"] = "__DRAG_FIXED_START__" in out
    report["has_old_lane_at_point"] = "laneAtPoint" in out
    return out, report


def validate_js(html: str) -> dict:
    """فحص تحليل JS الصفحة بـnode --check (محلي، بلا متصفح)."""
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    node = shutil.which("node")
    if not node:
        return {"ok": None, "note": "node غير متاح", "blocks": len(scripts)}
    results = []
    for i, s in enumerate(scripts):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False,
                                         encoding="utf-8") as f:
            f.write(s)
            path = f.name
        try:
            p = subprocess.run([node, "--check", path], capture_output=True,
                               text=True, timeout=30)
            results.append({"block": i, "ok": p.returncode == 0,
                            "error": (p.stderr or "").strip().splitlines()[-1]
                            if p.returncode else ""})
        finally:
            os.unlink(path)
    return {"ok": all(r["ok"] for r in results) and bool(results),
            "blocks": len(scripts), "results": results}


# ============================================================ 2) فصول/علامات
_TRANSITION_WORDS = ("بعدها", "بعد ذلك", "في اليوم", "ثاني يوم", "لكن",
                     "فجأة", "المهم", "رجع", "وصل", "دخل", "سمع",
                     "الليلة", "بعد ساعة", "بعدين")
_EXPLICIT = re.compile(r"^\s*(?:#|فصل\s*:|عنوان\s*:)\s*(.+)$")


def _clean_text(t: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"\1", str(t or "")).strip(" .،؛:!؟")


def captions_from(source) -> list[dict]:
    """يستخرج كابشن [{start,end,text}] من: قائمة، أو dict مشروع موحّد،
    أو dict عرض تايملاين (captions)، أو كائن مشروع (timeline.tracks)."""
    if isinstance(source, (list, tuple)):
        items = list(source)
    elif isinstance(source, dict) and source.get("captions") \
            and isinstance(source["captions"], list) \
            and source["captions"] and "start" in source["captions"][0]:
        items = source["captions"]
    elif isinstance(source, dict):              # مشروع موحّد dict
        items = []
        for tr in (source.get("timeline") or {}).get("tracks") or []:
            if tr.get("kind") != "caption":
                continue
            for c in tr.get("clips") or []:
                if c.get("kind") == "text" and _clean_text(c.get("text")):
                    s = float(c.get("timeline_start") or 0)
                    items.append({"start": s,
                                  "end": s + float(c.get("duration") or 0),
                                  "text": c.get("text")})
    else:                                       # كائن مشروع duck-typing
        items = []
        for tr in source.timeline.tracks:
            if tr.kind != "caption":
                continue
            for c in tr.clips:
                if c.kind == "text" and _clean_text(c.text):
                    items.append({"start": float(c.timeline_start),
                                  "end": float(c.timeline_start + c.length),
                                  "text": c.text})
    out = []
    for it in items:
        text = _clean_text(it.get("text"))
        if not text:
            continue
        s = float(it.get("start") or 0)
        e = float(it.get("end") or s)
        out.append({"start": round(s, 3), "end": round(max(e, s), 3),
                    "text": text, "raw": str(it.get("text") or "")})
    return sorted(out, key=lambda x: (x["start"], x["end"]))


def _title(text: str, max_words: int) -> str:
    words = _clean_text(text).split()
    t = " ".join(words[:max_words])
    return t or "فصل"


def build_chapters(captions, duration=None, min_chapter=10.0, gap=1.2,
                   transition_gap=0.6, max_title_words=6,
                   first_title=None) -> dict:
    """فصول من الكابشن: حدّ عند صمت ≥gap، أو كلمة انتقال مع صمت
    ≥transition_gap، أو عنوان صريح (#/فصل:/عنوان:) في أي وقت.
    فصل أقصر من min_chapter يُدمج بالتالي/السابق (الصريح لا يُدمج
    إلا إن كان ذيلًا قصيرًا). أول فصل دائمًا عند 0 كما تشترط يوتيوب.
    يرجع {chapters:[{start,end,title,reason}], warnings, duration}."""
    caps = captions_from(captions)
    if not caps:
        raise ValueError("لا كابشن لبناء فصول منه")
    dur = float(duration) if duration else max(c["end"] for c in caps)
    marks = [{"start": 0.0,
              "title": first_title or _title(caps[0]["text"], max_title_words),
              "reason": "بداية", "explicit": False}]
    prev = caps[0]
    for cap in caps[1:]:
        since = cap["start"] - marks[-1]["start"]
        silence = cap["start"] - prev["end"]
        m = _EXPLICIT.match(cap["raw"])
        reason = None
        if m:
            reason = "عنوان صريح"
        elif silence >= gap and since >= min_chapter:
            reason = f"صمت {silence:.1f}ث"
        elif silence >= transition_gap and since >= min_chapter and \
                any(cap["text"].startswith(w) for w in _TRANSITION_WORDS):
            reason = "انتقال قصصي"
        if reason and cap["start"] > marks[-1]["start"]:
            marks.append({"start": cap["start"],
                          "title": _title(m.group(1) if m else cap["text"],
                                          max_title_words),
                          "reason": reason, "explicit": bool(m)})
        prev = cap
    # ذيل قصير: ادمجه بالسابق (يوتيوب يرفض فصلًا أخيرًا <10ث)
    while len(marks) > 1 and dur - marks[-1]["start"] < min_chapter:
        marks.pop()
    chapters, warnings = [], []
    for i, mk in enumerate(marks):
        end = marks[i + 1]["start"] if i + 1 < len(marks) else dur
        chapters.append({"start": round(mk["start"], 3),
                         "end": round(end, 3),
                         "duration": round(end - mk["start"], 3),
                         "title": mk["title"], "reason": mk["reason"]})
        if end - mk["start"] < min_chapter:
            warnings.append(f"فصل «{mk['title']}» أقصر من {min_chapter:.0f}ث "
                            f"({end - mk['start']:.1f}ث) — يوتيوب قد يرفضه")
    if len(chapters) < 3:
        warnings.append(f"{len(chapters)} فصل فقط — يوتيوب يشترط 3 فأكثر "
                        "لعرض الفصول؛ خفّض min_chapter أو أضف عناوين صريحة")
    return {"chapters": chapters, "warnings": warnings,
            "duration": round(dur, 3), "captions_used": len(caps)}


def _fmt_time(s: float, hours: bool) -> str:
    s = int(math.floor(s))
    if hours:
        return f"{s // 3600}:{(s % 3600) // 60:02d}:{s % 60:02d}"
    return f"{s // 60:02d}:{s % 60:02d}"


def youtube_chapters_text(result: dict) -> str:
    ch = result["chapters"]
    hours = result["duration"] >= 3600
    return "\n".join(f"{_fmt_time(c['start'], hours)} {c['title']}"
                     for c in ch) + "\n"


def ffmetadata_chapters(result: dict) -> str:
    def esc(t):
        return re.sub(r"([=;#\\\n])", r"\\\1", t)
    lines = [";FFMETADATA1"]
    for c in result["chapters"]:
        lines += ["[CHAPTER]", "TIMEBASE=1/1000",
                  f"START={int(round(c['start'] * 1000))}",
                  f"END={int(round(c['end'] * 1000))}",
                  f"title={esc(c['title'])}"]
    return "\n".join(lines) + "\n"


def write_chapters(source, out_dir: str, duration=None, **kw) -> dict:
    """يكتب فصول-يوتيوب.txt + علامات.json + فصول.ffmetadata في out_dir."""
    result = build_chapters(source, duration=duration, **kw)
    os.makedirs(out_dir, exist_ok=True)
    files = {}
    for name, content in (
            ("فصول-يوتيوب.txt", youtube_chapters_text(result)),
            ("فصول.ffmetadata", ffmetadata_chapters(result)),
            ("علامات.json", json.dumps(result, ensure_ascii=False, indent=1))):
        path = os.path.join(out_dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        files[name] = path
    return {**result, "files": files,
            "youtube_text": youtube_chapters_text(result)}


def embed_chapters(video: str, result: dict, out: str) -> dict:
    """يدمج الفصول في نسخة mp4 دون إعادة ترميز ويتحقق بـffprobe."""
    if not os.path.isfile(video):
        raise ValueError(f"فيديو غير موجود: {video}")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".ffmetadata",
                                     delete=False, encoding="utf-8") as f:
        f.write(ffmetadata_chapters(result))
        meta = f.name
    try:
        p = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", video, "-i", meta,
             "-map_metadata", "1", "-codec", "copy", out],
            capture_output=True, text=True, timeout=300)
        if p.returncode != 0:
            raise ValueError("ffmpeg دمج الفصول: " + (p.stderr or "")[:300])
    finally:
        os.unlink(meta)
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_chapters", "-of", "json", out],
        capture_output=True, text=True, timeout=60)
    chapters = json.loads(probe.stdout or "{}").get("chapters") or []
    return {"out": out, "embedded": len(chapters),
            "titles": [(c.get("tags") or {}).get("title") for c in chapters]}


# ============================================================ 3) منصات دفعة
PLATFORM_PRESETS = {
    "يوتيوب": {"width": 1920, "height": 1080, "label": "YouTube 16:9"},
    "شورتس": {"width": 1080, "height": 1920, "label": "Shorts 9:16"},
    "تيك-توك": {"width": 1080, "height": 1920, "label": "TikTok 9:16"},
    "ريلز": {"width": 1080, "height": 1920, "label": "Reels 9:16"},
    "مربع": {"width": 1080, "height": 1080, "label": "مربع 1:1"},
}


def _probe(path: str) -> dict:
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,width,height",
         "-of", "json", path], capture_output=True, text=True, timeout=60)
    if p.returncode != 0:
        raise ValueError(f"ffprobe رفض {os.path.basename(path)}")
    d = json.loads(p.stdout or "{}")
    v = next((s for s in d.get("streams") or []
              if s.get("codec_type") == "video"), {})
    return {"width": v.get("width"), "height": v.get("height"),
            "duration": float((d.get("format") or {}).get("duration") or 0),
            "has_audio": any(s.get("codec_type") == "audio"
                             for s in d.get("streams") or [])}


def _vf(w: int, h: int, mode: str, fps_cap) -> str:
    fps = f",fps={fps_cap}" if fps_cap else ""
    if mode == "crop":
        return (f"scale={w}:{h}:force_original_aspect_ratio=increase,"
                f"crop={w}:{h},setsar=1{fps}")
    if mode == "blurpad":
        return (f"split[a][b];[a]scale={w}:{h}:"
                f"force_original_aspect_ratio=increase,crop={w}:{h},"
                f"gblur=sigma=24[bg];[b]scale={w}:{h}:"
                f"force_original_aspect_ratio=decrease[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1{fps}")
    if mode != "pad":
        raise ValueError(f"mode غير معروف: {mode!r} (pad/crop/blurpad)")
    return (f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,setsar=1{fps}")


def export_platforms(src: str, out_dir: str,
                     presets=("يوتيوب", "شورتس", "تيك-توك", "مربع"),
                     mode: str = "pad", crf: int = 20,
                     preset: str = "veryfast", fps_cap=30,
                     loudnorm: bool = False, overwrite: bool = False,
                     size_override: dict | None = None) -> dict:
    """نسخ منصات من ماستر واحد + manifest ببصمة وتخطي الجاهز.

    presets أسماء من PLATFORM_PRESETS؛ size_override {اسم:(w,h)}
    لمعاينة سريعة/اختبار. mode: pad (أشرطة سوداء) / crop (قص وسطي) /
    blurpad (خلفية ضبابية من نفس الفيديو). كل ناتج يُتحقق ffprobe:
    مقاس مطابق ومدة ضمن 0.5ث من المصدر، وإلا يُبلَّغ فاشلًا في
    manifest بدل ادعاء نجاح."""
    if not os.path.isfile(src):
        raise ValueError(f"ماستر غير موجود: {src}")
    unknown = [p for p in presets if p not in PLATFORM_PRESETS]
    if unknown:
        raise ValueError(f"منصات غير معروفة: {unknown} "
                         f"(المعروفة: {list(PLATFORM_PRESETS)})")
    os.makedirs(out_dir, exist_ok=True)
    src_info = _probe(src)
    st = os.stat(src)
    params = {"mode": mode, "crf": crf, "preset": preset,
              "fps_cap": fps_cap, "loudnorm": loudnorm,
              "size_override": {k: list(v) for k, v in
                                (size_override or {}).items()}}
    fingerprint = hashlib.sha256(json.dumps(
        {"src": os.path.abspath(src), "size": st.st_size,
         "mtime": int(st.st_mtime), "params": params},
        sort_keys=True).encode()).hexdigest()[:16]
    manifest_path = os.path.join(out_dir, "منصات.json")
    old = {}
    if os.path.isfile(manifest_path):
        try:
            with open(manifest_path, encoding="utf-8") as _json_file:
                old = json.load(_json_file)
        except (OSError, ValueError):
            old = {}
    results = []
    for name in presets:
        spec = PLATFORM_PRESETS[name]
        w, h = (size_override or {}).get(name, (spec["width"], spec["height"]))
        out = os.path.join(out_dir, f"{name}-{w}x{h}.mp4")
        prev = next((r for r in old.get("results") or []
                     if r.get("platform") == name), None)
        if (not overwrite and prev and prev.get("ok")
                and old.get("fingerprint") == fingerprint
                and os.path.isfile(out)):
            results.append({**prev, "skipped": True})
            continue
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", src,
               "-vf", _vf(int(w), int(h), mode, fps_cap),
               "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
               "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
        if src_info["has_audio"]:
            af = "loudnorm=I=-14:TP=-1.5:LRA=11" if loudnorm else None
            if af:
                cmd += ["-af", af]
            cmd += ["-c:a", "aac", "-b:a", "160k", "-ar", "48000"]
        else:
            cmd += ["-an"]
        cmd.append(out)
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        if p.returncode != 0:
            results.append({"platform": name, "out": out, "ok": False,
                            "error": (p.stderr or "")[:300]})
            continue
        info = _probe(out)
        ok = (info["width"] == int(w) and info["height"] == int(h)
              and abs(info["duration"] - src_info["duration"]) <= 0.5)
        results.append({"platform": name, "label": spec["label"], "out": out,
                        "width": info["width"], "height": info["height"],
                        "duration": round(info["duration"], 3),
                        "bytes": os.path.getsize(out), "ok": ok,
                        "skipped": False})
    manifest = {"src": os.path.abspath(src), "src_info": src_info,
                "fingerprint": fingerprint, "params": params,
                "results": results,
                "ok": all(r["ok"] for r in results)}
    tmp = manifest_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    os.replace(tmp, manifest_path)
    manifest["manifest"] = manifest_path
    return manifest


# ============================================================ موزّع للدمج
FEATURE_OPS = ("chapters", "platforms")


def feature_op(body: dict, project=None, master: str | None = None,
               out_dir: str = ".") -> dict:
    """نقطة دمج واحدة (CLI/HTTP عند الأب):
      {op:'chapters', duration?, min_chapter?}  من كابشن المشروع المفتوح
      {op:'platforms', presets?, mode?, ...}    من master (آخر تصدير)"""
    op = str((body or {}).get("op") or "")
    if op == "chapters":
        if project is None:
            raise ValueError("chapters يحتاج مشروعًا مفتوحًا")
        return write_chapters(
            project, out_dir, duration=body.get("duration"),
            min_chapter=float(body.get("min_chapter") or 10.0))
    if op == "platforms":
        if not master:
            raise ValueError("platforms يحتاج master (صدّر أولًا)")
        return export_platforms(
            master, out_dir,
            presets=tuple(body.get("presets")
                          or ("يوتيوب", "شورتس", "تيك-توك", "مربع")),
            mode=str(body.get("mode") or "pad"),
            loudnorm=bool(body.get("loudnorm")),
            overwrite=bool(body.get("overwrite")))
    raise ValueError(f"عملية ميزة غير معروفة: {op!r} ({'/'.join(FEATURE_OPS)})")

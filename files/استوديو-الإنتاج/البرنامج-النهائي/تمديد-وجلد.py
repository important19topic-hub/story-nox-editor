#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تمديد التايملاين بسحب القص + حماية جلد أدق — وحدة جديدة مستقلة (عامل ب)
======================================================================
محلية مجانية، بعيدًا عن متصفح المستخدم، بلا ثري دي/نشر/مدفوع.
لا تعدّل برنامج.py ولا سحب-قص-وغراف.py ولا تلوين-حر-وسكوب.py؛
الدمج عند المنسّق (نقاط الدمج الدقيقة آخر هذه الترويسة).

السياق المفحوص فعليًا قبل الكتابة:
- مدة التايملاين مشتقة لا مخزّنة: Timeline.duration = أكبر نهاية كليب
  (تحسين-مكتبة/أ/نموذج-متعدد-المسارات.py:180)، وtimeline_view يعرضها
  TL.duration. فتمديد آخر كليب يمدّد المدة تلقائيًا في النموذج.
- op القص في الخادم (برنامج.py UiState._apply، فرع trim/end) لا تلجم
  عند مدة التايملاين أصلًا: delta موجب يزيد duration/source_out بلا
  سقف (اللجم الوحيد MIN_CLIP=0.1 من الأسفل). اللجم عند نهاية
  التايملاين في الواجهة فقط: سحب-قص-وغراف.py computeTrimDelta يجعل
  hi=timelineDur-end، والمسار overflow:hidden فلا معاينة أبعد.
- اتجاه الشاشة: الواجهة RTL، مقبض النهاية .hend عند left:0
  (برنامج.py:635) والزمن اللاحق يسارًا؛ فالتمديد على الشاشة سحبٌ
  لليسار (rawDt=-(dx)/laneW*dur موجب). «لليمين» في التكليف تُقرأ
  «لأبعد زمنيًا»؛ المنطق هنا delta>0 بعد نهاية التايملاين أيًّا كان
  اتجاه الشاشة، ولا يُنفَّذ سحب يميني يقصّر بوصفه تمديدًا.
- حماية الجلد القائمة (تلوين-حر-وسكوب.py skin_weight): بوابات HSL
  hue 12..44±8، sat 0.16..0.72±0.10، light 0.20..0.85±0.12، وR>G>B
  ناعمة. تفوّت الجلد العميق (light<0.2) والشاحب جدًا، وتحمي خشبًا/
  رملًا/بيجًا كثيرًا (قياس قبل/بعد في benchmark_skin أدناه).

ما تضيفه هذه الوحدة:
1) تمديد بسحب حافة النهاية (أي كليب، لا الأخير فقط):
   - extend_trim(...) منطق نقي: delta/new_end/timeline_before/
     timeline_after/extended_by/clamped_to_max/snapped_to/preview_dur.
     السقف المعلن MAX_TIMELINE_SEC=7200ث (ساعتان) بدل لجم نهاية
     التايملاين الحالية؛ سناب لحواف الكليبات الأخرى والمؤشر ونهاية
     التايملاين القديمة، لقط 0.05ث (Alt: بلا سناب ولقط 0.01ث كما
     القائم)، وحد MIN_CLIP عند التقصير.
   - patch_extend_html(html) -> (html, report) بنفس عقد الباتشات
     القائمة، idempotent: يعترض .handle.hend فقط بمستمع window
     بمرحلة capture (يسبق مستمع document في سحب-قص-وغراف فيمنع
     سحبه الملجوم لهذه الحافة؛ hstart والنقل وبين المسارات لا
     تُلمس). معاينة حية بإعادة تحجيم كل الكليبات على viewDur فيه
     هامش تمديد (للكليب الأخير من لحظة الإمساك، ولغيره عند تجاوز
     المدة الحالية) ويكبر تدريجيًا مع إعادة تثبيت المؤشر حتى يبقى
     مقبض الحافة تحت المؤشر؛ تولتيب يعرض مدة التايملاين قبل←بعد
     ومقدار التمديد والسقف عند اللجم؛ Escape/pointercancel يعيد كل
     الأنماط ولا يرسل؛ عند الإفلات op القائمة نفسها
     {op:'trim',clip_id,edge:'end',delta} وإن تغيّر delta فقط.
   - apply_extend_op_to_project_dict(project_dict, body): تطبيق نقي
     على dict مشروع بنفس دلالة الخادم + لجم السقف وتقرير
     timeline_before/after/extended_by/clamped_to_max، و
     validate_extend_delta(...) صارمة ترفع عند تجاوز السقف — لأن
     فرع trim في الخادم حاليًا بلا سقف أقصى إطلاقًا.
2) حماية جلد أدق skin_weight_v2(rgb) 0..1:
   نموذج متعدد الفضاءات بمسافة لونية ناعمة: غاوسيانان في CbCr
   (نموذج فاتح/متوسط Cb≈103,Cr≈157 ونموذج عميق Cb≈113,Cr≈146 —
   الجلد الأعمق ينزاح Cb أعلى وCr أدنى)، بوابة hue أضيق من الأعلى
   (8..34±8 تقطع الرمل الأصفر)، تشبّع HSV لا HSL (HSL يتشبّع قرب
   الأبيض فيفوّت الشاحب)، light أوسع (0.05..0.95 يلتقط العميق
   والشاحب)، ونسبتا R/G وG/B (الخشب G/B مرتفعة ~1.8-2.1 مقابل
   جلد ≤~1.6؛ الأحمر/البرتقالي R/G وCr مرتفعان). الوزن حاصل ضرب
   البوابات في الغاوسيان، ناعم كله بلا عتبات صلبة.
   free_hsl_weight_v2/apply_free_hsl_array_v2: نفس عقد HSL الحر
   القائم مع skin_weight_v2 مكان الهيورستك.
   benchmark_skin(): قياس قبل/بعد على عينات مرسومة يدويًا (درجات
   جلد متنوعة + إضاءات، مقابل خشب/رمل/أحمر/بيج قريب): متوسط وزن،
   وكشف عند عتبة 0.5 (TP/FN/FP/TN ودقة/استدعاء/F1) وقوائم الفوات
   والإنذارات الكاذبة بأسمائها.

نقاط الدمج عند المنسّق بدقة:
أ) الواجهة: بعد سطر trim_graph في سلسلة الباتشات (برنامج.py:873)
   مباشرة:
       HTML, _EXTEND_REPORT = _load("final_extend_skin", os.path.join(
           HERE, "تمديد-وجلد.py")).patch_extend_html(HTML)
   (window-capture يجعله يعمل حتى لو قُدّم، لكن الترتيب هذا هو
   المقصود والمختبَر.)
ب) op: لا op جديدة؛ الإفلات يرسل trim/end القائمة والخادم يمدّد
   فعلًا والمدة المشتقة تكبر. لفرض السقف خادميًا (موصى به، لأن
   API مباشرة تتجاوز سقف الواجهة): في UiState._apply فرع trim/end
   قبل تعديل clip، استدعِ validate_extend_delta(
   self.project.timeline.duration, clip.timeline_start+clip.length,
   delta) أو طبّق اللجم من extend_trim واعرض clamped_to_max في
   detail. لم يُعدَّل برنامج.py هنا.
ج) الجلد: في تلوين-حر-وسكوب.py free_hsl_weight (سطر skin_weight
   داخلها) استبدل skin_weight(rgb,hue,sat,light) بـ
   skin_weight_v2(rgb) من هذه الوحدة، أو استخدم
   apply_free_hsl_array_v2 من هنا مباشرة. التوقيع rgb float [0,1]
   (...,3) والخرج (...) 0..1 كالقائم.

حدود صريحة:
- عينات الجلد RGB مرسومة يدويًا لا صورًا حقيقية ولا داتاست موسومة؛
  الأرقام مقارنة نسبية قبل/بعد على نفس العينات، لا دقة ميدانية.
  البيج/الجلد الصناعي القريب لونيًا يبقى إنذارًا كاذبًا بنيويًا —
  لا فصل لوني وحده بين (230,190,170) وجلد شاحب. إضاءة ملوّنة قوية
  (أحمر مسرحي/أخضر) قد تفوّت الجلد أو تحمي غيره؛ راجع بصريًا.
- تمديد كليب غير أخير فوق كليبات لاحقة في مساره قد يخلق تداخلًا؛
  الخادم القائم يسمح به في القص أصلًا ولم يُضف منع هنا (السناب
  لحواف الجيران يساعد على التلاصق لا يفرضه).
- مصدر الكليب: تمديد duration/source_out أبعد من مادة المصدر
  الفعلية يقرره الرندر القائم (تجميد/تكرار/خطأ) — لا فحص طول
  مصدر هنا لأن timeline_view لا يعرضه.
- اختبار DOM محاكاة node وهمية + node --check، لا متصفح حقيقي
  ولا لمس/هاتف فعلي؛ إعادة التحجيم أثناء السحب لم تُرَ بصريًا.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np

VERSION = "extend-skin/1"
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
MAX_TIMELINE_SEC = 7200.0     # سقف معلن: ساعتان لأي تايملاين بعد التمديد


def _r3_js(v) -> float:
    """تقريب مرآة Math.round في JS (نحو +∞ عند النصف) لا round بايثون."""
    return math.floor(float(v) * 1000.0 + 0.5) / 1000.0


# ============================================================ 1) منطق التمديد
def extend_trim(start, end, raw_dt, timeline_dur, other_max_end=None,
                snap_targets=(), snap_threshold=0.12, grid=0.05,
                min_clip=MIN_CLIP, max_timeline=MAX_TIMELINE_SEC) -> dict:
    """حساب قص/تمديد حافة نهاية نقي — مرآة computeExtendTrim في JS حرفيًا.

    raw_dt إزاحة الحافة المطلوبة بالثواني (موجب = لأبعد زمنيًا).
    لا لجم عند timeline_dur: اللجم الوحيد سقف max_timeline لنهاية
    الكليب (وبالتالي للمدة المشتقة) وmin_clip عند التقصير.
    other_max_end أكبر نهاية بقية الكليبات؛ إن غاب افُترض timeline_dur
    (فلا تنكمش المدة المحسوبة دون الحالية بغير علم).
    يرجع delta/new_start/new_end/new_duration/timeline_before/
    timeline_after/extended_by/clamped_to_max/snapped_to/preview_dur.
    """
    start, end, raw_dt = float(start), float(end), float(raw_dt)
    timeline_dur = float(timeline_dur)
    duration = end - start
    if duration <= 0:
        raise ValueError("مدة كليب غير موجبة")
    if not (math.isfinite(raw_dt) and math.isfinite(timeline_dur)):
        raise ValueError("raw_dt/timeline_dur يجب أن يكونا منتهيين")
    if max_timeline is None or float(max_timeline) <= 0:
        raise ValueError("max_timeline يجب أن يكون موجبًا")
    target = end + raw_dt
    snapped_to = None
    best = None
    for t in snap_targets or ():
        d = abs(float(t) - target)
        if d <= snap_threshold and (best is None or d < best[0]):
            best = (d, float(t))
    if best is not None:
        target, snapped_to = best[1], _r3_js(best[1])
    elif grid:
        target = math.floor(target / grid + 0.5) * grid
    lo = float(min_clip) - duration
    hi = float(max_timeline) - end
    raw_delta = target - end
    delta = _r3_js(min(hi, max(lo, raw_delta)))
    new_end = _r3_js(end + delta)
    other = timeline_dur if other_max_end is None else float(other_max_end)
    timeline_after = _r3_js(max(other, new_end))
    return {
        "delta": delta,
        "new_start": start,
        "new_end": new_end,
        "new_duration": _r3_js(new_end - start),
        "timeline_before": timeline_dur,
        "timeline_after": timeline_after,
        "extended_by": _r3_js(max(0.0, timeline_after - timeline_dur)),
        "clamped_to_max": bool(raw_delta > hi),
        "snapped_to": snapped_to,
        "preview_dur": _r3_js(max(timeline_dur, timeline_after)),
        "max_timeline": float(max_timeline),
    }


def validate_extend_delta(timeline_dur, clip_end, delta,
                          max_timeline=MAX_TIMELINE_SEC) -> float:
    """فحص صارم لسقف التمديد (لخطّاف الخادم): يرفع ValueError إن
    تجاوزت نهاية الكليب بعد delta السقف المعلن. يرجع المدة الجديدة
    المتوقعة للتايملاين بافتراض هذا الكليب هو الأبعد أو سيصيره."""
    delta = float(delta)
    if not math.isfinite(delta):
        raise ValueError("delta يجب أن يكون منتهيًا")
    new_end = float(clip_end) + delta
    if new_end > float(max_timeline) + 1e-9:
        raise ValueError(
            f"تمديد يتجاوز سقف التايملاين المعلن {float(max_timeline):.0f}ث "
            f"(نهاية الكليب ستصير {new_end:.3f}ث)")
    return _r3_js(max(float(timeline_dur), new_end))


def _dict_clip_length(clip: dict):
    if clip.get("duration") is not None:
        return float(clip["duration"])
    if clip.get("source_out") is not None:
        return float(clip["source_out"]) - float(clip.get("source_in") or 0)
    return None


def apply_extend_op_to_project_dict(project: dict, body: dict) -> dict:
    """تطبيق op قص نهاية (مع تمديد محتمل) على dict مشروع، نقيًا.

    body: {op:'trim', clip_id, edge:'end', delta} — نفس جسم الواجهة.
    يلجم عند MAX_TIMELINE_SEC وMIN_CLIP كما extend_trim (لا يرفع عند
    السقف، بل يبلّغ clamped_to_max)، ويعدّل duration/source_out في
    مكانهما كما فرع الخادم. يرجع detail فيه timeline_before/after.
    """
    if not isinstance(body, dict) or str(body.get("op") or "") != "trim":
        raise ValueError("op يجب أن تكون trim")
    if str(body.get("edge") or "") != "end":
        raise ValueError("هذه الوحدة لحافة end فقط (التمديد)")
    delta = body.get("delta")
    if not isinstance(delta, (int, float)) or isinstance(delta, bool) \
            or not math.isfinite(float(delta)):
        raise ValueError("trim يحتاج delta رقميًا منتهيًا بالثواني")
    tracks = ((project.get("timeline") or {}).get("tracks") or [])
    found = None
    ends = []
    for tr in tracks:
        for c in tr.get("clips") or []:
            length = _dict_clip_length(c)
            if length is None:
                continue
            ends.append((c.get("id"),
                         float(c.get("timeline_start") or 0) + length))
            if c.get("id") == body.get("clip_id"):
                found = (tr, c, length)
    if found is None:
        raise ValueError(f"كليب غير موجود أو بلا مدة محسومة: "
                         f"{body.get('clip_id')!r}")
    track, clip, length = found
    start = float(clip.get("timeline_start") or 0)
    end = start + length
    timeline_before = max((e for _, e in ends), default=0.0)
    other_max = max((e for cid, e in ends if cid != clip.get("id")),
                    default=0.0)
    res = extend_trim(start, end, float(delta), timeline_before,
                      other_max_end=other_max, grid=None)
    applied = res["delta"]
    if clip.get("duration") is not None:
        clip["duration"] = _r3_js(float(clip["duration"]) + applied)
    if clip.get("source_out") is not None:
        clip["source_out"] = _r3_js(float(clip["source_out"]) + applied)
    return {"clip_id": clip.get("id"), "track_id": track.get("id"),
            "edge": "end", "applied_delta": applied,
            "start": _r3_js(start), "duration": res["new_duration"],
            "timeline_before": res["timeline_before"],
            "timeline_after": res["timeline_after"],
            "extended_by": res["extended_by"],
            "clamped_to_max": res["clamped_to_max"],
            "max_timeline": res["max_timeline"]}


# ============================================================ باتش الواجهة
_UI_SNIPPET = r"""
<style>
#extendTip{position:fixed;z-index:__DT:ui.extend_tip_z_index__;pointer-events:none;display:none;
 background:__DT:colors.ui_bg__;color:__DT:colors.ui_accent__;border:__DT_PX:spacing.ui_border_width_px__ solid __DT:colors.ui_accent__;border-radius:__DT_PX:radii.ui_card_px__;
 padding:__DT_PX:spacing.badge_padding_px__;font-size:__DT_PX:fonts.badge_size_px__;direction:rtl}
#extendSnap{position:absolute;top:0;bottom:0;width:__DT_PX:spacing.ui_extend_snap_line_width_px__;background:__DT:colors.ui_accent__;
 z-index:__DT:ui.extend_snap_z_index__;pointer-events:none;display:none}
</style>
<script>
/*__TIMELINE_EXTEND_V1__ تمديد مدة التايملاين بسحب حافة نهاية الكليب.
   يعترض .handle.hend فقط بمستمع window capture فيسبق سحب القص
   الملجوم عند مدة التايملاين؛ hstart/النقل لا يُلمسان. السقف المعلن
   MAX_TIMELINE_SEC. يعتمد على globals الواجهة عند الاستدعاء: TL, SEL,
   editOp, show. RTL: التمديد سحب لليسار على الشاشة (زمن لاحق). */
(function(){
'use strict';
var MAX_TIMELINE_SEC=7200,MIN_CLIP_JS=0.1;
function clamp(v,a,b){return Math.min(b,Math.max(a,v))}
function r3(v){return Math.round(v*1000)/1000}
/* منطق تمديد نقي — مرآة extend_trim في بايثون حرفيًا */
function computeExtendTrim(o){
 var duration=o.end-o.start,target=o.end+o.rawDt,snappedTo=null,best=null;
 (o.snapTargets||[]).forEach(function(t){
  var d=Math.abs(t-target);
  if(d<=o.snapThreshold&&(best===null||d<best[0]))best=[d,t]});
 if(best){target=best[1];snappedTo=r3(best[1])}
 else if(o.grid)target=Math.round(target/o.grid)*o.grid;
 var lo=(o.minClip||MIN_CLIP_JS)-duration;
 var hi=(o.maxTimeline||MAX_TIMELINE_SEC)-o.end;
 var rawDelta=target-o.end;
 var delta=r3(clamp(rawDelta,lo,hi));
 var newEnd=r3(o.end+delta);
 var other=(o.otherMaxEnd!=null?o.otherMaxEnd:o.timelineDur);
 var timelineAfter=r3(Math.max(other,newEnd));
 return{delta:delta,newStart:o.start,newEnd:newEnd,
  newDuration:r3(newEnd-o.start),timelineBefore:o.timelineDur,
  timelineAfter:timelineAfter,
  extendedBy:r3(Math.max(0,timelineAfter-o.timelineDur)),
  clampedToMax:rawDelta>hi,snappedTo:snappedTo,
  previewDur:r3(Math.max(o.timelineDur,timelineAfter)),
  maxTimeline:o.maxTimeline||MAX_TIMELINE_SEC}}
var API={computeExtendTrim:computeExtendTrim,
 MAX_TIMELINE_SEC:MAX_TIMELINE_SEC,MIN_CLIP:MIN_CLIP_JS};
if(typeof module!=='undefined'&&module.exports)module.exports=API;
if(typeof document==='undefined')return;
window.__timelineExtend=API;
function getTL(){return (typeof TL!=='undefined')?TL:null}
function findClip(el,lane){
 var tl=getTL();if(!tl)return null;
 var id=el.dataset?el.dataset.clipId:null;
 var all=[];tl.tracks.forEach(function(tr){tr.clips.forEach(function(c){all.push(c)})});
 if(id){var f=all.filter(function(c){return c.id===id})[0];if(f)return f}
 var dur=Math.max(tl.duration,0.1);
 var right=parseFloat(el.style.right)||0,width=parseFloat(el.style.width)||0;
 var trackId=lane&&lane.dataset?lane.dataset.trackId:null;
 var best=null,bestD=1e9;
 all.forEach(function(c){if(trackId&&c.track_id!==trackId)return;
  var d=Math.abs(c.start/dur*100-right)+Math.abs(c.duration/dur*100-width);
  if(d<bestD){bestD=d;best=c}});
 return bestD<2?best:null}
var tip=null,snapLine=null;
function ensureHelpers(){
 if(!tip){tip=document.createElement('div');tip.id='extendTip';
  document.body.appendChild(tip)}
 if(!snapLine){snapLine=document.createElement('div');snapLine.id='extendSnap'}}
window.addEventListener('pointerdown',function(e){
 var handle=e.target&&e.target.closest?e.target.closest('.handle.hend'):null;
 if(!handle)return;
 var el=handle.closest('.clip'),lane=handle.closest('.lane');
 var tl=getTL();if(!el||!lane||!tl)return;
 var c=findClip(el,lane);if(!c)return;   /* لا بيانات: اترك القائم يعمل */
 if(e.button!==undefined&&e.button!==0)return;
 e.preventDefault();e.stopPropagation();
 if(e.stopImmediatePropagation)e.stopImmediatePropagation();
 ensureHelpers();
 var dur0=Math.max(tl.duration,0.1);
 var laneW=Math.max(lane.getBoundingClientRect().width,1);
 /* هامش معاينة: للكليب الأخير من الإمساك (نهايته عند حافة المسار
    فلا مكان للتمديد بلا تحجيم)، ولغيره يبدأ viewDur=dur0 ويكبر عند
    تجاوز المدة الحالية فقط — فقصّ كليب داخلي لا يغيّر التحجيم. */
 var isLast=c.end>=dur0-0.001;
 var viewDur=isLast?Math.min(MAX_TIMELINE_SEC,
   dur0+Math.max(0,Math.min(MAX_TIMELINE_SEC-dur0,Math.max(5,dur0*0.35))))
   :dur0;
 var x0=e.clientX,pid=e.pointerId,done=false,result=null;
 SEL=c;
 document.querySelectorAll('.clip.sel').forEach(function(x){x.classList.remove('sel')});
 el.classList.add('sel');
 var clipEls=[];
 document.querySelectorAll('.clip').forEach(function(x){
  clipEls.push({el:x,clip:findClip(x,x.closest?x.closest('.lane'):null),
   right:x.style.right,width:x.style.width})});
 var targets=[dur0],otherMax=0;
 var vid=document.getElementById('vid');
 if(vid&&isFinite(vid.currentTime))targets.push(r3(vid.currentTime));
 tl.tracks.forEach(function(tr){tr.clips.forEach(function(o){
  if(o.id!==c.id){targets.push(o.start);targets.push(o.end);
   if(o.end>otherMax)otherMax=o.end}})});
 try{handle.setPointerCapture(pid)}catch(_){}
 lane.appendChild(snapLine);
 function compute(ev){
  var rawDt=-(ev.clientX-x0)/laneW*viewDur; /* RTL: يسار = لاحقًا */
  return computeExtendTrim({start:c.start,end:c.end,rawDt:rawDt,
   timelineDur:dur0,otherMaxEnd:otherMax,
   snapTargets:ev.altKey?[]:targets,
   snapThreshold:__DT:spacing.ui_extend_snap_threshold_px__/laneW*viewDur,grid:ev.altKey?0.01:0.05,
   maxTimeline:MAX_TIMELINE_SEC})}
 function preview(ev){
  result=compute(ev);
  /* نمو التحجيم عند الاقتراب من حافة العرض أثناء تمديد فعلي، مع
     إعادة تثبيت x0 حتى يبقى rawDt نفسه وتبقى الحافة تحت المؤشر */
  if(result.extendedBy>0&&result.newEnd>viewDur*0.92
     &&viewDur<MAX_TIMELINE_SEC){
   var newView=Math.min(MAX_TIMELINE_SEC,
     Math.max(viewDur*1.6,result.newEnd*1.25));
   if(newView>viewDur){
    x0=ev.clientX-(ev.clientX-x0)*viewDur/newView;
    viewDur=newView;result=compute(ev)}}
  clipEls.forEach(function(it){if(!it.clip)return;
   var s=it.clip.id===c.id?result.newStart:it.clip.start;
   var d=it.clip.id===c.id?result.newDuration:it.clip.duration;
   it.el.style.right=(s/viewDur*100)+'%';
   it.el.style.width=Math.max(d/viewDur*100,__DT:ui.extend_min_clip_width_pct__)+'%'});
  if(result.snappedTo!==null&&result.snappedTo<=viewDur){
   snapLine.style.display='block';
   snapLine.style.right=(result.snappedTo/viewDur*100)+'%'}
  else snapLine.style.display='none';
  tip.style.display='block';
  tip.style.left=(ev.clientX+__DT:spacing.ui_extend_tip_offset_x_px__)+'px';tip.style.top=(ev.clientY-__DT:spacing.ui_extend_tip_offset_y_px__)+'px';
  tip.textContent=(result.extendedBy>0?'تمديد نهاية ':'قص نهاية ')+c.id+': '+
   result.newStart.toFixed(2)+'–'+result.newEnd.toFixed(2)+'ث · كليب '+
   result.newDuration.toFixed(2)+'ث · تايملاين '+dur0.toFixed(2)+'←'+
   result.timelineAfter.toFixed(2)+'ث'+
   (result.extendedBy>0?' (+'+result.extendedBy.toFixed(2)+')':'')+
   ' · Δ '+(result.delta>=0?'+':'')+result.delta.toFixed(2)+
   (result.snappedTo!==null?' · سناب '+result.snappedTo.toFixed(2):'')+
   (result.clampedToMax?' · سقف '+MAX_TIMELINE_SEC+'ث':'');
  var si=document.getElementById('selInfo');
  if(si)si.textContent='المحدد: '+c.id+' · '+result.newStart+'–'+
   result.newEnd+'ث (معاينة '+(result.extendedBy>0?'تمديد':'قص')+
   '، تايملاين '+result.timelineAfter+'ث)'}
 function cleanup(){handle.removeEventListener('pointermove',mv);
  handle.removeEventListener('pointerup',up);
  handle.removeEventListener('pointercancel',cancel);
  document.removeEventListener('keydown',esc,true);
  tip.style.display='none';snapLine.style.display='none';
  if(snapLine.parentNode)snapLine.parentNode.removeChild(snapLine)}
 function restore(){clipEls.forEach(function(it){
   it.el.style.right=it.right;it.el.style.width=it.width});
  var si=document.getElementById('selInfo');
  if(si)si.textContent='المحدد: '+c.id+' · '+c.start+'–'+c.end+'ث'}
 function mv(ev){if(ev.pointerId===pid)preview(ev)}
 function cancel(ev){if(ev&&ev.pointerId!==undefined&&ev.pointerId!==pid)return;
  if(done)return;done=true;cleanup();restore()}
 function esc(ev){if(ev.key==='Escape'){ev.stopPropagation();cancel()}}
 function up(ev){if(ev.pointerId!==pid||done)return;done=true;
  preview(ev);cleanup();restore();
  window.__suppressClickUntil=Date.now()+350;
  if(result&&result.delta!==0&&typeof editOp==='function')
   editOp({op:'trim',clip_id:c.id,edge:'end',delta:result.delta},
    (result.extendedBy>0?'مُدّد التايملاين إلى '
     +result.timelineAfter+'ث بقص ':'قُصّ ')+c.id)}
 handle.addEventListener('pointermove',mv);
 handle.addEventListener('pointerup',up);
 handle.addEventListener('pointercancel',cancel);
 document.addEventListener('keydown',esc,true);
 preview(e);
},true);
})();
</script>
"""


def ui_snippet(tokens=None) -> str:
    """Q2: ألوان/مقاسات التولتيب من design-tokens.json الواحد."""
    return _design_q2.fill_placeholders(
        _UI_SNIPPET, tokens or TOKENS).strip()


def patch_extend_html(html: str) -> tuple:
    """يضيف تمديد التايملاين بسحب حافة النهاية. idempotent.

    يُطبَّق بعد patch_pointer_trim_html في سلسلة الباتشات؛ مستمعه
    window-capture فيسبق سحب القص الملجوم لحافة النهاية وحدها.
    يرجع (html_جديد, تقرير) بنفس عقد الباتشات القائمة.
    """
    report = {"applied": 0, "already_patched": False, "missing": [],
              "max_timeline_sec": MAX_TIMELINE_SEC}
    if "__TIMELINE_EXTEND_V1__" in html:
        report["already_patched"] = True
        return html, report
    snippet = ui_snippet()
    if "</body>" in html:
        out = html.replace("</body>", snippet + "\n</body>", 1)
    else:
        report["missing"].append("</body> — أُلحق المقتطف في آخر الملف")
        out = html + "\n" + snippet
    report["applied"] = 1
    return out, report


patch_html = patch_extend_html


def extract_js(html: str) -> list:
    return re.findall(r"<script>(.*?)</script>", html, re.S)


# ============================================================ 2) حماية الجلد
def _rgb_to_hsl_hsv(rgb):
    """RGB (...,3) float [0,1] ← (hue°, sat_hsl, light, sat_hsv, value)."""
    a = np.asarray(rgb, dtype=np.float64)
    mx, mn = a.max(axis=-1), a.min(axis=-1)
    chroma = mx - mn
    light = (mx + mn) / 2.0
    denom = 1.0 - np.abs(2.0 * light - 1.0)
    sat = np.where(denom > 1e-9, chroma / np.maximum(denom, 1e-9), 0.0)
    sat_v = np.where(mx > 1e-9, chroma / np.maximum(mx, 1e-9), 0.0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    hue = np.zeros_like(mx)
    nz = chroma > 1e-9
    safe = np.where(nz, chroma, 1.0)
    idx = nz & (mx == r)
    hue[idx] = (60.0 * ((g - b) / safe) % 360.0)[idx]
    idx = nz & (mx == g)
    hue[idx] = (60.0 * ((b - r) / safe) + 120.0)[idx]
    idx = nz & (mx == b)
    hue[idx] = (60.0 * ((r - g) / safe) + 240.0)[idx]
    return (hue % 360.0, np.clip(sat, 0.0, 1.0), light,
            np.clip(sat_v, 0.0, 1.0), mx)


def _hsl_to_rgb(hue, sat, light):
    h = (np.asarray(hue, dtype=np.float64) % 360.0) / 60.0
    s = np.clip(np.asarray(sat, dtype=np.float64), 0.0, 1.0)
    l = np.clip(np.asarray(light, dtype=np.float64), 0.0, 1.0)
    c = (1.0 - np.abs(2.0 * l - 1.0)) * s
    x = c * (1.0 - np.abs(h % 2.0 - 1.0))
    m = l - c / 2.0
    z = np.zeros_like(c)
    conds = [(h < 1), (h < 2), (h < 3), (h < 4), (h < 5), (h >= 5)]
    r = np.select(conds, [c, x, z, z, x, c]) + m
    g = np.select(conds, [x, c, c, x, z, z]) + m
    b = np.select(conds, [z, z, x, c, c, x]) + m
    return np.stack([r, g, b], axis=-1)


def _smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _gate(v, lo, hi, soft):
    return (_smoothstep((v - (lo - soft)) / max(soft, 1e-9))
            * (1.0 - _smoothstep((v - hi) / max(soft, 1e-9))))


# نموذجا CbCr (JPEG كامل المدى، 0..255): فاتح/متوسط وعميق
_SKIN_CbCr = ((103.0, 157.0, 9.0, 11.0), (113.0, 146.0, 8.0, 10.0))


def skin_weight_v2(rgb):
    """وزن جلد-شبيه 0..1 أدق من هيورستك تلوين-حر-وسكوب (انظر الترويسة).

    rgb float [0,1] بشكل (...,3)؛ الخرج (...) بنفس الشكل دون القناة.
    """
    a = np.asarray(rgb, dtype=np.float64)
    hue, _sat_hsl, light, sat_v, _value = _rgb_to_hsl_hsv(a)
    r255, g255, b255 = a[..., 0] * 255.0, a[..., 1] * 255.0, a[..., 2] * 255.0
    cb = 128.0 - 0.168736 * r255 - 0.331264 * g255 + 0.5 * b255
    cr = 128.0 + 0.5 * r255 - 0.418688 * g255 - 0.081312 * b255
    gauss = np.zeros_like(cb)
    for cb0, cr0, s_cb, s_cr in _SKIN_CbCr:
        gauss = np.maximum(gauss, np.exp(-0.5 * (
            ((cb - cb0) / s_cb) ** 2 + ((cr - cr0) / s_cr) ** 2)))
    w = gauss
    w = w * _gate(hue, 8.0, 34.0, 8.0)          # رمل أصفر hue>~38 يُقطع
    w = w * _gate(sat_v, 0.12, 0.72, 0.12)      # HSV: شاحب يدخل، مشبّع يخرج
    w = w * _gate(light, 0.05, 0.95, 0.05)      # عميق وشاحب جدًا يدخلان
    w = w * _gate(r255 / np.maximum(g255, 1.0), 1.03, 1.90, 0.35)
    w = w * _gate(g255 / np.maximum(b255, 1.0), 1.03, 1.65, 0.25)
    return np.clip(w, 0.0, 1.0)


def skin_weight_v1_replica(rgb):
    """نسخة طبق الأصل من هيورستك تلوين-حر-وسكوب.skin_weight — احتياط
    قياس فقط إن غاب الملف القائم؛ benchmark يفضّل استيراد الأصل."""
    a = np.asarray(rgb, dtype=np.float64)
    hue, sat, light, _sv, _v = _rgb_to_hsl_hsv(a)
    w = _gate(hue, 12.0, 44.0, 8.0)
    w = w * _gate(sat, 0.16, 0.72, 0.10)
    w = w * _gate(light, 0.20, 0.85, 0.12)
    order = _smoothstep((a[..., 0] - a[..., 1]) / 0.08) \
        * _smoothstep((a[..., 1] - a[..., 2]) / 0.05)
    return np.clip(w * order, 0.0, 1.0)


def _old_skin_weight():
    """skin_weight القائمة فعليًا من تلوين-حر-وسكوب.py إن وُجدت."""
    path = os.path.join(HERE, "تلوين-حر-وسكوب.py")
    if os.path.isfile(path):
        try:
            spec = importlib.util.spec_from_file_location(
                "extend_skin_old_color", path)
            mod = importlib.util.module_from_spec(spec)
            sys.modules["extend_skin_old_color"] = mod
            spec.loader.exec_module(mod)
            return mod.skin_weight, "تلوين-حر-وسكوب.py:skin_weight (الأصل)"
        except Exception:
            pass
    return skin_weight_v1_replica, "نسخة طبق الأصل (الأصل غير متاح)"


def free_hsl_weight_v2(rgb, center_deg, width_deg=30.0, feather_deg=20.0,
                       skin_protect=0.0, sat_gate=0.06):
    """خريطة وزن HSL الحر بعقد free_hsl_weight القائم، بحماية جلد v2."""
    hue, sat, _light, _sv, _v = _rgb_to_hsl_hsv(rgb)
    d = np.abs((hue - float(center_deg) + 180.0) % 360.0 - 180.0)
    half = float(width_deg) / 2.0
    if feather_deg <= 0:
        w = (d <= half).astype(np.float64)
    else:
        w = 1.0 - _smoothstep((d - half) / float(feather_deg))
    if sat_gate > 0:
        w = w * _smoothstep(sat / sat_gate)
    if skin_protect > 0:
        w = w * (1.0 - float(skin_protect) * skin_weight_v2(rgb))
    return w


def apply_free_hsl_array_v2(rgb_u8, center_deg, width_deg=30.0,
                            feather_deg=20.0, hue_shift=0.0,
                            saturation=0.0, lightness=0.0,
                            skin_protect=0.0):
    """HSL حر على مصفوفة uint8 (H,W,3) بحماية جلد v2 — عقد القائم نفسه."""
    for name, v, lo, hi in (("center_deg", center_deg, 0, 360),
                            ("width_deg", width_deg, 0, 360),
                            ("feather_deg", feather_deg, 0, 180),
                            ("hue_shift", hue_shift, -180, 180),
                            ("saturation", saturation, -1, 1),
                            ("lightness", lightness, -1, 1),
                            ("skin_protect", skin_protect, 0, 1)):
        if not math.isfinite(float(v)) or not (lo <= float(v) <= hi):
            raise ValueError(f"{name} خارج [{lo},{hi}]: {v}")
    if width_deg <= 0:
        raise ValueError("width_deg يجب أن يكون > 0")
    a = np.asarray(rgb_u8, dtype=np.float64) / 255.0
    hue, sat, light, _sv, _v = _rgb_to_hsl_hsv(a)
    w = free_hsl_weight_v2(a, center_deg, width_deg, feather_deg,
                           skin_protect)
    out = _hsl_to_rgb(hue + hue_shift * w,
                      np.clip(sat + saturation * w, 0.0, 1.0),
                      np.clip(light + lightness * w, 0.0, 1.0))
    out = np.where(w[..., None] > 0, out, a)
    return np.round(np.clip(out, 0.0, 1.0) * 255.0).astype(np.uint8)


# عينات مرسومة يدويًا للقياس قبل/بعد (ليست صورًا ولا داتاست موسومة)
SKIN_SAMPLES = [
    ("شاحب جدًا", (255, 224, 196)), ("فاتح", (241, 194, 165)),
    ("فاتح-متوسط", (224, 172, 138)), ("متوسط", (198, 134, 102)),
    ("متوسط-عميق", (172, 110, 78)), ("عميق", (141, 85, 56)),
    ("عميق+", (110, 64, 42)), ("عميق++", (84, 48, 32)),
    ("الأعمق", (60, 34, 24)), ("فاتح وردي", (236, 188, 160)),
    ("حنطي", (210, 150, 115)), ("بني فاتح", (160, 105, 70)),
    ("بني", (120, 72, 45)), ("بني عميق", (95, 58, 38)),
    ("شاحب2", (250, 214, 186)), ("فاتح2", (232, 176, 142)),
    ("متوسط2", (205, 145, 105)), ("متوسط-عميق2", (180, 125, 85)),
    ("عميق2", (150, 98, 64)), ("عميق+2", (125, 78, 50)),
    ("عميق++2", (98, 60, 40)), ("الأعمق2", (72, 44, 30)),
    ("إضاءة دافئة فاتح", (240, 180, 150)),
    ("إضاءة دافئة متوسط", (215, 160, 120)),
    ("إضاءة دافئة عميق", (190, 130, 95)),
    ("إضاءة دافئة أعمق", (165, 115, 80)),
    ("إضاءة دافئة الأعمق", (135, 90, 60)),
    ("ظل بارد فاتح", (225, 185, 165)),
    ("ظل بارد متوسط", (200, 155, 135)),
    ("ظل بارد عميق", (170, 125, 105)),
    ("ظل بارد أعمق", (140, 100, 82)),
    ("ظل بارد الأعمق", (110, 76, 60)),
    ("احمرار فاتح", (235, 170, 150)), ("احمرار متوسط", (220, 150, 125)),
]
NON_SKIN_SAMPLES = [
    ("خشب بلوط", (139, 90, 43)), ("خشب فاتح", (160, 110, 60)),
    ("خشب غامق", (101, 67, 33)), ("رمل", (194, 178, 128)),
    ("رمل فاتح", (222, 199, 150)), ("رمل ذهبي", (205, 170, 110)),
    ("طوب أحمر", (180, 60, 40)), ("برتقالي محروق", (220, 90, 30)),
    ("برتقالي مشبّع", (255, 127, 0)), ("أحمر مشبّع", (200, 30, 30)),
    ("جلد صناعي بني", (150, 75, 50)), ("بيج جدار", (210, 180, 140)),
    ("كرتون", (190, 140, 90)), ("نحاس باهت", (176, 141, 87)),
    ("بيج وردي", (230, 190, 170)), ("وردي قماش", (255, 192, 203)),
    ("خشب جوز", (120, 80, 45)), ("خشب صنوبر", (170, 125, 75)),
    ("خشب محروق", (90, 60, 35)), ("رمل متوسط", (185, 150, 100)),
    ("رمل شاحب", (215, 190, 145)), ("رمل أبيض", (240, 220, 180)),
    ("تراكوتا", (165, 95, 60)), ("طين أحمر", (140, 70, 45)),
    ("خوخي قماش", (230, 160, 110)), ("بيج خوخي", (245, 200, 150)),
    ("بيج متوسط", (200, 160, 120)), ("بني رمادي", (128, 96, 64)),
    ("بني فاتح غير جلد", (160, 120, 80)), ("ذهبي", (212, 175, 55)),
    ("نحاسي", (184, 115, 51)), ("برونزي", (205, 133, 63)),
]


def benchmark_skin(threshold=0.5) -> dict:
    """قياس قبل/بعد على العينات المرسومة: متوسط وزن + كشف عند العتبة."""
    old_fn, old_source = _old_skin_weight()

    def weights(fn, samples):
        arr = np.array([rgb for _n, rgb in samples], dtype=np.float64) / 255.0
        return [float(x) for x in np.atleast_1d(fn(arr))]

    def stats(skin_w, non_w):
        tp = sum(w >= threshold for w in skin_w)
        fp = sum(w >= threshold for w in non_w)
        fn_ = len(skin_w) - tp
        tn = len(non_w) - fp
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn_) if tp + fn_ else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        return {"mean_skin": round(float(np.mean(skin_w)), 3),
                "mean_non_skin": round(float(np.mean(non_w)), 3),
                "min_skin": round(min(skin_w), 3),
                "max_non_skin": round(max(non_w), 3),
                "tp": tp, "fn": fn_, "fp": fp, "tn": tn,
                "precision": round(prec, 3), "recall": round(rec, 3),
                "f1": round(f1, 3)}

    old_s, old_n = weights(old_fn, SKIN_SAMPLES), weights(old_fn, NON_SKIN_SAMPLES)
    new_s = weights(skin_weight_v2, SKIN_SAMPLES)
    new_n = weights(skin_weight_v2, NON_SKIN_SAMPLES)
    return {
        "threshold": threshold,
        "old_source": old_source,
        "n_skin": len(SKIN_SAMPLES), "n_non_skin": len(NON_SKIN_SAMPLES),
        "before": stats(old_s, old_n),
        "after": stats(new_s, new_n),
        "missed_after": [[n, list(rgb), round(w, 3)] for (n, rgb), w
                         in zip(SKIN_SAMPLES, new_s) if w < threshold],
        "false_alarms_after": [[n, list(rgb), round(w, 3)]
                               for (n, rgb), w in zip(NON_SKIN_SAMPLES, new_n)
                               if w >= threshold],
        "false_alarms_before": [[n, list(rgb), round(w, 3)]
                                for (n, rgb), w
                                in zip(NON_SKIN_SAMPLES, old_n)
                                if w >= threshold],
        "note": "عينات RGB مرسومة يدويًا — مقارنة نسبية لا دقة ميدانية",
    }


# ============================================================ اختبارات
_DOM_HARNESS = r"""
'use strict';
const fs=require('fs'),vm=require('vm');
const snippet=fs.readFileSync(process.argv[2],'utf8');
const js=snippet.match(/<script>([\s\S]*)<\/script>/)[1];
function makeEl(tag){const el={tag:tag||'div',style:{},dataset:{},children:[],
 parentNode:null,_cls:new Set(),_listeners:{},
 classList:{add(c){el._cls.add(c)},remove(c){el._cls.delete(c)},
  contains(c){return el._cls.has(c)}},
 appendChild(ch){ch.parentNode=el;el.children.push(ch);return ch},
 removeChild(ch){ch.parentNode=null;
  el.children=el.children.filter(x=>x!==ch);return ch},
 addEventListener(t,f){(el._listeners[t]=el._listeners[t]||[]).push(f)},
 removeEventListener(t,f){el._listeners[t]=(el._listeners[t]||[])
  .filter(x=>x!==f)},
 setPointerCapture(){},getBoundingClientRect(){return{width:1000}},
 closest(sel){return el._closest?el._closest(sel):null}};
 return el}
function scenario(escape){
 const ops=[];let winDown=null;const docKeys=[];
 const lane=makeEl();lane.dataset.trackId='v1';
 const clipsData=[{id:'c1',track_id:'v1',start:0,end:6,duration:6,source_in:0},
  {id:'c2',track_id:'v1',start:6,end:10,duration:4,source_in:0}];
 const clipEls=clipsData.map(c=>{const el=makeEl();
  el.dataset.clipId=c.id;el.dataset.trackId='v1';
  el.style.right=(c.start/10*100)+'%';el.style.width=(c.duration/10*100)+'%';
  el._closest=s=>s==='.clip'?el:(s==='.lane'?lane:null);return el});
 const handle=makeEl();handle._cls.add('handle');handle._cls.add('hend');
 handle._closest=s=>s==='.handle.hend'?handle:
  (s==='.clip'?clipEls[1]:(s==='.lane'?lane:null));
 const body=makeEl();const selInfo=makeEl();
 const document={body:body,readyState:'complete',
  createElement:t=>makeEl(t),
  getElementById:id=>id==='selInfo'?selInfo:null,
  querySelectorAll:sel=>sel==='.clip'?clipEls.slice():[],
  addEventListener:(t,f)=>{if(t==='keydown')docKeys.push(f)},
  removeEventListener:(t,f)=>{const i=docKeys.indexOf(f);
   if(i>=0)docKeys.splice(i,1)}};
 const window={addEventListener:(t,f)=>{if(t==='pointerdown')winDown=f}};
 const sandbox={window:window,document:document,console:console,
  TL:{duration:10,tracks:[{id:'v1',clips:clipsData}]},SEL:null,
  editOp:(body,msg)=>ops.push({body:body,msg:msg}),show:()=>{}};
 vm.createContext(sandbox);vm.runInContext(js,sandbox);
 const ev={target:handle,clientX:500,clientY:100,pointerId:1,button:0,
  altKey:false,preventDefault(){},stopPropagation(){},
  stopImmediatePropagation(){}};
 winDown(ev);
 /* سحب لليسار 200px على مسار 1000px وviewDur=15 (هامش الأخير):
    rawDt=+3.0ث -> نهاية 13 وتايملاين 10->13 */
 const mv=Object.assign({},ev,{clientX:300});
 (handle._listeners.pointermove||[]).slice().forEach(f=>f(mv));
 const preview={width:clipEls[1].style.width,right:clipEls[1].style.right,
  selInfo:selInfo.textContent};
 if(escape){docKeys.slice().forEach(f=>f({key:'Escape',stopPropagation(){}}))}
 else{(handle._listeners.pointerup||[]).slice()
   .forEach(f=>f(Object.assign({},ev,{clientX:300})))}
 return{ops:ops,preview:preview,
  restored:{width:clipEls[1].style.width,right:clipEls[1].style.right},
  api:sandbox.window.__timelineExtend?Object.keys(
   sandbox.window.__timelineExtend):[]};
}
const ext=scenario(false),esc=scenario(true);
console.log(JSON.stringify({extend:ext,escape:esc}));
"""


def _self_test() -> int:
    checks = []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), detail))
        print(("✓ " if cond else "✗ ") + name
              + (f" — {detail}" if detail else ""))

    # ---- منطق تمديد نقي
    r = extend_trim(6, 10, 3.0, 10, other_max_end=6)
    check("تمديد آخر كليب: تايملاين 10←13",
          r["delta"] == 3.0 and r["new_end"] == 13.0
          and r["timeline_after"] == 13.0 and r["extended_by"] == 3.0, str(r))
    r = extend_trim(0, 6, 5.0, 10, other_max_end=10)
    check("تمديد كليب غير أخير بعد النهاية: تايملاين 10←11",
          r["new_end"] == 11.0 and r["timeline_after"] == 11.0
          and r["extended_by"] == 1.0, str(r))
    r = extend_trim(6, 10, -2.0, 10, other_max_end=6)
    check("تقصير آخر كليب ينكمش بالتايملاين 10←8",
          r["new_end"] == 8.0 and r["timeline_after"] == 8.0
          and r["extended_by"] == 0.0, str(r))
    r = extend_trim(6, 10, -99, 10, other_max_end=6)
    check("تقصير ملجوم عند MIN_CLIP",
          r["new_duration"] == MIN_CLIP and r["new_end"] == 6.1, str(r))
    r = extend_trim(6, 10, 99999, 10, other_max_end=6)
    check(f"سقف معلن {MAX_TIMELINE_SEC:.0f}ث يلجم ويُبلَّغ",
          r["timeline_after"] == MAX_TIMELINE_SEC and r["clamped_to_max"]
          and r["delta"] == MAX_TIMELINE_SEC - 10, str(r))
    r = extend_trim(0, 6, 3.93, 10, other_max_end=10,
                    snap_targets=[10], snap_threshold=0.12)
    check("سناب لنهاية التايملاين القديمة (تلاصق لا تمديد)",
          r["snapped_to"] == 10.0 and r["new_end"] == 10.0
          and r["extended_by"] == 0.0, str(r))
    r = extend_trim(6, 10, 1.03, 10, other_max_end=6)
    check("لقط شبكة 0.05ث", r["delta"] == 1.05, str(r))
    check("validate صارمة ترفع فوق السقف وتقبل تحته",
          validate_extend_delta(10, 10, 5) == 15.0
          and _raises(lambda: validate_extend_delta(10, 10, 99999)))

    # ---- op على dict
    proj = {"timeline": {"tracks": [{"id": "v1", "clips": [
        {"id": "c1", "timeline_start": 0, "duration": 6, "source_out": 6},
        {"id": "c2", "timeline_start": 6, "duration": 4, "source_out": 9,
         "source_in": 5}]}]}}
    d = apply_extend_op_to_project_dict(
        proj, {"op": "trim", "clip_id": "c2", "edge": "end", "delta": 2.5})
    c2 = proj["timeline"]["tracks"][0]["clips"][1]
    check("op dict: duration/source_out وتايملاين 10←12.5",
          c2["duration"] == 6.5 and c2["source_out"] == 11.5
          and d["timeline_after"] == 12.5 and d["extended_by"] == 2.5, str(d))
    d = apply_extend_op_to_project_dict(
        proj, {"op": "trim", "clip_id": "c2", "edge": "end", "delta": 99999})
    check("op dict: لجم سقف مُبلَّغ لا تجاوز صامت",
          d["timeline_after"] == MAX_TIMELINE_SEC and d["clamped_to_max"],
          str(d))
    check("op dict: edge=start وكليب مجهول يُرفضان",
          _raises(lambda: apply_extend_op_to_project_dict(
              proj, {"op": "trim", "clip_id": "c2", "edge": "start",
                     "delta": 1}))
          and _raises(lambda: apply_extend_op_to_project_dict(
              proj, {"op": "trim", "clip_id": "؟", "edge": "end",
                     "delta": 1})))

    # ---- باتش + JS
    fake = "<html><body><div id='tl'></div></body></html>"
    patched, rep = patch_extend_html(fake)
    again, rep2 = patch_extend_html(patched)
    check("patch يطبق مرة وidempotent",
          rep["applied"] == 1 and "__TIMELINE_EXTEND_V1__" in patched
          and again == patched and rep2["already_patched"], str(rep))
    no_body, rep3 = patch_extend_html("<html></html>")
    check("patch بلا </body> يُلحق ويُبلّغ",
          "__TIMELINE_EXTEND_V1__" in no_body and rep3["missing"], str(rep3))
    node = shutil.which("node")
    if node:
        with tempfile.TemporaryDirectory() as td:
            js_path = os.path.join(td, "snippet.html")
            with open(js_path, "w", encoding="utf-8") as f:
                f.write(ui_snippet())
            blocks = extract_js(patched)
            ok = True
            for i, b in enumerate(blocks):
                p = os.path.join(td, f"b{i}.js")
                with open(p, "w", encoding="utf-8") as f:
                    f.write(b)
                ok = ok and subprocess.run(
                    [node, "--check", p], capture_output=True).returncode == 0
            check("node --check لكل JS الباتش", ok, f"{len(blocks)} كتلة")
            harness = os.path.join(td, "harness.js")
            with open(harness, "w", encoding="utf-8") as f:
                f.write(_DOM_HARNESS)
            run = subprocess.run([node, harness, js_path],
                                 capture_output=True, text=True)
            dom = json.loads(run.stdout) if run.returncode == 0 else {}
            ext, esc = dom.get("extend", {}), dom.get("escape", {})
            check("DOM وهمي: سحب أخير لليسار يرسل trim/end delta=+3 عند الإفلات",
                  ext.get("ops") and ext["ops"][0]["body"] == {
                      "op": "trim", "clip_id": "c2", "edge": "end",
                      "delta": 3}, json.dumps(ext.get("ops"), ensure_ascii=False))
            check("DOM وهمي: معاينة محجّمة بهامش (عرض 7/15) ثم استعادة",
                  ext.get("preview", {}).get("width") == "46.666666666666664%"
                  and ext.get("restored", {}).get("width") == "40%",
                  json.dumps(ext.get("preview"), ensure_ascii=False))
            check("DOM وهمي: Escape يلغي بلا op ويعيد الشكل",
                  esc.get("ops") == []
                  and esc.get("restored", {}).get("width") == "40%",
                  json.dumps(esc, ensure_ascii=False)[:200])
    else:
        check("node متاح لفحص JS/DOM", False, "node غير موجود")

    # ---- جلد قبل/بعد
    bench = benchmark_skin()
    b, a = bench["before"], bench["after"]
    print("قياس جلد:", json.dumps(bench, ensure_ascii=False))
    check("جلد: استدعاء v2 لا يقل عن القديم (يلتقط العميق/الشاحب)",
          a["recall"] >= b["recall"] and a["fn"] <= b["fn"],
          f"recall {b['recall']}←{a['recall']} fn {b['fn']}←{a['fn']}")
    check("جلد: إنذارات كاذبة أقل بوضوح",
          a["fp"] < b["fp"] and a["precision"] > b["precision"],
          f"fp {b['fp']}←{a['fp']} precision {b['precision']}←{a['precision']}")
    check("جلد: متوسط وزن غير الجلد ينخفض والجلد يبقى عاليًا",
          a["mean_non_skin"] < b["mean_non_skin"] - 0.15
          and a["mean_skin"] >= 0.8,
          f"non {b['mean_non_skin']}←{a['mean_non_skin']} "
          f"skin {b['mean_skin']}←{a['mean_skin']}")
    check("جلد: F1 يتحسن", a["f1"] > b["f1"], f"{b['f1']}←{a['f1']}")
    skin_px = np.tile(np.array([198, 134, 102], dtype=np.uint8), (8, 8, 1))
    orange = np.tile(np.array([255, 127, 0], dtype=np.uint8), (8, 8, 1))
    kw = dict(center_deg=24, width_deg=30, feather_deg=15, saturation=-0.9)
    s_pr = apply_free_hsl_array_v2(skin_px, skin_protect=1.0, **kw)
    o_pr = apply_free_hsl_array_v2(orange, skin_protect=1.0, **kw)
    check("HSL v2: جلد محمي يبقى قريبًا وبرتقالي مشبّع يُعدَّل",
          abs(int(s_pr[0, 0, 0]) - 198) < 40 and int(o_pr[0, 0, 0]) < 200,
          f"skin {skin_px[0,0].tolist()}←{s_pr[0,0].tolist()} "
          f"orange {orange[0,0].tolist()}←{o_pr[0,0].tolist()}")
    check("HSL v2: إعداد خارج النطاق يُرفض",
          _raises(lambda: apply_free_hsl_array_v2(skin_px, 400)))

    failed = [c for c in checks if not c[1]]
    print(f"النتيجة: {len(checks) - len(failed)}/{len(checks)}")
    return 1 if failed else 0


def _raises(fn) -> bool:
    try:
        fn()
        return False
    except (ValueError, KeyError):
        return True


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("--self-test", "اختبار"):
        return _self_test()
    if argv and argv[0] in ("جلد-قياس", "skin-benchmark"):
        print(json.dumps(benchmark_skin(), ensure_ascii=False, indent=2))
        return 0
    print(__doc__.split("نقاط الدمج")[0])
    print("الاستخدام: python3 تمديد-وجلد.py --self-test | جلد-قياس")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

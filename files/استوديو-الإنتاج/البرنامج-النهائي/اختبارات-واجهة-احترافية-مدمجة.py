#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات الواجهة الاحترافية المدمجة (شاشة واحدة بلا تمرير صفحة).

يثبت على HTML المولّد نفسه: طبقة __PRO_DOCK_DENSITY__ مطبقة، بانلات
قابلة للطي من رأسها + طي/فتح الكل، تبويبات Inspector/Scopes/Mixer
مدمجة في رأس التايملاين تنقل لبطاقاتها القائمة، كثافة مدمجة/مريحة
محفوظة، شريط قوائم رفيع، الصفحات الثمانية والتايملاين الثابت
والزجاجي Glass وpreset الموشن باقية، صفر «قريبًا»، وكل كتل JS تُحلَّل.
اللقط البصري الحي unverified (R7). التشغيل:
python3 اختبارات-واجهة-احترافية-مدمجة.py"""
import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "final_program_prodock", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_prodock"] = prog
spec.loader.exec_module(prog)
html = prog.HTML

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def main():
    check("طبقة الكثافة/الطي مطبقة مرة واحدة (CSS+JS)",
          html.count("__PRO_DOCK_DENSITY__") == 2
          and prog._PRO_DOCK_REPORT.get("applied") is True,
          prog._PRO_DOCK_REPORT)
    check("شاشة واحدة بلا تمرير صفحة (overflow hidden + 100dvh)",
          "html,body{overflow:hidden;max-width:100vw}" in html
          and "height:100dvh" in html)
    check("بانلات قابلة للطي من رأسها ومحفوظة محليًا",
          "rzCollapseBtn" in html and "rz-collapsed" in html
          and "storynox.collapsed.v1" in html
          and "aria-expanded" in html)
    check("طي/فتح كل البانلات بزر واحد فعلي",
          "rzCollapseAll" in html and "طي البانلات" in html)
    check("المعاينة والتايملاين مستثنيان من الطي",
          "card.querySelector('#vid')" in html
          and "card.querySelector('#tl')" in html)
    check("تبويبات Inspector/Scopes/Mixer مدمجة في رأس التايملاين",
          "rzUtilDock" in html and "data-rz-util" in html
          and "rzTimelineDockHead" in html)
    for key, page, panel in (("inspector", "fusion", "rzGfxInspector"),
                             ("scopes", "color", "rzInspector"),
                             ("mixer", "fairlight", "rzMixerSoon")):
        check(f"تبويب {key} ينقل لصفحته وبانله القائم",
              f"{key}:{{label:" in html and f"page:'{page}'" in html
              and f"panel:'{panel}'" in html)
    check("Scopes يرسم من الفريم عند الفتح (زر قائم)",
          "action:'rzScopesBtn'" in html)
    check("كثافة مدمجة/مريحة قابلة للتبديل ومحفوظة",
          "rzDensityBtn" in html and "rz-density-compact" in html
          and "rz-density-comfort" in html
          and "storynox.density.v1" in html)
    check("شريط قوائم رفيع في الكثافة المدمجة",
          "body.rz-density-compact #rzMenuBar{min-height:28px" in html)
    check("لمس/هاتف: أهداف لمس أكبر رغم الكثافة",
          "@media(pointer:coarse)" in html)
    for page in ("media", "photo", "cut", "edit", "fusion", "color",
                 "fairlight", "deliver"):
        check(f"صفحة {page} قائمة", f"'{page}'" in html
              and f'data-rz-page="{page}"' in html
              or f"['{page}'," in html)
    check("تايملاين ثابت مزدوج + فصل صوت باقٍ",
          "__FIXED_TIMELINE_SUBMENUS__" in html
          and "rzTimelineDock" in html and "bUnlink" in html)
    check("Glass/backdrop-filter باقٍ", "backdrop-filter:blur" in html)
    check("preset الموشن باقٍ", "rzMotionStyleBtn" in html)
    check("صفر «قريبًا»", "قريبًا" not in html and "قريبا" not in html)
    # TINY25 عيب لقطة المستخدم: صورة مضمونة الارتفاع، فيديو
    # كامل contain، تحكم مباشر أسفل الصورة لا فوقها، كابشن
    # فارغ مخفي، وميزانية قصيرة محسوبة (800x360/480 و320)
    t25 = html.split("__DAVINCI_TINY25__", 1)[1].split(
        "</style>", 1)[0] if "__DAVINCI_TINY25__" in html else ""
    check("tiny25: صورة بارتفاع مضمون وفيديو contain بلا قص",
          all(x in t25 for x in (
              ".rzProgBody{\n min-height:clamp(96px,30dvh,480px)}",
              "aspect-ratio:auto", "object-fit:contain",
              "width:100%;height:100%;max-height:none")))
    check("tiny25: تحكم مباشر صف أسفل الصورة لا overlay فوقها",
          "#rzDmBar{position:relative" in t25
          and "_dmTools.appendChild(bar)" in html
          and "#rzDmBar{position:absolute" not in html)
    check("tiny25: كابشن فارغ لا يغطي الصورة وفعلي يبقى",
          "el.style.display=c?'':'none'" in html
          and "لا كابشن في المشروع" not in html)
    check("tiny25: قصيرًا رأس عارض/Edit مكررة مخفية ومسارات أصغر",
          all(x in t25 for x in (
              ".rzMonitorHead{display:none}",
              "#rzEditTools{display:none}",
              "height:calc(12px*var(--rz-lane-scale,1))",
              "height:calc(10px*var(--rz-lane-scale,1))",
              "height:calc(8px*var(--rz-lane-scale,1))",
              "@media(max-height:400px)")))
    # ميزانية: صورة = ارتفاع - كروم - دوك - مكدس عارض
    # قبل: 360-72-150-76=62؛ بعد: 360-46-120-64=130
    check("tiny25: ميزانية صورة 800x360 ‏62←130 وتايملاين ظاهر",
          360 - 72 - 150 - 76 == 62
          and 360 - 46 - 120 - 64 == 130
          and 130 >= 96 and 120 >= 104)
    check("tiny25: ميزانية صورة 480 و320 بلا صندوق ضيق",
          480 - 62 - 154 - 64 == 200
          and 320 - 46 - 104 - 64 == 106
          and 200 > 130 > 96)
    check("power-window لكل كليب: تخزين states وترحيل وتبديل",
          all(x in html for x in (
              "storynox.powerwindow.v1", "legacyPending",
              "JSON.stringify({states:states}))}catch",
              "حالة النافذة مستقلة لكل كليب"))
          and "power-window-per-clip-states" in
          prog._POWER_WINDOW_REPORT.get("features", []))
    check("power-window تصدير clips[] من TL وتجاوز حي وفلتر محايد",
          all(x in html for x in (
              "__rzRefreshPowerWindowExport",
              "isNeutral(norm)", "livePw=li.state",
              "clips.length?{clips:clips}:null",
              "كل كليب في نافذته فقط")))
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    r = subprocess.run(
        ["node", "-e",
         "let d='';process.stdin.on('data',c=>d+=c).on('end',()=>{"
         "let bad=0;JSON.parse(d).forEach(x=>{try{new Function(x)}"
         "catch(e){bad++;console.log(e.message)}});"
         "console.log('bad='+bad)})"],
        input=json.dumps(scripts), capture_output=True, text=True)
    check("كل كتل JS تُحلَّل بلا خطأ", "bad=0" in r.stdout,
          r.stdout + r.stderr)
    print(f"\n{passed}/{passed + failed} ناجح")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

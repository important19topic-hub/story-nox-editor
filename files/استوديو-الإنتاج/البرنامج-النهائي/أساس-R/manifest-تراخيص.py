# -*- coding: utf-8 -*-
"""R9 — manifest تراخيص من مكتبة الملحقات.

يقرأ فهارس 05-التراخيص-والمصادر (الاسم/المكان/المصدر/الرابط/الترخيص،
وبلوكات الفونتات ■ عائلة + أوزانها)، ويمشي كل ملفات المكتبة.
أي ملف بلا سجل ترخيص موثق مطابق يُعلَّم publish_blocked=True.
ملفات الفهارس نفسها وREADME وOFL.txt/METADATA.pb ومعاينات RTL تُوثَّق
بوصفها ملفات توثيق/ترخيص عائلتها، لا أصول نشر مستقلة.
يولّد manifest-التراخيص.json بجانبه ويطبع ملخصًا. لا حذف ولا تعديل للمكتبة.

قوالب النصوص الخمسة (04-النصوص-والفونتات/قوالب-النصوص) وُثّقت
2026-12-20 من مصدرها المحلي الموثق بلا اختراع مصدر خارجي:
README-دليل-الاستخدام.md يدرج «قوالب نصوص» ضمن مكتبة بُنيت
2026-12-18، ومحتوى كل ملف قواعد Story Nox الداخلية الخاصة
بالقناة (تفصيلها في basis كل سجل)، ولا أي مصدر/رابط خارجي لها
في فهارس 05-التراخيص-والمصادر — كسابقة قوالب-نصية-للقصص.txt
ووصفات-حركة-عملية.txt الموثقتين في الفهرس «كتابة داخلية
للمكتبة… حقوقه للقناة، بلا أي مصدر خارجي». أي ملف آخر بلا سجل
يبقى publish_blocked وتمنعه بوابة-تصدير-أصول.py آليًا في
النشر والتصدير.

خمسة خطوط نظام خارج المكتبة تُضاف بسجلات صريحة أدناه
(SYSTEM_FONT_ENTRIES): NotoKufiArabic-Bold.ttf، الخط الأساسي فعليًا
في كابشن-هرمي، وترخيصه SIL OFL 1.1 (fonts-noto-core) موثق في ملفات
المشروع المحلية (license_ref في دمج-موحد/أ/كابشن-هرمي.py
وحالة-بناء-برنامج-المونتاج.txt)؛ وDejaVuSans.ttf وDejaVuSans-Bold.ttf
المستخدمان فعليًا في design-tokens.json graph_layer
(font_path/font_bold_path)، وترخيصهما «bitstream-vera» حرفيًا كما في
ملف copyright المحلي للحزمة /usr/share/doc/fonts-dejavu-core/copyright
(قسم Files: *، و«DejaVu changes are in public domain»)، وملكيتهما
للحزمة fonts-dejavu-core مثبتة بـdpkg -S؛ وNotoSansArabic-Bold.ttf
وNotoNaskhArabic-Bold.ttf، وملكيتهما للحزمة fonts-noto-core مثبتة
بـdpkg -S، وترخيصهما «OFL-1.1» حرفيًا كما في ملف copyright المحلي
للحزمة /usr/share/doc/fonts-noto-core/copyright (قسم Files: *،
و«This Font Software is licensed under the SIL Open Font License,
Version 1.1.») — حُسم 2026-12-20 بعد أن كانا unverified في
فحص-تراخيص-خطوط-Q2.txt لغياب إثبات في ملفات المشروع وحدها.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.abspath(os.path.join(HERE, "..", "..", "..", "مكتبة-ملحقات-Story-Nox"))
LIC_DIR = os.path.join(LIB, "05-التراخيص-والمصادر")
OUT = os.path.join(HERE, "manifest-التراخيص.json")
# سجلات كتابة داخلية موثقة محليًا (انظر docstring أعلاه)
_TPL_DIR = "04-النصوص-والفونتات/قوالب-النصوص/"
_INTERNAL_LICENSE = ("أُنشئ خصيصًا لمكتبة Story Nox في 2026-12-18 "
                     "— حقوقه للقناة، بلا أي مصدر خارجي "
                     "(وُثّق محليًا 2026-12-20)")
INTERNAL_TEXT_TEMPLATES = {
    _TPL_DIR + "دليل-اختيار-الفونت.txt":
        "يلخص عائلات فونتات المكتبة OFL 1.1 واستخدامها في Story Nox بتاريخ 2026-12-18 داخل الملف نفسه؛ README المكتبة يدرج قوالب النصوص ضمن بناء 2026-12-18",
    _TPL_DIR + "قالب-عنوان-صورة-مصغرة.txt":
        "قواعد القناة الداخلية (كلمة حمراء واحدة، لا رقم جزء ولا «رعب سعودي/سعودية»، فحص جوال) ومثال بنيوي من قصة سلطان؛ README المكتبة يدرجه ضمن بناء 2026-12-18",
    _TPL_DIR + "قالب-كابشن-تيك-توك-وشورتس.txt":
        "قواعد غلاف تيك توك وShorts الخاصة بالقناة (كلمتان للغلاف، هاشتاقات Shorts، لا رقم جزء)؛ README المكتبة يدرجه ضمن بناء 2026-12-18",
    _TPL_DIR + "قالب-نص-خطاف-افتتاحي.txt":
        "أسلوب خطاف القناة الموثق (≤7 كلمات، وميض واهتزاز وضربة قصيرة، كلمة خطر حمراء)؛ README المكتبة يدرجه ضمن بناء 2026-12-18",
    _TPL_DIR + "قالب-وصف-يوتيوب.txt":
        "نص «اشترك في Story Nox» وهاشتاقات وقواعد وصف القناة الداخلية؛ README المكتبة يدرجه ضمن بناء 2026-12-18",
}

# خطوط نظام موثقة المصدر/الترخيص محليًا (انظر docstring)
SYSTEM_FONT_ENTRIES = [{
    "file": "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf",
    "source": "fonts-noto-core (خط نظام)",
    "url": "",
    "license": "SIL OFL 1.1 (fonts-noto-core)",
    "publish_blocked": False,
    "basis": ("license_ref في دمج-موحد/أ/كابشن-هرمي.py (FONT_CANDIDATES) "
              "+ حالة-بناء-برنامج-المونتاج.txt: «أُضيف خط نظام "
              "NotoKufiArabic-Bold.ttf بترخيص SIL OFL 1.1 موثق من "
              "copyright الحزمة»؛ خط أساسي فعليًا في مسار الكابشن الهرمي "
              "واحتياطي في design-tokens.json arabic_font_candidates"),
}, {
    "file": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "source": "fonts-dejavu-core (خط نظام)",
    "url": "https://dejavu-fonts.github.io/",
    "license": "bitstream-vera",
    "publish_blocked": False,
    "basis": ("ملف copyright المحلي /usr/share/doc/fonts-dejavu-core/copyright "
              "قسم Files: * — «License: bitstream-vera» و«Copyright (c) 2003 "
              "by Bitstream, Inc.» و«DejaVu changes are in public domain»؛ "
              "dpkg -S يثبت ملكية fonts-dejavu-core لهذا الملف؛ مستخدم فعليًا "
              "في design-tokens.json graph_layer font_path"),
}, {
    "file": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "source": "fonts-dejavu-core (خط نظام)",
    "url": "https://dejavu-fonts.github.io/",
    "license": "bitstream-vera",
    "publish_blocked": False,
    "basis": ("ملف copyright المحلي /usr/share/doc/fonts-dejavu-core/copyright "
              "قسم Files: * — «License: bitstream-vera» و«Copyright (c) 2003 "
              "by Bitstream, Inc.» و«DejaVu changes are in public domain»؛ "
              "dpkg -S يثبت ملكية fonts-dejavu-core لهذا الملف؛ مستخدم فعليًا "
              "في design-tokens.json graph_layer font_bold_path"),
}, {
    "file": "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
    "source": "fonts-noto-core (خط نظام)",
    "url": "https://github.com/googlei18n/noto-fonts",
    "license": "OFL-1.1",
    "publish_blocked": False,
    "basis": ("ملف copyright المحلي /usr/share/doc/fonts-noto-core/copyright "
              "قسم Files: * — «License: OFL-1.1» و«This Font Software is "
              "licensed under the SIL Open Font License, Version 1.1.»؛ "
              "dpkg -S يثبت ملكية fonts-noto-core لهذا الملف؛ مستخدم فعليًا "
              "في design-tokens.json:101 (arabic_font_candidates) "
              "ودمج-موحد/ب/تشغيل-عينة.py:37"),
}, {
    "file": "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
    "source": "fonts-noto-core (خط نظام)",
    "url": "https://github.com/googlei18n/noto-fonts",
    "license": "OFL-1.1",
    "publish_blocked": False,
    "basis": ("ملف copyright المحلي /usr/share/doc/fonts-noto-core/copyright "
              "قسم Files: * — «License: OFL-1.1» و«This Font Software is "
              "licensed under the SIL Open Font License, Version 1.1.»؛ "
              "dpkg -S يثبت ملكية fonts-noto-core لهذا الملف؛ مستخدم فعليًا "
              "في البرنامج-النهائي/معالجة-تجميد-سواد.py:788 "
              "وبرنامج-المونتاج.py:33 (FONT2) "
              "ودمج-موحد/ب/تشغيل-عينة.py:38"),
}]

BIDI = dict.fromkeys(map(ord, "‏‎‪‫‬‭‮"), None)

def clean(s): return s.translate(BIDI).strip()

def parse_indexes():
    """سجلات: مفتاحها المسار النسبي أو اسم الملف ← مصدر/رابط/ترخيص."""
    records, fonts = {}, {}
    for name in sorted(os.listdir(LIC_DIR)):
        if not name.endswith(".txt"): continue
        with open(os.path.join(LIC_DIR, name), encoding="utf-8") as _f2_file:
            text = _f2_file.read()
        cur, family = None, None
        for line in text.splitlines():
            s = clean(line)
            m = re.match(r"(?:\d+\.\s*)?-?\s*الاسم:\s*(.+)", s)
            if m:
                cur = {"file": clean(m.group(1)), "source": "", "url": "",
                       "license": "", "index": name, "place": ""}
                records[cur["file"]] = cur; family = None; continue
            m = re.match(r"■\s*(.+)", s)
            if m:
                family = clean(m.group(1))
                fonts[family] = {"source": "Google Fonts", "url": "",
                                 "license": "", "index": name, "weights": []}
                cur = None; continue
            for label, key in (("المكان", "place"), ("المصدر", "source"),
                               ("الرابط", "url"), ("الترخيص", "license")):
                if s.startswith(label + ":"):
                    val = clean(s[len(label) + 1:])
                    if cur is not None and not cur[key]: cur[key] = val
                    elif family and key in fonts[family] and not fonts[family][key]:
                        fonts[family][key] = val
            if family and s.startswith("الأوزان"):
                fonts[family]["weights"] = re.findall(r"([A-Za-z][\w-]*)\s*\(", s)
    return records, fonts

def build():
    records, fonts = parse_indexes()
    by_basename = {}
    for rec in records.values():
        by_basename.setdefault(os.path.basename(rec["file"]), rec)
    weight_family = {w: fam for fam, f in fonts.items() for w in f["weights"]}
    entries = []
    for root, _dirs, files in os.walk(LIB):
        for fn in sorted(files):
            rel = os.path.relpath(os.path.join(root, fn), LIB)
            e = {"file": rel, "source": "", "url": "", "license": "",
                 "publish_blocked": True, "basis": ""}
            rec = records.get(rel) or by_basename.get(fn)
            if rel.startswith("05-التراخيص-والمصادر") or fn.startswith("README"):
                e.update(license="ملف توثيق/فهرس داخلي", basis="توثيق لا أصل نشر",
                         publish_blocked=False)
            elif rel in INTERNAL_TEXT_TEMPLATES:
                e.update(source="كتابة داخلية للمكتبة",
                         url="لا يوجد — ملف نصي محلي",
                         license=_INTERNAL_LICENSE,
                         basis=INTERNAL_TEXT_TEMPLATES[rel],
                         publish_blocked=False)
            elif rec and rec["license"]:
                e.update(source=rec["source"], url=rec["url"],
                         license=rec["license"], basis=f"فهرس {rec['index']}",
                         publish_blocked=False)
            else:
                stem = os.path.splitext(fn)[0]
                fam = weight_family.get(stem) or next(
                    (f for f in fonts if f in rel.split(os.sep)), None)
                if fam and fonts[fam]["license"]:
                    e.update(source=fonts[fam]["source"], url=fonts[fam]["url"],
                             license=fonts[fam]["license"],
                             basis=f"بلوك عائلة {fam} في فهرس الفونتات",
                             publish_blocked=False)
            entries.append(e)
    entries.extend(dict(e) for e in SYSTEM_FONT_ENTRIES)
    blocked = [e["file"] for e in entries if e["publish_blocked"]]
    manifest = {"library": LIB, "total_files": len(entries),
                "documented": len(entries) - len(blocked),
                "publish_blocked_count": len(blocked),
                "publish_blocked": blocked, "entries": entries}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    return manifest

if __name__ == "__main__":
    m = build()
    print(json.dumps({k: m[k] for k in ("total_files", "documented",
          "publish_blocked_count", "publish_blocked")}, ensure_ascii=False, indent=1))

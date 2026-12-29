# -*- coding: utf-8 -*-
"""أدوات مشتركة صغيرة لاستوديو الإنتاج.

read_json: قراءة JSON واحدة مركزية بـ with، بدل فتح الملف بلا with
بلا إغلاق ملف. فحص CI يمنع رجوع النمط القديم.
"""
import json


def read_json(path, encoding="utf-8"):
    """يقرأ ملف JSON ويغلقه دائمًا، ويرجع محتواه."""
    with open(path, encoding=encoding) as f:
        return json.load(f)

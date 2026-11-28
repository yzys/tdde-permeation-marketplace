# -*- coding: utf-8 -*-
"""把 TDDE 5.1 四页模板和已经取回的 JSON 合成一份可离线打开的报告。"""
from __future__ import annotations

import json
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / "template" / "index.html"


def assemble_report(predicted, translated, ranked, optimized, inputs) -> str:
    page = PAGE.read_text(encoding="utf-8")
    embed = {"inputs": inputs or {}}
    if predicted is not None:
        embed["predict"] = predicted
    if translated is not None:
        embed["modeb"] = translated
    if ranked is not None:
        embed["rank"] = ranked
    if optimized is not None:
        embed["opt"] = optimized
    blob = json.dumps(embed, ensure_ascii=False).replace("<", "\\u003c")
    script = "<script>window.TDDE_EMBED = " + blob + ";</script>\n"
    marker = page.rfind("<script>")
    if marker < 0:
        raise SystemExit("模板缺少脚本")
    return page[:marker] + script + page[marker:]

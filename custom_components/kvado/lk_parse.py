"""Parse the lk.kvado.ru /analysis page into per-resource monthly consumption."""

from __future__ import annotations

import html
import re
from typing import Any

MONTHS_RU = {
    "январь": 1,
    "февраль": 2,
    "март": 3,
    "апрель": 4,
    "май": 5,
    "июнь": 6,
    "июль": 7,
    "август": 8,
    "сентябрь": 9,
    "октябрь": 10,
    "ноябрь": 11,
    "декабрь": 12,
}

TYPES_RU = {
    "холодная вода": "coldWater",
    "горячая вода": "hotWater",
    "электричество": "electricity",
    "распределитель тепла": "heatExchanger",
    "теплосчётчик": "heatMeter",
    "теплосчетчик": "heatMeter",
}

GROUP_TITLES = {
    "coldWater": ("Холодная вода", "м³"),
    "hotWater": ("Горячая вода", "м³"),
    "electricity": ("Электричество", "кВт·ч"),
    "heatExchanger": ("Тепло", "усл.ед"),
    "heatMeter": ("Тепло", "Гкал"),
}


def _clean(cell: str) -> str:
    cell = re.sub(r"<br\s*/?>", "\n", cell, flags=re.I)
    cell = re.sub(r"<[^>]+>", " ", cell)
    cell = html.unescape(cell).replace("\xa0", " ")
    lines = [re.sub(r"\s+", " ", line).strip() for line in cell.splitlines()]
    return "\n".join(line for line in lines if line)


def _numbers(value: str) -> list[float]:
    nums: list[float] = []
    for part in value.replace(",", ".").splitlines():
        match = re.search(r"-?\d+(?:\.\d+)?", part)
        if match:
            nums.append(float(match.group(0)))
    return nums


def parse_analysis(page_html: str) -> dict[str, Any]:
    """Return {"series": {group: {"title", "unit", "months": [12 values|None]}}}."""
    series: dict[str, dict[str, Any]] = {}
    blocks = re.split(r'<h4[^>]*class="[^"]*header[^"]*"[^>]*>', page_html)[1:]
    for block in blocks:
        name_match = re.search(r">\s*([^<]+?)\s*<small>", block)
        if not name_match:
            continue
        type_match = re.search(r"<small>.*?</i>\s*([^<]+?)\s*</small>", block, re.S)
        type_title = type_match.group(1).strip() if type_match else ""
        group = TYPES_RU.get(type_title.lower())
        if not group:
            continue

        table = re.search(
            r'<table[^>]*class="[^"]*values[^"]*"[^>]*>(.*?)</table>', block, re.S
        )
        if not table:
            continue
        table_html = table.group(1)
        headers = [_clean(x).lower() for x in re.findall(r"<th[^>]*>(.*?)</th>", table_html, re.S)]
        idx_reading = headers.index("показания") if "показания" in headers else 1
        idx_consumption = headers.index("расход") if "расход" in headers else None

        readings: dict[int, float] = {}
        consumption: dict[int, float] = {}
        for row_html in re.findall(r"<tr[^>]*>(.*?)</tr>", table_html, re.S):
            cells_raw = re.findall(r"<td[^>]*>(.*?)</td>", row_html, re.S)
            if not cells_raw:
                continue
            cells = [_clean(c) for c in cells_raw]
            month_num = MONTHS_RU.get(cells[0].lower())
            if not month_num:
                continue
            if idx_reading < len(cells):
                nums = _numbers(cells[idx_reading])
                if nums:
                    readings[month_num] = sum(nums)
            if idx_consumption is not None and idx_consumption < len(cells):
                nums = _numbers(cells[idx_consumption])
                if nums:
                    consumption[month_num] = sum(nums)

        if idx_consumption is None:
            # Resource without a consumption column (heat distributors): use reading deltas.
            prev: float | None = None
            for month_num in sorted(readings):
                value = readings[month_num]
                if prev is not None:
                    consumption[month_num] = round(value - prev, 3)
                prev = value

        entry = series.setdefault(
            group,
            {
                "title": GROUP_TITLES.get(group, (group, ""))[0],
                "unit": GROUP_TITLES.get(group, (group, ""))[1],
                "months": [None] * 12,
            },
        )
        for month_num, value in consumption.items():
            current = entry["months"][month_num - 1]
            entry["months"][month_num - 1] = value if current is None else current + value
    return {"series": series}


def _html_to_text(fragment: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", fragment, flags=re.I)
    text = re.sub(r"</p\s*>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text).replace("\xa0", " ")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def parse_ads_list(page_html: str) -> dict[str, Any]:
    """Parse /ads/index -> {"unread": int, "items": [{id, title, sender, date}]}."""
    unread = 0
    match = re.search(r"\((\d+)\s+непрочитан", page_html)
    if match:
        unread = int(match.group(1))
    items: list[dict[str, Any]] = []
    for block in re.findall(r'<div class="message-item">(.*?)</div>', page_html, re.S):
        id_match = re.search(r'/ads/view/(\d+)', block)
        if not id_match:
            continue
        sender = re.search(r'class="sender"><a[^>]*>(.*?)</a>', block, re.S)
        title = re.search(r'class="summary title"><a[^>]*>(.*?)</a>', block, re.S)
        date = re.search(r'class="time[^"]*">(.*?)</span>', block, re.S)
        items.append(
            {
                "id": id_match.group(1),
                "title": _clean(title.group(1)) if title else "",
                "sender": _clean(sender.group(1)) if sender else "",
                "date": _clean(date.group(1)) if date else "",
            }
        )
    return {"unread": unread, "items": items}


def parse_ads_view(page_html: str) -> dict[str, Any]:
    """Parse /ads/view/<id> -> {title, sender, date, body}."""
    title = re.search(r'class="blue bigger-125">(.*?)</span>', page_html, re.S)
    sender = re.search(r'class="blue sender">(.*?)</span>', page_html, re.S)
    date = re.search(r'class="time grey">(.*?)</span>', page_html, re.S)
    body = ""
    idx = page_html.find("message-body")
    if idx != -1:
        gt = page_html.find(">", idx)
        tail = page_html[gt + 1 :] if gt != -1 else page_html[idx:]
        end = tail.find('<!--div class="hr hr-double"')
        if end == -1:
            end = tail.find("</div>\n        </div>\n    </div>")
        fragment = tail[: end if end != -1 else 12000]
        body = _html_to_text(fragment)
    return {
        "title": _clean(title.group(1)) if title else "",
        "sender": _clean(sender.group(1)) if sender else "",
        "date": _clean(date.group(1)) if date else "",
        "body": body,
    }

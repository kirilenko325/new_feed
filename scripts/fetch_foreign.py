#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
在 GitHub Actions 上代抓「本机拿不到」的境外源（英国/美国/卡塔尔等主流媒体）。

为什么需要它：家里宽带能连通中新网、RT、塔斯社、韩联社、联合国，但 BBC、路透、
NYT、卫报、经济学人、半岛一律被阻断。GitHub 的服务器在境外，抓这些毫无问题；
抓完把结果写成一个 JSON 提交回仓库，家里的电脑再从 raw.githubusercontent.com 拉取合并。

输出：feed/latest.json
{
  "generated_at": "...", "items": [
    {"title","link","summary","published","_source","_country"}
  ]
}
"""

import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

FEEDS = [
    ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml", "英国", "公共广播"),
    ("The Guardian", "https://www.theguardian.com/world/rss", "英国", "商业媒体"),
    ("New York Times", "https://rss.nytimes.com/services/xml/rss/nyt/World.xml", "美国", "商业媒体"),
    ("NPR World", "https://feeds.npr.org/1004/rss.xml", "美国", "公共广播"),
    ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml", "卡塔尔", "商业媒体"),
    ("Deutsche Welle", "https://rss.dw.com/rdf/rss-en-world", "德国", "公共广播"),
    ("France 24", "https://www.france24.com/en/rss", "法国", "公共广播"),
    ("Nikkei Asia", "https://asia.nikkei.com/rss/feed/nar", "日本", "商业媒体"),
]
PER_FEED = 6
MAX_AGE_HOURS = 72
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "feed", "latest.json")


def clean(raw):
    if not raw:
        return ""
    t = re.sub(r"<[^>]+>", " ", str(raw))
    for a, b in (("&nbsp;", " "), ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"),
                 ("&quot;", '"'), ("&#39;", "'")):
        t = t.replace(a, b)
    return re.sub(r"\s+", " ", t).strip()


def parse(raw):
    out = []
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return out
    for node in root.iter():
        tag = node.tag.split("}")[-1].lower()
        if tag not in ("item", "entry"):
            continue
        rec = {}
        for ch in node:
            t = ch.tag.split("}")[-1].lower()
            v = (ch.text or "").strip()
            if t == "title":
                rec["title"] = clean(v)
            elif t == "link":
                rec["link"] = v or ch.attrib.get("href", "")
            elif t in ("description", "summary", "content", "encoded") and "summary" not in rec:
                rec["summary"] = clean(v)[:400]
            elif t in ("pubdate", "published", "updated", "date") and "published" not in rec:
                rec["published"] = v[:40]
        if rec.get("title") and rec.get("link"):
            out.append(rec)
    return out


def fresh(pub):
    if not pub:
        return True  # 没时间字段就放行，由本地端再做一次时效判断
    for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %Z",
                "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S"):
        try:
            dt = datetime.strptime(pub, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return datetime.now(timezone.utc) - dt < timedelta(hours=MAX_AGE_HOURS)
        except ValueError:
            continue
    return True


def main():
    items, report = [], []
    for name, url, country, nature in FEEDS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=20) as r:
                raw = r.read()
            got = [x for x in parse(raw) if fresh(x.get("published"))][:PER_FEED]
            for x in got:
                items.append({
                    "title": x["title"], "link": x["link"],
                    "summary": x.get("summary", ""), "published": x.get("published", ""),
                    "_source": name, "_country": country, "_nature": nature,
                })
            report.append(f"{name}: {len(got)} 条")
        except Exception as e:
            report.append(f"{name}: 失败 {type(e).__name__} {str(e)[:50]}")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    payload = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "items": items}
    json.dump(payload, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("\n".join(report))
    print(f"共 {len(items)} 条 → {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

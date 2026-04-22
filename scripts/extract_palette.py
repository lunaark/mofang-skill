#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从 HTML 源码里抽取配色 —— 用于"照抄源码配色"模式。

按颜色出现频次和角色分类，输出一份标准色板：
  primary / accent / bg_main / bg_outer / text_main / text_dark_bg / card_bg / highlight_bg
"""

import re
import sys
import os
import json
import colorsys
from collections import Counter


HEX_RE = re.compile(r'#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})\b')
RGB_RE = re.compile(r'rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*[\d.]+\s*)?\)')


def hex_to_rgb(hex_str: str) -> tuple:
    h = hex_str.lstrip('#')
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    return int(h[:2], 16), int(h[2:4], 16), int(h[4:], 16)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f'#{r:02x}{g:02x}{b:02x}'


def brightness(rgb: tuple) -> float:
    r, g, b = rgb
    return (r * 299 + g * 587 + b * 114) / 1000


def saturation(rgb: tuple) -> float:
    r, g, b = rgb
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    return s


def collect_colors(html: str) -> Counter:
    """扫 HTML 里所有颜色值，返回 {rgb_tuple: count}。"""
    counter = Counter()

    for m in HEX_RE.finditer(html):
        try:
            rgb = hex_to_rgb(m.group(0))
            counter[rgb] += 1
        except ValueError:
            continue

    for m in RGB_RE.finditer(html):
        try:
            rgb = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
            counter[rgb] += 1
        except ValueError:
            continue

    return counter


def classify_palette(counter: Counter) -> dict:
    """
    把收集到的颜色按角色分类。
    规则：
      - 最亮且出现频繁 → bg_main（正文背景）
      - 最暗且出现频繁 → text_main（正文字）
      - 饱和度最高、出现适中 → primary（主色）
      - primary 的邻近色 → accent（辅色）
      - 深色但非最暗 → bg_outer / quote_bg
      - 介于背景和正文之间 → card_bg
    """
    if not counter:
        return {}

    colors = [(rgb, cnt) for rgb, cnt in counter.most_common() if cnt >= 1]

    # 过滤掉纯白纯黑（它们经常是默认值，不代表设计意图）
    non_extreme = [(rgb, cnt) for rgb, cnt in colors
                   if rgb not in ((255, 255, 255), (0, 0, 0))]

    bright_sorted = sorted(non_extreme, key=lambda x: -brightness(x[0]))
    dark_sorted = sorted(non_extreme, key=lambda x: brightness(x[0]))
    saturated_sorted = sorted(non_extreme, key=lambda x: -saturation(x[0]))

    palette = {}

    # bg_main：最亮的高频色（brightness > 220）
    for rgb, cnt in bright_sorted:
        if brightness(rgb) > 220:
            palette['bg_main'] = rgb_to_hex(*rgb)
            break
    if 'bg_main' not in palette and bright_sorted:
        palette['bg_main'] = rgb_to_hex(*bright_sorted[0][0])

    # text_main：最暗的高频色（brightness < 80）
    for rgb, cnt in dark_sorted:
        if brightness(rgb) < 80:
            palette['text_main'] = rgb_to_hex(*rgb)
            break
    if 'text_main' not in palette and dark_sorted:
        palette['text_main'] = rgb_to_hex(*dark_sorted[0][0])

    # primary：饱和度最高的
    for rgb, cnt in saturated_sorted:
        if saturation(rgb) > 0.3 and 50 < brightness(rgb) < 220:
            palette['primary'] = rgb_to_hex(*rgb)
            break
    if 'primary' not in palette and saturated_sorted:
        palette['primary'] = rgb_to_hex(*saturated_sorted[0][0])

    # accent：另一个饱和色，优先取和 primary 不同色相的
    if 'primary' in palette:
        primary_rgb = hex_to_rgb(palette['primary'])
        primary_hue = colorsys.rgb_to_hls(
            primary_rgb[0] / 255, primary_rgb[1] / 255, primary_rgb[2] / 255)[0]

        for rgb, cnt in saturated_sorted:
            if rgb_to_hex(*rgb) == palette['primary']:
                continue
            if saturation(rgb) < 0.2:
                continue
            palette['accent'] = rgb_to_hex(*rgb)
            break
        if 'accent' not in palette:
            palette['accent'] = palette['primary']

    # bg_outer：中等亮度背景（可以是 bg_main 的深一档）
    for rgb, cnt in bright_sorted:
        b = brightness(rgb)
        if 140 < b < 200 and saturation(rgb) < 0.3:
            palette['bg_outer'] = rgb_to_hex(*rgb)
            break
    if 'bg_outer' not in palette:
        palette['bg_outer'] = palette.get('primary', '#888888')

    # card_bg：介于 bg_main 和 bg_outer 之间的浅色
    for rgb, cnt in bright_sorted:
        b = brightness(rgb)
        if 200 < b < 240:
            palette['card_bg'] = rgb_to_hex(*rgb)
            break
    if 'card_bg' not in palette:
        palette['card_bg'] = palette.get('bg_main', '#f5f5f5')

    # text_dark_bg：深色卡片上的文字，通常就是 bg_main
    palette['text_dark_bg'] = palette.get('bg_main', '#ffffff')

    # highlight_bg：基于 primary 的半透明版
    if 'primary' in palette:
        r, g, b = hex_to_rgb(palette['primary'])
        palette['highlight_bg'] = f'rgba({r},{g},{b},0.15)'
    else:
        palette['highlight_bg'] = 'rgba(0,0,0,0.1)'

    return palette


def derive_from_primary(primary_hex: str, text_hex: str = None, bg_hex: str = None) -> dict:
    """
    只给了主色（可能还有正文色/背景色），推导出完整色板。
    用于用户只提供 1-3 个色号的情况。
    """
    pr = hex_to_rgb(primary_hex)
    pr_hls = colorsys.rgb_to_hls(pr[0] / 255, pr[1] / 255, pr[2] / 255)
    h, l, s = pr_hls

    # accent：主色亮 10%
    accent_hls = (h, min(1.0, l + 0.08), s)
    accent_rgb = colorsys.hls_to_rgb(*accent_hls)
    accent = rgb_to_hex(int(accent_rgb[0] * 255), int(accent_rgb[1] * 255), int(accent_rgb[2] * 255))

    # bg_main：极浅中性米白（偏向主色一点点）
    bg_main = bg_hex or '#f8f5ef'

    # text_main：极深中性色（偏向主色一点点）
    text_main = text_hex or '#2e2820'

    # bg_outer：主色饱和度降到 0.1，亮度 0.55
    outer_hls = (h, 0.55, 0.15)
    outer_rgb = colorsys.hls_to_rgb(*outer_hls)
    bg_outer = rgb_to_hex(int(outer_rgb[0] * 255), int(outer_rgb[1] * 255), int(outer_rgb[2] * 255))

    # card_bg：比 bg_main 再深一点点
    card_bg = '#eee8dc'

    palette = {
        'primary': primary_hex,
        'accent': accent,
        'bg_main': bg_main,
        'bg_outer': bg_outer,
        'text_main': text_main,
        'text_dark_bg': bg_main,
        'card_bg': card_bg,
        'highlight_bg': f'rgba({pr[0]},{pr[1]},{pr[2]},0.15)',
    }
    return palette


def main():
    if len(sys.argv) < 2:
        print("用法: python extract_palette.py <URL_or_file> [--json]")
        print("     python extract_palette.py --derive <primary_hex> [text_hex] [bg_hex]")
        sys.exit(1)

    if sys.argv[1] == '--derive':
        primary = sys.argv[2]
        text = sys.argv[3] if len(sys.argv) > 3 else None
        bg = sys.argv[4] if len(sys.argv) > 4 else None
        palette = derive_from_primary(primary, text, bg)
        print(json.dumps(palette, ensure_ascii=False, indent=2))
        return

    source = sys.argv[1]
    output_json = '--json' in sys.argv

    if os.path.isfile(source):
        with open(source, 'r', encoding='utf-8') as f:
            html = f.read()
    else:
        import requests
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        }
        html = requests.get(source, headers=headers, timeout=30).text

    counter = collect_colors(html)
    palette = classify_palette(counter)

    if output_json:
        print(json.dumps(palette, ensure_ascii=False, indent=2))
    else:
        print("从源码提取的配色方案：\n")
        labels = {
            'primary': '主色 (章节编号、强调字)',
            'accent': '辅色 (装饰线、边框)',
            'bg_main': '正文背景 (主容器底色)',
            'bg_outer': '外层边框色',
            'text_main': '正文文字',
            'text_dark_bg': '深色背景上的文字',
            'card_bg': '卡片背景',
            'highlight_bg': '高亮标记背景',
        }
        for key, label in labels.items():
            val = palette.get(key, '(未识别)')
            print(f"  {label:30s} {val}")


if __name__ == '__main__':
    main()

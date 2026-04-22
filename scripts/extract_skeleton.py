#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mofang 骨架抽取器

从公众号文章 URL（或本地 HTML 文件）中抽取"结构骨架"——即组件出现顺序，
忽略所有颜色和具体文字，只保留组件类型序列。

用法：
    python extract_skeleton.py <URL_or_file_path>
    python extract_skeleton.py <URL_or_file_path> --json
"""

import re
import sys
import html
import json
import os
import requests


HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                  '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
}


def fetch_html(url: str) -> str:
    """抓取文章 HTML。如果是本地文件路径，直接读取。"""
    if os.path.isfile(url):
        with open(url, 'r', encoding='utf-8') as f:
            return f.read()

    response = requests.get(url, headers=HEADERS, timeout=30)
    response.encoding = 'utf-8'
    return response.text


def extract_body(full_html: str) -> str:
    """从完整 HTML 中取出正文容器（js_content），取不到就用全文。"""
    if 'js_content' not in full_html:
        return full_html
    patterns = [
        r'<div[^>]*id="js_content"[^>]*>([\s\S]*?)</div>\s*<div[^>]*class="(?:ct_mpda_wrp|qr_code|rich_media_area_extra)',
        r'id="js_content"[^>]*>([\s\S]*?)<div[^>]*class="rich_media_area_extra"',
        r'<div[^>]*id="js_content"[^>]*>([\s\S]*?)</div>\s*(?:<script|$)',
    ]
    for p in patterns:
        m = re.search(p, full_html, re.IGNORECASE)
        if m:
            return m.group(1)
    return full_html


def classify_component(tag_html: str, inner_text: str) -> str:
    """
    给一个顶层 section/p/h2 分类到 components.md 定义的 14 种组件之一。
    返回组件名（字符串），未识别返回 'paragraph'。
    """
    s = tag_html.lower()
    text_len = len(inner_text.strip())

    # 章节标题（h2 或包含 display:table + 数字编号）
    if '<h2' in s or ('display:table' in s.replace(' ', '') and re.search(r'>\s*\d+\s*<', tag_html)):
        return 'section_heading'

    # 小节标题 h3
    if '<h3' in s:
        return 'subheading'

    # 引言/摘要卡片：深色背景 + 浅色文字（背景色是深色）
    bg_match = re.search(r'background-color:\s*#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})', tag_html)
    if bg_match:
        hex_color = bg_match.group(1)
        if len(hex_color) == 3:
            hex_color = ''.join(c * 2 for c in hex_color)
        r, g, b = int(hex_color[:2], 16), int(hex_color[2:4], 16), int(hex_color[4:], 16)
        brightness = (r * 299 + g * 587 + b * 114) / 1000

        # 深色背景
        if brightness < 100:
            if text_len < 60:
                return 'centered_quote'  # 深色+短文字 = 金句
            return 'intro_card'  # 深色+长文字 = 引言卡片

        # 中等亮度背景（彩色卡片）
        if brightness < 180 and text_len < 60:
            return 'centered_quote'

    # 引用框：左边框 + 浅背景
    if 'border-left' in s and ('background' in s or 'rgba' in s) and text_len < 200:
        return 'blockquote'

    # 左边框重点段落：只有 border-left，没有背景
    if 'border-left' in s and 'background' not in s and text_len < 200:
        return 'accent_paragraph'

    # 步骤卡片：多个子 section + "第X步"、"步骤"、数字标签
    if re.search(r'第[一二三四五六七八九十\d]+步|step\s*\d', tag_html, re.IGNORECASE):
        return 'steps_card'

    # 对比双栏：display:table + 多个 table-cell
    if tag_html.lower().count('table-cell') >= 2 and 'width' in s:
        return 'two_column'

    # 信息框/要点框：有背景 + border + 多个 p
    p_count = len(re.findall(r'<p\b', tag_html, re.IGNORECASE))
    if 'background' in s and 'border' in s and p_count >= 2:
        return 'info_box'

    # 带编号列表：里面有数字+标题模式
    if re.search(r'<(?:span|strong)[^>]*>\s*\d+[\.、]', tag_html):
        return 'numbered_list'

    # 无序列表：多个带圆点/小符号的 p
    if p_count >= 2 and (re.search(r'border-radius:\s*50%', tag_html) or re.search(r'list-style|•|●|·', tag_html)):
        return 'bullet_list'

    # SVG 图表 → 标记为图片占位
    if '<svg' in s:
        return 'image_chart'

    # 图片
    if '<img' in s:
        return 'image'

    # 分割线
    if 'border-top' in s and text_len < 5:
        return 'divider'

    # 默认当作段落
    return 'paragraph'


def strip_tags(s: str) -> str:
    """粗暴去标签拿纯文本，用于估计内容长度。"""
    text = re.sub(r'<[^>]+>', '', s)
    return html.unescape(text).strip()


def peel_wrappers(body_html: str, max_depth: int = 10, threshold: int = 5) -> str:
    """
    递归钻进内容容器，穿透壳子 section/div。
    规则：如果顶层块数 < threshold，或某个块占据 > 70% 的字符量，就钻进去。
    """
    for _ in range(max_depth):
        body_html = body_html.strip()
        blocks = split_top_level(body_html)

        if not blocks:
            return body_html

        biggest = max(blocks, key=len)
        ratio = len(biggest) / max(len(body_html), 1)

        # 已经到内容层：顶层块足够多，且没有某个块占绝对多数
        if len(blocks) >= threshold and ratio < 0.7:
            return body_html

        # 钻进最大的块
        m = re.match(r'^<(section|div)(\s[^>]*)?>([\s\S]*)</\1>\s*$',
                     biggest.strip(), re.IGNORECASE)
        if m:
            body_html = m.group(3).strip()
            continue
        break
    return body_html


def split_top_level(body_html: str) -> list:
    """把 body_html 按顶层 section/div/p/h1-h6/hr/img 切开返回原样片段列表。"""
    blocks = []
    i = 0
    n = len(body_html)
    tag_re = re.compile(r'<(/?)(section|div|p|h1|h2|h3|h4|h5|h6|hr|img|svg)(\s[^>]*)?>', re.IGNORECASE)

    while i < n:
        m = tag_re.search(body_html, i)
        if not m:
            break
        is_close = m.group(1) == '/'
        tag = m.group(2).lower()
        if is_close:
            i = m.end()
            continue
        if tag in ('hr', 'img'):
            blocks.append(body_html[m.start():m.end()])
            i = m.end()
            continue
        depth = 1
        search_from = m.end()
        close_re = re.compile(r'<(/?)' + tag + r'(\s[^>]*)?>', re.IGNORECASE)
        end_pos = m.end()
        while depth > 0:
            cm = close_re.search(body_html, search_from)
            if not cm:
                end_pos = n
                break
            if cm.group(1) == '/':
                depth -= 1
                end_pos = cm.end()
                search_from = cm.end()
                if depth == 0:
                    break
            else:
                depth += 1
                search_from = cm.end()
        blocks.append(body_html[m.start():end_pos])
        i = end_pos
    return blocks


def count_top_level_sections(html_str: str) -> int:
    """数 html_str 里顶层 section/div 有几个。"""
    count = 0
    i = 0
    n = len(html_str)
    tag_re = re.compile(r'<(/?)(section|div)(\s[^>]*)?>', re.IGNORECASE)
    depth = 0
    while i < n:
        m = tag_re.search(html_str, i)
        if not m:
            break
        if m.group(1) == '/':
            depth -= 1
            i = m.end()
        else:
            if depth == 0:
                count += 1
            depth += 1
            i = m.end()
    return count


def extract_top_level_blocks(body_html: str) -> list:
    """
    把正文按"顶层块"切开。顶层块通常是直接子 section 或独立 p。
    用简单的栈匹配找平衡的 <section>...</section>，中间夹杂的顶层 <p>/<h2>/<hr> 也算一块。
    """
    body_html = peel_wrappers(body_html)

    blocks = []
    i = 0
    n = len(body_html)

    tag_re = re.compile(r'<(/?)(section|p|h1|h2|h3|h4|hr|img|svg)(\s[^>]*)?>', re.IGNORECASE)

    while i < n:
        m = tag_re.search(body_html, i)
        if not m:
            break

        is_close = m.group(1) == '/'
        tag = m.group(2).lower()

        if is_close:
            i = m.end()
            continue

        # 自闭合或空标签
        if tag in ('hr', 'img'):
            blocks.append(body_html[m.start():m.end()])
            i = m.end()
            continue

        # 找对应的闭合标签（平衡匹配）
        depth = 1
        search_from = m.end()
        close_re = re.compile(r'<(/?)' + tag + r'(\s[^>]*)?>', re.IGNORECASE)
        end_pos = m.end()

        while depth > 0:
            cm = close_re.search(body_html, search_from)
            if not cm:
                end_pos = n
                break
            if cm.group(1) == '/':
                depth -= 1
                end_pos = cm.end()
                search_from = cm.end()
                if depth == 0:
                    break
            else:
                depth += 1
                search_from = cm.end()

        block = body_html[m.start():end_pos]
        blocks.append(block)
        i = end_pos

    return blocks


def extract_heading_text(section_html: str) -> str:
    """从章节标题块里提取纯标题文字（h1-h4 内的第一段文字）。"""
    m = re.search(r'<h[1-4][^>]*>([\s\S]*?)</h[1-4]>', section_html, re.IGNORECASE)
    if m:
        return strip_tags(m.group(1))
    return strip_tags(section_html)


def scan_block(block_html: str, raw: list, depth: int = 0, max_depth: int = 3):
    """
    扫描一个 block，追加组件到 raw。
    如果一个 block 本身是"章节容器"（内部先有 h2，然后有其他内容），就拆开章节头后继续扫内部。
    """
    text = strip_tags(block_html)
    if not text and '<img' not in block_html and '<svg' not in block_html and '<hr' not in block_html:
        return

    comp = classify_component(block_html, text)

    # 如果是章节标题，且内部除了 h2 还有其他组件，分两步输出
    if comp == 'section_heading' and depth < max_depth:
        # 拿章节标题文字
        heading_text = extract_heading_text(block_html)
        raw.append({
            'type': 'section_heading',
            'preview': heading_text[:40] + ('…' if len(heading_text) > 40 else '')
        })

        # 从 block 中移除 h2 部分，扫剩下的
        remainder = re.sub(r'<h[1-4][\s\S]*?</h[1-4]>', '', block_html, count=1, flags=re.IGNORECASE)
        # 同时移除顶层紧随 h2 的分割线 section（那是标题的一部分）
        # 把剩下的当成章节内容扫
        inner_blocks = extract_top_level_blocks(remainder)
        # 如果剥出来的内部块很少，可能 h2 被嵌套了，尝试更深
        if len(inner_blocks) <= 1:
            peeled = peel_wrappers(remainder, threshold=3)
            inner_blocks = extract_top_level_blocks(peeled)

        for ib in inner_blocks:
            scan_block(ib, raw, depth + 1, max_depth)
        return

    # 非章节标题：直接识别
    raw.append({
        'type': comp,
        'preview': text[:40] + ('…' if len(text) > 40 else '')
    })


def extract_skeleton(body_html: str, max_components: int = 60) -> list:
    """
    抽取骨架——返回组件类型的列表。
    只保留醒目组件（粗粒度），连续相同的 paragraph 合并成一个。
    """
    blocks = extract_top_level_blocks(body_html)
    raw = []
    for b in blocks:
        scan_block(b, raw)

    # 合并连续的 paragraph
    merged = []
    for item in raw:
        if merged and merged[-1]['type'] == 'paragraph' and item['type'] == 'paragraph':
            merged[-1]['preview'] = merged[-1]['preview'].split('…')[0][:30] + '…（多段）'
            continue
        merged.append(item)

    return merged[:max_components]


def format_skeleton_human(skeleton: list) -> str:
    """人类可读的骨架清单。"""
    type_names = {
        'section_heading': '【章节标题】',
        'subheading': '【小节标题】',
        'intro_card': '【引言卡片·深色】',
        'centered_quote': '【金句·居中】',
        'blockquote': '【引用框·浅色】',
        'accent_paragraph': '【左边框重点段】',
        'steps_card': '【步骤卡片】',
        'two_column': '【对比双栏】',
        'info_box': '【信息框/要点框】',
        'numbered_list': '【带编号列表】',
        'bullet_list': '【无序列表】',
        'image': '【图片】',
        'image_chart': '【图表/SVG】',
        'divider': '【分割线】',
        'paragraph': '【正文段落】',
    }
    lines = []
    for i, item in enumerate(skeleton, 1):
        name = type_names.get(item['type'], item['type'])
        lines.append(f"{i:2d}. {name}  —  {item['preview']}")
    return '\n'.join(lines)


def main():
    if len(sys.argv) < 2:
        print("用法: python extract_skeleton.py <URL_or_file> [--json]")
        sys.exit(1)

    url = sys.argv[1]
    output_json = '--json' in sys.argv

    try:
        full_html = fetch_html(url)
    except Exception as e:
        print(f"抓取失败: {e}")
        sys.exit(1)

    body = extract_body(full_html)
    skeleton = extract_skeleton(body)

    if output_json:
        print(json.dumps(skeleton, ensure_ascii=False, indent=2))
    else:
        print(f"共识别 {len(skeleton)} 个组件：\n")
        print(format_skeleton_human(skeleton))


if __name__ == '__main__':
    main()

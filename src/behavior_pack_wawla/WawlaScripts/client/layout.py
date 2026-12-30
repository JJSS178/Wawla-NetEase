# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Logical UI pixels, before the engine applies its UI scale."""
from WawlaScripts.common.values import plain

LINE = 11
LIMIT = 24
CELL = 19
STATUS_ROW = 10
TOOL_SPACE = 20


def advance(ch):
    if ch in u"il!.,:;'|":
        return 3
    if ch in u' tI[](){}':
        return 4
    if ch in u'fk<>"':
        return 5
    if ch in u'@~%MW':
        return 7
    return 6 if ord(ch) < 256 else 10


def width(text):
    return sum(advance(ch) for ch in plain(text).decode('utf-8', 'replace')) + 2


def split_line(text, available):
    if width(text) <= available:
        return [text]
    rows, run, style = [], u'', u''
    used = 0
    color = False
    for char in text.decode('utf-8', 'replace'):
        if color:
            style = u'§' + char
            run += style
            color = False
            continue
        if char == u'§':
            color = True
            continue
        step = advance(char)
        if used + step > available - 2:
            rows.append(run.encode('utf-8'))
            run, used = style, 0
        run += char
        used += step
    if run:
        rows.append(run.encode('utf-8'))
    return rows


def title_tool_space(card):
    return TOOL_SPACE if card.tool and not card.tool_line else 0


def graphics(card):
    """Shared order, width and height for the layout and renderer."""
    if card.tool and card.tool_line:
        yield 'tool', TOOL_SPACE, 13
    for name, values in (('hearts', card.hearts), ('armor', card.armor)):
        if values:
            cols = card.heart_columns if name == 'hearts' else STATUS_ROW
            yield name, 8*min(len(values), cols), 10*((len(values)+cols-1)//cols)
    if card.named:
        yield 'named', min(186, 14+max(width(text) for _, text in card.named)), 12*len(card.named)
    if card.stacks:
        count = min(len(card.stacks), 54)
        cols = card.item_columns
        yield 'stacks', CELL*min(count, cols), CELL*((count+cols-1)//cols)
    if card.furnace:
        yield 'furnace', 92, 19
    if card.meter is not None:
        yield 'meter', 92, 8
    if card.gauges:
        yield 'gauges', min(214, max(108, max(width(text) for _, text, _ in card.gauges))), 18*len(card.gauges)


def graphic_dimensions(card):
    w = h = 0
    for _, x, y in graphics(card):
        w, h = max(w, x), h+y
    return w, h


def scale_for(card, size, mobile, prefs):
    # A long caption can wrap. Hearts, slots and icons must fit in one row.
    # Reserve the touch controls in screen pixels, independently of HUD scale.
    top = 21 if mobile and prefs['y'] < 10 else 1
    graphic, height = graphic_dimensions(card)
    minimum_w = (24 if card.icon else 6) + max(40+title_tool_space(card), graphic) + 6
    minimum_h = 8 + height + 3 * LINE
    return min(prefs.get('scale', 100) / 100., (int(size[0])-2) / float(minimum_w),
               (int(size[1])-top) / float(minimum_h))


def pixels(value, scale):
    return int(value * scale + .5)


def clipped(text, available):
    if width(text) <= available:
        return text
    return split_line(text, max(14, available-10))[0] + '…'


def display_lines(card, available, capacity):
    room = capacity - bool(card.source)
    title_area = max(24, available-title_tool_space(card))
    lines = split_line(card.title, title_area)
    # Keep at least one detail row, e.g. machine progress, even when zoomed
    # into a narrow screen with a multi-line block name.
    limit = room - bool(card.lines)
    if len(lines) > limit:
        lines = lines[:limit]
        lines[-1] = split_line(lines[-1], title_area - 10)[0] + '…'
    first = len(lines)
    for line in card.lines:
        lines.extend(split_line(line, available))
        if len(lines) > room:
            lines = lines[:room]
            if width(lines[-1]) + 10 <= available:
                lines[-1] += '§7…'
            elif room > first + 1:
                lines[-1] = '§7…'
            break
    if card.source:
        lines.append(clipped(card.source, available))
    return lines, first


def bounds(card, size, mobile, prefs, scale=None):
    canvas_w, canvas_h = map(int, size)
    scale = scale if scale is not None else scale_for(card, size, mobile, prefs)
    left = 24 if card.icon else 6
    graphic, space = graphic_dimensions(card)
    top = 21 if mobile and prefs['y'] < 10 else 1
    # Wrap in unscaled font units, then place the finished panel in screen units.
    available = max(40, min(int(canvas_w / scale) - left - 12, 260))
    capacity = max(3, min(LIMIT, (int((canvas_h - top) / scale) - 14 - space) // LINE))
    lines, first = display_lines(card, available, capacity)
    text_width = max(graphic, width(lines[0])+title_tool_space(card), max(width(text) for text in lines))
    # A one-digit percentage should occupy exactly as much room as a two-digit one.
    if 0 < card.breaking < 10:
        for text in lines[first:]:
            if text.endswith(' %d%%' % card.breaking):
                text_width = max(text_width, min(available, width(text)+6))
    w = min(canvas_w - 2, pixels(text_width + left + 6, scale))
    h = pixels(max(25, 8 + space + len(lines) * LINE), scale)
    x = (canvas_w - w) * prefs['x'] // 100
    y = max(top, (canvas_h - h) * prefs['y'] // 100)
    rows = [(text, pixels(4 + i*LINE + (space if i >= first else 0), scale))
            for i, text in enumerate(lines)]
    return (x, y), (w, h), pixels(left, scale), pixels(4 + first*LINE, scale), rows


def frame(w, h, edge=1, square=False):
    inner = w - 2 * edge
    side = h - 4 * edge
    inset = 0 if square else edge
    span = w-2*inset
    return {'fill': ((0, edge), (w, h-2*edge)), 'cap': ((inset, 0), (span, edge)),
            'foot': ((inset, h-edge), (span, edge)), 'top': ((edge, edge), (inner, edge)),
            'bottom': ((edge, h-2*edge), (inner, edge)),
            'left': ((edge, 2*edge), (edge, side)), 'right': ((w-2*edge, 2*edge), (edge, side))}

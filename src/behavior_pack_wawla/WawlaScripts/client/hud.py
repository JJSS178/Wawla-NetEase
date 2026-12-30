# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
import mod.client.extraClientApi as api

from WawlaScripts.client.layout import (bounds, frame, pixels, scale_for, LINE, graphics, clipped,
                                         STATUS_ROW, CELL, TOOL_SPACE)

ScreenNode = api.GetScreenNodeCls()
BOX = 'wawla_box'
FRAMES = {'fill': 'base', 'cap': 'base', 'foot': 'base', 'top': 'upper', 'bottom': 'lower',
          'left': 'gradient', 'right': 'gradient'}


def find_box(node):
    for p in node.GetAllChildrenPath('/') or ():
        if p.rstrip('/').split('/')[-1] == BOX:
            return '/' + p.strip('/')
    return ''


class Tooltip(ScreenNode):
    def __init__(self, namespace, name, params):
        ScreenNode.__init__(self, namespace, name, params)
        self.panel = None
        self.path = ''
        self.controls = {}
        self.previous = {}
        self.last = None
        self.current = {}
        self.scale = 1.
        self.debug = False

    def Create(self):
        self.path = find_box(self)
        if self.path:
            self.panel = self.GetBaseUIControl(self.path)
        if not self.panel:
            print('[Wawla] Missing HUD panel, check the resource pack.')

    def Destroy(self):
        self.panel = None
        self.last = None
        self.previous.clear()
        self.controls.clear()

    def control(self, name):
        if name not in self.controls:
            if name.startswith(('stack','amount')):
                group = '/grid/'
            elif name[0] in ('h','a') and name[1:].isdigit():
                group = '/status/'
            else:
                group = '/'
            self.controls[name] = self.GetBaseUIControl(self.path + group + name)
        return self.controls[name]

    def hide(self):
        if self.panel and self.last is not None:
            self.panel.SetVisible(False)
            self.last = None

    def engine_info(self, enabled):
        if self.panel and self.debug != enabled:
            self.debug = enabled
            node = self.GetBaseUIControl(self.path.rsplit('/', 1)[0] + '/wawla_engine')
            if node:
                node.SetVisible(enabled)

    def px(self, value):
        return pixels(value, self.scale)

    def place(self, name, point, size, kind='', data=None):
        item = (point, size, kind, data, self.scale if kind == 'text' else None)
        self.current[name] = item
        old = self.previous.get(name)
        if old == item:
            return
        c = self.control(name)
        if not c:
            return
        if not old or point != old[0]:
            c.SetPosition(point)
        if not old or size != old[1]:
            c.SetSize(size)
        if kind == 'text' and (not old or old[4] != self.scale):
            c.asLabel().SetTextFontSize(self.scale)
        if not old or old[3] != data:
            if kind == 'text':
                c.asLabel().SetText(data, False)
            elif kind == 'item':
                c.asItemRenderer().SetUiItem(data[0], data[1], data[2])
            elif kind == 'sprite':
                c.asImage().SetSprite('textures/wawla/' + data)
            elif kind == 'frame':
                if not old or old[3][1] != data[1]:
                    c.asImage().SetSprite('textures/wawla/' + data[1])
                c.SetAlpha(data[0])
            elif kind == 'progress':
                # UVs are in the original 28 x 16 texture, even at 200% scale.
                c.asImage().SetSpriteUV((0, 0))
                c.asImage().SetSpriteUVSize((data, 16))
        if not old:
            c.SetVisible(True, False)

    def icon(self, name, pos, stack, side=16):
        self.place(name, pos, (self.px(side), self.px(side)), 'item',
                   (stack['id'], stack.get('aux', 0), bool(stack.get('star'))))

    def tool(self, card, x, y):
        px = self.px
        self.icon('tool', (x, y), card.tool, 12)
        if card.tool_ok is not None:
            self.place('check', (x+px(9), y+px(5)), (px(8), px(8)), 'sprite',
                       'yes' if card.tool_ok else 'no')

    def status(self, name, card, x, y):
        px = self.px
        prefix, texture = ('h', 'heart') if name == 'hearts' else ('a', 'armor')
        columns = card.heart_columns if name == 'hearts' else STATUS_ROW
        for i, value in enumerate(getattr(card, name)):
            row, col = divmod(i, columns)
            start = px(8*col)
            self.place(prefix+str(i), (x+start, y+px(10*row)), (px(8*col+8)-start, px(8)),
                       'sprite', texture+str(value))

    def named(self, entries, x, y, length):
        px = self.px
        for i, (stack, text) in enumerate(entries[:9]):
            top = y+px(i*12)
            self.icon('small%d' % i, (x, top), stack, 10)
            label = clipped(text, int(length/self.scale)-13)
            self.place('caption%d' % i, (x+px(13), top), (length-px(13), px(LINE)), 'text', label)

    def stacks(self, card, x, y):
        px = self.px
        for i, stack in enumerate(card.stacks[:54]):
            row, col = divmod(i, card.item_columns)
            left, top = x+px(col*CELL), y+px(row*CELL)
            self.icon('stack%d' % i, (left+px(1), top), stack)
            count = stack.get('count', 1)
            if count > 1:
                text = str(count) if count < 1000 else '%.1fk' % (count/1000.)
                self.place('amount%d' % i, (left-px(2), top+px(7)), (px(20), px(LINE)), 'text', text)

    def meter(self, left, y, length, data, prefix='meter'):
        kind, part = data
        edge = max(1, self.px(1))
        height = max(2*edge+1, self.px(5))
        self.place(prefix+'_base', (left, y), (length, height))
        filled = (length-2*edge) * part // 1000
        if filled:
            self.place(prefix+'_fill', (left+edge, y+edge), (filled, height-2*edge),
                       'sprite', kind + '_fill')

    def gauges(self, entries, left, y, length):
        px = self.px
        for i,(kind,text,part) in enumerate(entries):
            at = y+px(18*i)
            prefix = 'gauge%d' % i
            self.place(prefix, (left,at), (length,px(LINE)), 'text', clipped(text,int(length/self.scale)))
            self.meter(left,at+px(LINE),length,(kind,part),prefix)

    def furnace(self, x, y, graphic, bottom):
        slots, filled = graphic
        px = self.px
        # Collectors and condensers often have only a product. Leave space
        # only for the ingredient/fuel icons that will actually be drawn.
        arrow_x = x + px(20 * sum(bool(stack) for stack in slots[:2]))
        count_y = min(y + px(7), bottom - px(LINE))
        offset = 0
        for i, stack in enumerate(slots):
            if not stack:
                continue
            at = arrow_x + px(33) if i == 2 else x + px(offset)
            offset += 20
            self.icon('in%d' % i, (at, y), stack)
            if 1 < stack.get('count', 1) < 1000:
                self.place('n%d' % i, (at-px(3), count_y), (px(20), px(LINE)), 'text', str(stack['count']))
        self.place('arrow', (arrow_x, y), (px(28), px(16)))
        if filled:
            self.place('arrow_fill', (arrow_x, y), (max(1, px(filled)), px(16)), 'progress', filled)

    def paint(self, card, prefs, layout):
        px = self.px
        point, wh, left, y, rows = layout
        w, h = wh
        edge = max(1, px(1))
        graphic_y = y + edge
        self.panel.SetSize(wh)
        self.panel.SetPosition(point)
        theme = 'dark_' if prefs['dark'] else ''
        for name, (pos, dims) in frame(w, h, edge, prefs['square']).items():
            self.place(name, pos, dims, 'frame', (prefs['alpha']/100., theme+FRAMES[name]))
        for i, (text, top) in enumerate(rows):
            self.place('r%d' % i, (left, top), (w-left-px(2), px(LINE)), 'text', text)
        if card.icon:
            top = (h-px(16))//2 if prefs['centericon'] else px(4)
            self.icon('icon', (px(5), top), card.icon)
            if card.badge:
                self.icon('badge', (px(13), top+px(8)), card.badge, 8)
        if card.tool and not card.tool_line:
            self.tool(card, w-px(TOOL_SPACE+3), px(3))
        length = max(2*edge+1, w-left-px(6))
        offset = 0
        for group, _, height in graphics(card):
            top = graphic_y+px(offset)
            offset += height
            if group == 'tool':
                self.tool(card, left, top-edge)
            elif group in ('hearts', 'armor'):
                self.status(group, card, left, top)
            elif group == 'named':
                self.named(card.named, left, top, length)
            elif group == 'stacks':
                self.stacks(card, left, top)
            elif group == 'furnace':
                bottom = next((at for _, at in rows if at > y), h-edge)
                self.furnace(left, top, card.furnace, min(bottom, y+px(offset)))
            elif group == 'meter':
                self.meter(left, top, length, (card.meter_kind,card.meter))
            elif group == 'gauges':
                self.gauges(card.gauges,left,top,length)
        if card.breaking:
            filled = max(1, (w-2*edge)*card.breaking//100)
            self.place('breaking', (edge, h-2*edge), (filled, edge), 'sprite',
                       'break_ok' if card.can_drop else 'break_bad')

    def show(self, card, size, mobile, prefs):
        if not self.panel or not size or min(size) < 80:
            self.hide()
            return
        state = (card.signature(), size, mobile, prefs['alpha'], prefs['x'], prefs['y'], prefs.get('scale', 100),
                 prefs['dark'], prefs['centericon'], prefs['square'])
        if self.last == state:
            return
        self.scale = scale_for(card, size, mobile, prefs)
        self.current = {}
        self.paint(card, prefs, bounds(card, size, mobile, prefs, self.scale))
        for old in self.previous:
            if old not in self.current:
                control = self.control(old)
                if control:
                    control.SetVisible(False, False)
        if self.last is None:
            self.panel.SetVisible(True, False)
        self.last = state
        self.previous = self.current
        self.UpdateScreen(False)

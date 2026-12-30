# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Patch only native UI labels. No slot handlers, item replacement or screen overrides."""
import json
import re
import mod.client.extraClientApi as api

from WawlaScripts.client.items import MARK, BOOK, original
from WawlaScripts.common.values import utf8, item_id, item_aux, plain

ROOT = '/variables_button_mappings_and_controls'
HOVER = '/item_button_ref/hover'
TIP = HOVER + '/highlight/hover_text'
ICON = '/item_cell/item/common.item_renderer'
FACTORY = '/selected_item_details_factory'
LABEL = '/popup_tip_text/item_panel_image/item_text_label'
SCREENS = frozenset(name + '_screen' for name in (
    'inventory creative crafting crafting_table anvil grindstone enchanting chest small_chest '
    'large_chest barrel shulker_box ender_chest dispenser hopper dropper furnace blast_furnace '
    'smoker smithing_table smithing_table_2 cartography trade trade_2 loom stonecutter brewing_stand '
    'horse beacon crafter netease_custom_chest netease_custom_shulker'
).split())
SLOT = re.compile(r'(hotbar|inventory|inv)(?:_grid)?(?:_item)?_?(\d+)$')
POCKET = re.compile(r'pocket_ui_container_item(\d+)$')


def player_index(path):
    tail = path.rsplit('/', 1)[-1]
    pocket = POCKET.match(tail)
    if pocket and '/inventory/inventory_panel/' in path:
        slot = int(pocket.group(1)) - 1
        if 0 <= slot < 36:
            return slot
    numbered = SLOT.search(tail)
    if numbered:
        slot = int(numbered.group(2)) - 1
        if numbered.group(1) == 'hotbar':
            return slot if 0 <= slot < 9 else None
        if 0 <= slot < 27:
            return slot + 9


def caption(tip):
    fields = tip.GetPropertyBag()
    if isinstance(fields, basestring) and fields:
        try:
            fields = json.loads(fields)
        except ValueError:
            # A renderer may be between native bindings during page changes.
            return ''
    if isinstance(fields, dict):
        return utf8(fields.get('#hover_text'))
    return ''


def title_of(text):
    return plain(text).split('\n', 1)[0].strip()


class Slot(object):
    def __init__(self, ui, base):
        self.index = player_index(base)
        self.tip = ui.GetBaseUIControl(base + TIP)
        self.hover = ui.GetBaseUIControl(base + HOVER)
        icon = ui.GetBaseUIControl(base + ICON)
        self.icon = icon.asItemRenderer() if icon else None
        self.modified = False

    def active(self):
        return self.hover.GetVisible() and self.tip.GetVisible()

    def read(self, grid):
        icon = self.icon.GetUiItem()
        key = item_id(icon)
        if not grid.tips.interested(key):
            return None
        if key == BOOK and self.index is not None:
            stack = grid.at(self.index)
            if item_id(stack) == key:
                return stack
        return icon

    def update(self, grid):
        stack = self.read(grid)
        if not stack and not self.modified and grid.focus is not self:
            return
        text = caption(self.tip)
        if not text:
            return
        result = grid.tips.append(text, stack, grid.expanded, grid.key)
        if result != text:
            self.tip.SetPropertyBag({'#hover_text': result})
        self.modified = MARK in result

    def contains(self, point):
        pos = self.icon.GetGlobalPosition()
        size = self.icon.GetSize() if pos else None
        return bool(size and pos[0]-1 <= point[0] <= pos[0]+size[0]+1 and
                    pos[1]-1 <= point[1] <= pos[1]+size[1]+1)


def slot_paths(ui):
    # Walk native panels once. Stop at the slot instead of descending into every
    # visual effect attached by other packs to its item renderer.
    todo = [ROOT]
    cells, factories, grids = [], [], {}
    while todo:
        parent = todo.pop()
        children = ui.GetChildrenName(parent) or ()
        if 'item_button_ref' in children and 'item_cell' in children:
            cells.append(parent)
            continue
        if parent.endswith(('_grid', '/grid', '/ordered')):
            grids[parent] = len(children)
            # All cells in a Bedrock grid share the same template. Check one
            # slot before constructing paths to avoid walking every icon.
            if children:
                suffix = '/item' if parent.endswith('/ordered') else ''
                first = parent + '/' + children[0] + suffix
                parts = ui.GetChildrenName(first) or ()
                if 'item_button_ref' in parts and 'item_cell' in parts:
                    cells.extend(parent + '/' + name + suffix for name in children)
                    continue
        for name in children:
            if name == 'selected_item_details_factory':
                factories.append(parent)
            elif name not in ('item_cell', 'item_button_ref', 'common.item_renderer',
                              'popup_tip_text', 'sidebar', 'flying_item_renderer', 'background'):
                todo.append(parent + '/' + name)
    return cells, factories, grids


class InventoryTips(object):
    def __init__(self, tips, player_items, motion=None):
        self.tips = tips
        self.items = player_items
        self.motion = motion
        self.inv = api.GetMinecraftEnum().ItemPosType.INVENTORY
        self.expanded, self.key = False, 'Shift'
        self.switch('')

    def switch(self, screen):
        self.screen = utf8(screen)
        self.watch = self.screen.replace('_pocket', '') in SCREENS
        self.age = self.index = 0
        self.reload = 2
        self.cells, self.factories, self.grids = [], [], {}
        self.focus = self.picked = self.point = self.last_mouse = None
        self.tap_time = -90

    def changed(self):
        if self.watch and not self.reload:
            self.reload = self.age + 2

    def at(self, index):
        return self.items.GetPlayerItem(self.inv, index, True)

    def click(self, args):
        index = args.get('slotIndex', -1)
        if self.watch and 0 <= index < 36:
            self.picked = self.at(index)
            self.tap_time = self.age

    def collect(self, node):
        paths, self.factories, self.grids = slot_paths(node)
        self.cells = []
        for path in paths:
            cell = Slot(node, path)
            if cell.icon and cell.hover and cell.tip:
                self.cells.append(cell)
        self.index = self.reload = 0
        self.focus = self.last_mouse = None
        if not self.cells and self.age < 45:
            self.reload = self.age + 8

    def prepare(self):
        node = api.GetTopUINode()
        if not node:
            return None
        if self.reload and self.age >= self.reload:
            self.collect(node)
        elif self.age % 12 == 0 and not self.reload:
            if any(len(node.GetChildrenName(k) or ()) != v for k, v in self.grids.iteritems()):
                self.changed()
        return node

    def tick(self, top, touch, expanded, key):
        top = utf8(top)
        if top != self.screen:
            self.switch(top)
        if not self.watch:
            return
        self.age += 1
        self.expanded, self.key = expanded, key
        node = self.prepare()
        if not self.cells or not node or self.reload:
            return
        if touch:
            self.popup(node)
            if not self.motion:
                return
        self.hovered()
        # Prewarm a few slots per frame for native controls that cache their caption.
        for _ in xrange(min(6, len(self.cells))):
            cell = self.cells[self.index]
            self.index = (self.index + 1) % len(self.cells)
            if cell is not self.focus:
                cell.update(self)

    def hovered(self):
        point = self.motion.GetMousePosition() if self.motion else None
        if self.focus and self.focus.active() and (not point or self.focus.contains(point)):
            self.focus.update(self)
            return
        self.focus = None
        if point and point == self.last_mouse and self.age % 6:
            return
        self.last_mouse = point
        for cell in self.cells:
            if cell.active() and (not point or cell.contains(point)) and caption(cell.tip):
                self.focus = cell
                cell.update(self)
                break

    def match(self, source):
        title = title_of(source)
        if not title:
            return None
        if self.picked and self.age - self.tap_time < 66:
            key = item_id(self.picked)
            if key and self.tips.interested(key):
                actual = self.tips.names.item({'id': key, 'aux': item_aux(self.picked)})
                if title == title_of(actual):
                    return self.picked
        if self.point:
            for cell in self.cells:
                if cell.contains(self.point) and title_of(caption(cell.tip)) == title:
                    item = cell.read(self)
                    if item:
                        return item
        # Pocket factories may outlive the selected render control.
        for key in [BOOK] + self.tips.rules.fluids.keys() + self.tips.rules.power.keys():
            key = utf8(key)
            if self.tips.interested(key) and title == title_of(self.tips.names.item({'id': key})):
                return {'itemName': key}

    def popup(self, node):
        point = api.GetTouchPos()
        if point and min(point) >= 0 and any(point):
            self.point = point
        for root in self.factories:
            if 'popup_tip_text' not in (node.GetChildrenName(root) or ()):
                continue
            control = node.GetBaseUIControl(root + LABEL)
            label = control.asLabel() if control and control.GetVisible() else None
            if not label:
                continue
            text = utf8(label.GetText())
            if not text or text == '#selected_hover_text':
                continue
            stack = self.match(original(text))
            final = self.tips.append(text, stack, self.expanded, self.key)
            if text != final:
                label.SetText(final, True)

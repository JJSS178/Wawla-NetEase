# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Optional Hwyla numpad 3/4 bridge for the local JavaJEI 0.1.1 client.

The native inventory must finish attaching its JEI controller before the
query can be made. Nothing is loaded from another pack at import time.
"""
import mod.client.extraClientApi as api

INVENTORY = frozenset(('inventory_screen', 'inventory_screen_pocket', 'creative_screen',
                       'creative_screen_pocket', 'crafting.inventory_screen', 'crafting_screen'))
PLAY = frozenset(('', None, 'hud', 'hud_screen', 'hud.hud_screen'))


class Recipes(object):
    def __init__(self):
        self.pending = None
        self.entered = None
        self.controller = None
        self.stable = 0

    def open(self, stack, mode, tick):
        if not stack or self.pending:
            return
        system = api.GetSystem('JavaJEI', 'JavaJEIClient')
        catalog = getattr(system, 'catalog', None)
        if not catalog or not getattr(system, 'panel', None):
            return
        key = stack.get('id')
        aux = stack.get('aux', 0)
        if not key:
            return
        entry = catalog.find('%s:%d' % (key, aux)) if aux else None
        entry = entry or catalog.find(key)
        if entry is None:
            return
        self.pending = (system, entry, mode, tick)
        self.entered = self.controller = None
        self.stable = 0
        api.OpenInventoryGui(api.GetMinecraftEnum().InventoryType.ITEMS)

    def tick(self, top, tick):
        if not self.pending:
            return
        system, entry, mode, since = self.pending
        if tick - since > 75:
            self.pending = self.controller = None
            return
        if top not in INVENTORY:
            if self.entered is not None or top not in PLAY:
                self.pending = self.controller = None
            return
        if self.entered is None:
            self.entered = tick
        ui = system.panel.ui
        method = getattr(ui, 'showSidebarRecipes', None)
        if not method or ui.destroyed or ui.suspended:
            return
        # Cold inventory creation, catalog binding, and tab selection are
        # asynchronous. Do not open on a controller about to be replaced.
        if self.controller is not ui:
            self.controller, self.stable = ui, tick
        if ui.recipeOpen or ui.inventoryClosing or ui.settings.opened:
            self.pending = self.controller = None
            return
        if tick - self.stable < 3 or tick - self.entered < 5 or ui.recipeSwitching():
            return
        self.pending = self.controller = None
        method(entry, mode)

# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
import mod.client.extraClientApi as api

from WawlaScripts.config import MOD, SERVER, REPLY, HUD
from WawlaScripts.common.rules import Rules
from WawlaScripts.common.values import item_id, item_aux
from WawlaScripts.client.cards import Cards
from WawlaScripts.client.details import focus_book
from WawlaScripts.client.names import Names
from WawlaScripts.client.inventory import InventoryTips
from WawlaScripts.client.items import ItemTips
from WawlaScripts.client.recipes import Recipes
from WawlaScripts.client.session import Session
from WawlaScripts.client.settings import Settings
from WawlaScripts.client.targeting import Picking, Digging, BOSSES

Base = api.GetClientSystemCls()
GAME = ('hud_screen', 'hud', 'hud.hud_screen', '', None)
SETTINGS_SCREEN = 'netease_general_setting.setting_screen'
INPUT_PROXY = 'WawlaScripts.client.setting_inputs.PercentInputs'


def dingdongji_info(card, target, prefs):
    """Add optional cat and wolf details to the current card without a second raycast."""
    if not target.entity or target.name not in ('minecraft:cat', 'minecraft:wolf', 'js_ddj:frozen_cat'):
        return
    provider = getattr(api.GetSystem('js_ddj', 'Sleep'), 'GetWawlaInfo', None)
    if not provider:
        return
    info = provider(target.address, target.name, not prefs['language'])
    if not info:
        return
    card.lines[0:0] = info['lines']
    if info.get('item') and prefs['showitem']:
        card.icon = {'id': info['item'], 'aux': 0}
    if info.get('frozen'):
        card.hearts = ()
        card.armor = ()
        card.source = '§9§o叮咚基' if prefs['modname'] else ''


def key_caption(key):
    if 65 <= key <= 90 or 48 <= key <= 57:
        return chr(key)
    return {16: 'Shift', 17: 'Ctrl', 18: 'Alt', 32: 'Space', 20: 'Caps Lock',
            -99: 'Mouse 1', -98: 'Mouse 2', -97: 'Mouse 3'}.get(key, str(key))


class Overlay(Base):
    def __init__(self, namespace, system_name):
        Base.__init__(self, namespace, system_name)
        self.level = api.GetLevelId()
        self.cf = api.GetEngineCompFactory()
        self.enums = api.GetMinecraftEnum()
        self.game = self.cf.CreateGame(self.level)
        self.view = self.cf.CreatePlayerView(self.level)
        self.frame = 0
        self.ready = False
        self.hud = self.session = self.picker = self.settings = None
        self.dig = Digging()
        self.recipes = Recipes()
        self.debug_key = self.debug_info = self.chord = self.down = False
        self.ctrl = self.tab = self.overlay_key = False
        self.hidden = self.mobile = self.touch = False
        self.inputs_registered = False
        self.pending = 0
        self.ListenForEvent(MOD, SERVER, REPLY, self, self.reply)
        events = (('UiInitFinished', self.ui), ('OnScriptTickClient', self.tick),
                  ('OnKeyPressInGame', self.key), ('OnKeyboardControllerLayoutChangeClientEvent', self.keys),
                  ('GetEntityByCoordEvent', self.tap), ('StartDestroyBlockClientEvent', self.start_dig),
                  ('LeftClickReleaseClientEvent', self.stop_dig), ('TapOrHoldReleaseClientEvent', self.stop_dig),
                  ('PlayerTryDestroyBlockClientEvent', self.stop_dig), ('DimensionChangeClientEvent', self.dimension),
                  ('DimensionChangeFinishClientEvent', self.dimension_ready),
                  ('OnCarriedNewItemChangedClientEvent', self.carried), ('AddEntityClientEvent', self.add_entity),
                  ('RemoveEntityClientEvent', self.remove_entity), ('ScreenSizeChangedClientEvent', self.resize),
                  ('GridComponentSizeChangedClientEvent', self.grid), ('OnItemSlotButtonClickedEvent', self.click),
                  ('PushScreenEvent', self.screen), ('PopScreenAfterClientEvent', self.screen))
        for event, callback in events:
            self.ListenForEvent(api.GetEngineNamespace(), api.GetEngineSystemName(), event, self, callback)

    def ui(self, _=None):
        self.ready = False
        self.pid = api.GetLocalPlayerId()
        self.player = self.cf.CreatePlayer(self.pid)
        self.items = self.cf.CreateItem(self.pid)
        self.mobile = api.GetPlatform() in (1, 2)
        self.resize()
        self.keys()
        self.settings = Settings(self.cf, self.level, self.touch)
        if not self.inputs_registered:
            manager = api.GetNativeScreenManagerCls().instance()
            self.inputs_registered = manager.RegisterScreenProxy(SETTINGS_SCREEN, INPUT_PROXY)
        self.recipes = Recipes()
        self.p = self.settings.prefs
        self.rules = Rules(api.GetModConfigJson('modconfigs/wawla.json'))
        self.names = Names(self.game, self.items, self.rules, self.p)
        motion = None if self.mobile else self.cf.CreateActorMotion(self.pid)
        self.inventory = InventoryTips(ItemTips(self.names), self.items, motion)
        self.picker = Picking(self.cf, self.level, self.pid)
        seq = self.session.seq if self.session else 0
        self.session = Session(self, Cards(self.names), seq)
        self.held = self.items.GetCarriedItem() or {}
        api.RegisterUI(MOD, HUD, 'WawlaScripts.client.hud.Tooltip', 'wawla_display.hud')
        self.hud = api.GetUI(MOD, HUD) or api.CreateUI(MOD, HUD, {'isHud': 1})
        self.ready = True
        self.settings.register()

    def resize(self, _=None):
        self.size = self.game.GetScreenSize()
        self.touch = self.mobile or self.view.GetUIProfile() == 1 or self.view.GetToggleOption(
            self.enums.OptionId.INPUT_MODE) == self.enums.InputMode.Touch
        self.hidden = self.view.GetToggleOption(self.enums.OptionId.HIDE_HUD) == 1

    def keys(self, args=None):
        layout = self.view.GetControllerLayout(0) or {}
        self.sneak = int(layout.get('sneak', self.enums.KeyBoardType.KEY_LSHIFT))
        if args and args.get('action') == 'sneak':
            self.sneak = args['newKey']
        self.caption = key_caption(self.sneak)
        self.down = False
        self.ctrl = self.tab = self.overlay_key = False

    def key(self, args):
        if not self.ready:
            return
        key, pressed = int(args['key']), int(args['isDown']) == 1
        keys = self.enums.KeyBoardType
        playing = args.get('screenName') in GAME
        if key == keys.KEY_CONTROL:
            self.ctrl = pressed and playing
        elif key == keys.KEY_TAB:
            self.tab = pressed and playing
        elif key == keys.KEY_NUMPAD1:
            self.overlay_key = pressed and playing
        if key == self.sneak:
            self.down = pressed
        if key == keys.KEY_F3:
            if not pressed and self.debug_key and not self.chord:
                self.debug_info = not self.debug_info
            self.debug_key, self.chord = pressed, False
        if not pressed or not playing:
            return
        if key == keys.KEY_NUMPAD0:
            self.settings.open()
        elif key == keys.KEY_NUMPAD1:
            if not self.settings.prefs['hold'] or self.touch or not self.settings.prefs['show']:
                self.settings.flip('show')
        elif key == keys.KEY_NUMPAD2:
            self.settings.flip('liquid')
        elif key in (keys.KEY_NUMPAD3, keys.KEY_NUMPAD4):
            stack = self.recipe_target()
            if stack:
                self.recipes.open(stack, 'result' if key == keys.KEY_NUMPAD3 else 'input', self.frame)
        elif self.debug_key and key == keys.KEY_H:
            self.settings.flip('advanced')
            self.chord = True

    def recipe_target(self):
        data, target = self.session.data, self.session.target
        if not data or not target:
            return None
        if data.get('frame'):
            return data['frame']
        if target.entity:
            return data.get('drops') or data.get('falling')
        if data.get('books') and not self.player.isSneaking():
            book = data['books'].get(focus_book(target, data.get('states',{})))
            if book:
                return book
        return self.names.block(data)[1]

    def held_key(self):
        # ModPC also reports pickups into the selected stack. Count does not affect mining.
        return self.items.GetSlotId(), item_id(self.held), item_aux(self.held)

    def update_held(self, stack):
        self.held = stack or {}
        if self.dig.pos is not None:
            hand = self.held_key()
            # An unavailable time during a switch is retried on the next hand refresh.
            if hand != self.dig_hand and self.dig.retime(self.player, self.frame):
                self.dig_hand = hand

    def carried(self, args):
        self.update_held(args.get('itemDict'))

    def start_dig(self, args):
        if self.ready and args.get('playerId') == self.pid:
            timed = self.dig.start(self.player, args, self.frame)
            if self.dig.pos is not None:
                self.held = self.items.GetCarriedItem() or {}
                self.dig_hand = self.held_key() if timed else None

    def stop_dig(self, _=None):
        self.dig.stop()

    def add_entity(self, args):
        if self.picker:
            self.picker.track(args['id'], args.get('engineTypeStr'))

    def remove_entity(self, args):
        if self.picker:
            self.picker.special.pop(args['id'], None)
        if self.session and self.session.target and self.session.target.address == args['id']:
            self.clear()

    def tap(self, _=None):
        if self.ready and self.touch and api.GetTopUI() in GAME:
            self.picker.tap(self.frame)

    def dimension(self, args):
        if self.ready and args.get('playerId') == self.pid:
            self.clear()
            self.picker.chosen = None
            self.picker.special.clear()

    def dimension_ready(self, args):
        if self.ready and args.get('playerId') == self.pid:
            self.picker = Picking(self.cf, self.level, self.pid)
            self.resize()

    def grid(self, _=None):
        if self.ready:
            self.inventory.changed()

    def click(self, args):
        if self.ready:
            self.inventory.click(args)

    def screen(self, _=None):
        if self.ready:
            self.ctrl = self.tab = self.overlay_key = False
            self.clear()
            self.inventory.switch('')
            self.resize()

    def clear(self):
        self.dig.stop()
        if self.session:
            self.session.clear()
        if self.hud:
            self.hud.hide()

    def reply(self, msg):
        if not self.ready or not isinstance(msg, dict):
            return
        if msg.get('settings'):
            self.pending = 60
        else:
            self.session.accept(msg, self.frame)

    def visible(self):
        if self.p['hold'] and not self.touch and not self.overlay_key:
            return False
        return not (self.p['hidetab'] and self.tab or self.p['hidedebug'] and self.debug_info)

    def tick(self, _=None):
        if not self.ready:
            return
        self.frame += 1
        if self.frame % 15 == 0:
            self.resize()
            if not self.settings.inst and self.frame < 300:
                self.settings.register()
            if not self.hud:
                self.hud = api.GetUI(MOD, HUD) or api.CreateUI(MOD, HUD, {'isHud': 1})
        top = api.GetTopUI()
        self.settings.tick(top, self.frame)
        if self.recipes.pending:
            self.recipes.tick(top, self.frame)
        if self.pending:
            self.pending -= 1
            if top in GAME and self.pending < 57:
                self.pending = 0
                self.settings.open()
        self.inventory.tick(top, self.touch, self.down, self.caption)
        active = top in GAME and not self.hidden and self.p['show']
        if self.hud:
            self.hud.engine_info(active and self.debug_info)
        if not active or not self.hud or self.game.GetCurrentDimension() == -1:
            if self.session.target:
                self.clear()
            return
        if not self.visible():
            # Temporarily hiding the card must not interrupt ongoing mining.
            if self.session.target:
                self.session.clear()
                self.hud.hide()
            return
        if self.frame % 2:
            return
        self.inspect()

    def inspect(self):
        self.picker.mining = self.dig.pos
        target = self.picker.pick(self.frame, self.p)
        if (not target or (target.entity and not self.p['showents']) or
                (not target.entity and not self.p['showblocks']) or
                (target.name in BOSSES and not self.p['showbosses']) or
                (target.name == 'minecraft:item' and not self.p['drops'])):
            self.clear()
            return
        if self.frame % 12 == 0:
            self.update_held(self.items.GetCarriedItem())
        sneak = self.player.isSneaking()
        self.session.select(target, self.frame, sneak, self.settings.revision)
        pct = self.dig.percent(target, self.frame)
        card = self.session.card(self.held, sneak, pct, self.frame, self.caption)
        dingdongji_info(card, target, self.p)
        if self.p['lite'] and not sneak:
            card.simplify()
        elif self.p['position'] or self.p['distance'] or self.p['face']:
            card.lines.extend(self.picker.location_lines(target, self.p, self.ctrl))
        self.hud.show(card, self.size, self.touch, self.p)

    def Destroy(self):
        self.ready = False
        if self.inputs_registered:
            api.GetNativeScreenManagerCls().instance().UnRegisterScreenProxy(SETTINGS_SCREEN, INPUT_PROXY)
            self.inputs_registered = False
        self.recipes = None
        self.hud = self.session = self.picker = self.settings = None

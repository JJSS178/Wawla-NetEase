# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
from WawlaScripts.common import lang
from WawlaScripts.common.values import MC, leaf, plain, utf8, clean, item_id, item_aux
from WawlaScripts.common.blocks import tool_id
from WawlaScripts.common.machines import LIT, MACHINES

TABLES = (lang.zh_CN, lang.en_US, lang.de_DE, lang.es_ES, lang.fr_FR,
          lang.pl_PL, lang.ru_RU, lang.sv_SE)
BLOCK_ITEMS = {
    'lit_furnace': 'furnace', 'lit_blast_furnace': 'blast_furnace', 'lit_smoker': 'smoker',
    'flowing_water': 'water_bucket', 'flowing_lava': 'lava_bucket', 'water': 'water_bucket',
    'lava': 'lava_bucket', 'lit_redstone_ore': 'redstone_ore', 'lit_deepslate_redstone_ore': 'deepslate_redstone_ore',
    'carrots': 'carrot', 'potatoes': 'potato', 'beetroot': 'beetroot', 'beetroots': 'beetroot',
    'redstone_wire': 'redstone', 'unlit_redstone_torch': 'redstone_torch',
    'unpowered_comparator': 'comparator', 'powered_comparator': 'comparator',
    'unpowered_repeater': 'repeater', 'powered_repeater': 'repeater', 'wall_sign': 'oak_sign',
    'standing_sign': 'oak_sign', 'melon_stem': 'melon_seeds', 'pumpkin_stem': 'pumpkin_seeds',
}
BLOCK_LABELS = {
    'player_head': '玩家头颅', 'player_wall_head': '玩家头颅', 'player_skull': '玩家头颅',
    'water': '水', 'flowing_water': '水', 'lava': '熔岩', 'flowing_lava': '熔岩',
    'melon_stem': '西瓜茎', 'pumpkin_stem': '南瓜茎', 'cocoa': '可可果',
    'nether_wart': '下界疣', 'wheat': '小麦', 'carrots': '胡萝卜', 'potatoes': '马铃薯',
    'beetroot': '甜菜根', 'beetroots': '甜菜根', 'portal': '下界传送门',
    'end_portal': '末地传送门', 'fire': '火', 'soul_fire': '灵魂火',
    'redstone_wire': '红石线', 'frame': '物品展示框', 'glow_frame': '荧光物品展示框',
}
JOBS = {'unskilled': '无业', 'farmer': '农民', 'fisherman': '渔夫', 'shepherd': '牧羊人',
        'fletcher': '制箭师', 'librarian': '图书管理员', 'cartographer': '制图师', 'cleric': '牧师',
        'armorer': '盔甲匠', 'weaponsmith': '武器匠', 'toolsmith': '工具匠', 'butcher': '屠夫',
        'leatherworker': '皮匠', 'mason': '石匠', 'nitwit': '傻子', 'zombie': '僵尸', 'witch': '女巫'}
INFESTED = ('stone', 'cobblestone', 'stone_bricks', 'mossy_stone_bricks',
            'cracked_stone_bricks', 'chiseled_stone_bricks', 'deepslate')


def readable(key):
    return leaf(key).replace('_', ' ').title()


def usable(name):
    return bool(name and not name.startswith(('tile.', 'entity.', 'item.', 'itemGroup.')) and
                name.lower() not in ('air', 'unknown', '空气', '未知', '未知物品', 'minecraft:air'))


class Names(object):
    def __init__(self, game, items, rules, prefs):
        self.game, self.items, self.rules, self.prefs = game, items, rules, prefs
        self.cache = {}
        self.last_tool = (None, ('', -1))

    def tr(self, key):
        words = TABLES[self.prefs['language']]
        return words.get(key) or lang.en_US.get(key, key)

    def localized(self, token):
        text = clean(self.game.GetChinese(token), 256)
        return '' if text == token else text

    def cache_name(self, address, name):
        if len(self.cache) >= 2048:
            self.cache.clear()
        self.cache[address] = name
        return name

    def entity(self, key):
        if key in self.cache:
            return self.cache[key]
        short = leaf(key) if key.startswith(MC) else key
        result = self.localized('entity.' + short + '.name')
        if key == MC + 'zombie_villager_v2':
            result = self.localized('entity.zombie_villager.name') or result
        if not result and short in ('experience_orb', 'xp_orb'):
            result = self.localized('entity.xp_orb.name') or '经验球'
        return self.cache_name(key, result or readable(key))

    def job(self, key):
        if key in ('zombie', 'witch'):
            return self.tr('villager.wawla.' + key)
        return JOBS.get(key, key) if not self.prefs['language'] else key

    def item(self, brief):
        if not brief or not brief.get('id'):
            return ''
        title = clean(brief.get('name'))
        if title:
            return title
        key, aux = utf8(brief['id']), brief.get('aux', 0)
        address = (key, aux)
        if address in self.cache:
            return self.cache[address]
        title = plain(self.items.GetItemHoverName(key, aux)).split('\n')[0].strip()
        if not usable(title):
            info = self.items.GetItemBasicInfo(key, aux) or {}
            title = plain(info.get('itemName'))
        if not usable(title):
            token = leaf(key) if key.startswith(MC) else key
            title = self.localized('tile.' + token + '.name') or self.localized('item.' + token + '.name')
        return self.cache_name(address, title or readable(key))

    def block(self, target):
        key = utf8(target['id'])
        if key in MACHINES:
            # The lit forms are internal aliases. Placement direction is not item damage.
            icon = {'id': LIT.get(key, key), 'aux': 0}
            return self.item(icon), icon
        short = leaf(key) if key.startswith(MC) else key
        icon = target.get('icon')
        if self.prefs['silverfish']:
            disguise = short[9:] if short.startswith('infested_') else ''
            if short == 'monster_egg' and 0 <= target.get('aux', 0) < 6:
                disguise = INFESTED[target.get('aux', 0)]
            if disguise in INFESTED:
                icon = {'id': MC + disguise, 'aux': 0}
                return self.item(icon), icon
        if not icon:
            alias = BLOCK_ITEMS.get(short)
            icon = {'id': MC + alias if alias else key, 'aux': 0 if alias else target.get('aux', 0)}
        name = BLOCK_LABELS.get(short) or self.item(icon)
        if short in ('fire', 'soul_fire', 'portal', 'end_portal'):
            icon = None
        return name, icon

    def tool(self, held):
        key, aux = item_id(held), item_aux(held)
        address = (key, aux)
        if address != self.last_tool[0]:
            info = self.items.GetItemBasicInfo(key, aux) if key else None
            self.last_tool = (address, tool_id(key, info or {}, self.rules))
        return self.last_tool[1]

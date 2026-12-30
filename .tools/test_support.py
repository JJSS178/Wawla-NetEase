# -*- coding: utf-8 -*-
"""Stubs for the import-time SDK symbols. Game reads use the real logic under test."""
import json
import os
import sys
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
BP = os.path.join(SRC, 'behavior_pack_wawla')
RP = os.path.join(SRC, 'resource_pack_wawla')
sys.path.insert(0, BP)


class Obj(object):
    def __init__(self, **data):
        self.__dict__.update(data)


def module(path):
    if path not in sys.modules:
        obj = types.ModuleType(path)
        sys.modules[path] = obj
        if '.' in path:
            base, key = path.rsplit('.', 1)
            setattr(module(base), key, obj)
    return sys.modules[path]


def read(*parts):
    with open(os.path.join(*parts), 'rb') as fileobj:
        return fileobj.read()


def read_json(*parts):
    return json.loads(read(*parts).decode('utf-8-sig'))


client = module('mod.client.extraClientApi')
server = module('mod.server.extraServerApi')
client.GetClientSystemCls = client.GetScreenNodeCls = server.GetServerSystemCls = lambda: object
enums = Obj(ItemPosType=Obj(CARRIED=2, OFFHAND=3, ARMOR=1, INVENTORY=0),
            ArmorSlotType=Obj(FOOT=3, LEG=2, BODY=1, HEAD=0), RayFilterType=Obj(OnlyBlocks=1),
            InventoryType=Obj(ITEMS='items'), GameType=Obj(Creative=1),
            EntityType=Obj(Mob=0x100, Animal=0x1300),
            AttrType=Obj(HEALTH=0, ARMOR=12, JUMP_STRENGTH=11, SPEED=1),
            KeyBoardType=Obj(KEY_CONTROL=17, KEY_TAB=9, KEY_F3=114, KEY_LSHIFT=16, KEY_H=72, KEY_NUMPAD0=96, KEY_NUMPAD1=97,
                             KEY_NUMPAD2=98, KEY_NUMPAD3=99, KEY_NUMPAD4=100))
client.GetMinecraftEnum = server.GetMinecraftEnum = lambda: enums

from WawlaScripts.config import preferences
from WawlaScripts.client.cards import Cards
from WawlaScripts.client.names import Names
from WawlaScripts.client.items import ItemTips
from WawlaScripts.common.rules import Rules
from WawlaScripts.common.values import MC

NAMES = {'bookshelf': '书架', 'stone': '石头', 'furnace': '熔炉', 'coal': '煤炭',
         'iron_ore': '铁矿石', 'iron_ingot': '铁锭', 'enchanted_book': '附魔书',
         'water_bucket': '水桶', 'lava_bucket': '熔岩桶', 'diamond_sword': '钻石剑',
         'apple': '苹果', 'diamond_pickaxe': '钻石镐', 'saddle': '鞍', 'wheat': '小麦'}


def nbt(data):
    return {'__type__': 8, '__value__': data}


def item(name, count=1, **more):
    result = {'newItemName': MC + name, 'count': count, 'newAuxValue': 0}
    result.update(more)
    return result


def brief(name, count=1, **more):
    result = {'id': MC + name, 'count': count, 'aux': 0}
    result.update(more)
    return result


class Case(unittest.TestCase):
    def setUp(self):
        self.p = preferences()
        self.rules = Rules(read_json(BP,'modconfigs','wawla.json'))
        self.game = Obj(GetChinese=lambda key: {'entity.cow.name':'牛','entity.wolf.name':'狼',
                        'entity.horse.name':'马','entity.tnt.name':'TNT'}.get(key,key))
        self.items = Obj(GetItemBasicInfo=lambda *args: {},
                         GetItemHoverName=lambda key,aux: NAMES.get(key.split(':')[-1], ''),
                         GetAllEnchantsInfo=lambda: [])
        self.names = Names(self.game, self.items, self.rules, self.p)
        self.cards = Cards(self.names)
        self.tips = ItemTips(self.names)

    def entity(self, name, info=None, held=None, sneak=False, ticks=0):
        data = {'id': MC + name}
        data.update(info or {})
        return self.cards.entity(data, held, sneak, ticks, 'Shift')

    def block(self, name, info=None, held=None, progress=0, ticks=0):
        data = {'id': MC + name}
        data.update(info or {})
        return self.cards.block(data, held, progress, ticks)

    def has(self, value, *fragments):
        if isinstance(value, (tuple,list)):
            value = '\n'.join(value)
        for fragment in fragments:
            self.assertIn(fragment, value)

    def lacks(self, value, *fragments):
        if isinstance(value, (tuple,list)):
            value = '\n'.join(value)
        for fragment in fragments:
            self.assertNotIn(fragment, value)

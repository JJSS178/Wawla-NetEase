# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
from WawlaScripts.common.values import MC, utf8, number, leaf, sequence
from WawlaScripts.common.bedrock_animals import FOOD

LEGACY_FOODS = {'cod': 'fish', 'raw_cod': 'fish', 'slimeball': 'slime_ball',
                'enchanted_golden_apple': 'appleEnchanted', 'mutton': 'muttonRaw',
                'cooked_mutton': 'muttonCooked', 'tropical_fish': 'clownfish',
                'hay_bale': 'hay_block'}
BUCKETS = {8: 'water_bucket', 10: 'lava_bucket', 1: 'milk_bucket'}
HORSES = frozenset(('horse', 'mule', 'donkey', 'llama', 'trader_llama', 'zombie_horse', 'skeleton_horse'))
PETS = frozenset(('cat', 'wolf', 'ocelot', 'parrot'))
VILLAGERS = frozenset(('villager', 'villager_v2', 'zombie_villager', 'zombie_villager_v2', 'witch'))
ORBS = frozenset(('xp_orb', 'experience_orb'))
FRAMES = frozenset(('frame', 'glow_frame', 'item_frame', 'glow_item_frame'))
SKULLS = frozenset(('skull', 'player_head', 'player_wall_head', 'player_skull', 'head'))
FURNACES = frozenset(('furnace', 'lit_furnace', 'smoker', 'lit_smoker', 'blast_furnace', 'lit_blast_furnace'))
LIQUIDS = frozenset(('water', 'flowing_water', 'lava', 'flowing_lava'))


class Rules(object):
    """Optional per-identifier overrides for packs without Forge capabilities."""
    def __init__(self, data):
        data = data if isinstance(data, dict) else {}
        data = dict((k,v) for k,v in data.items() if isinstance(v, dict))
        self.mods = {'minecraft': 'Minecraft'}
        self.mods.update(data.get('mods') or {})
        self.blocks = data.get('blocks') or {}
        self.tools = data.get('tools') or {}
        self.power = {MC + 'bookshelf': 1.0}
        self.power.update(data.get('enchantPower') or {})
        self.fluids = {MC + 'water_bucket': [300, 'minecraft'], MC + 'lava_bucket': [1300, 'minecraft']}
        self.fluids.update(data.get('fluids') or {})
        self.food = data.get('breeding') or {}
        self.enchants = dict((k,v) for k,v in data.get('enchantments', {}).items() if isinstance(v, dict))

    def owner(self, key):
        namespace = key.split(':', 1)[0]
        return utf8(self.mods.get(namespace)) or namespace

    def enchant_power(self, key):
        return number(self.power.get(key))

    def fluid(self, key, aux):
        if key == MC + 'bucket' and aux in BUCKETS:
            key = MC + BUCKETS[aux]
        result = sequence(self.fluids.get(key))
        if len(result) == 2 and number(result[0]) > 0:
            return int(number(result[0])), self.owner(utf8(result[1]) or key)

    def can_breed(self, entity, item, extra=()):
        if not item:
            return False
        if entity in self.food:
            return item in sequence(self.food[entity])
        if item in extra:
            return True
        if not entity.startswith(MC) or not item.startswith(MC):
            return False
        which, food = leaf(entity), leaf(item)
        return LEGACY_FOODS.get(food, food) in FOOD.get(which, ())

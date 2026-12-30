# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Build a small entity snapshot. Use gameplay attributes, not client defaults."""
from WawlaScripts.common.bedrock_animals import FOOD, PROFESSIONS
from WawlaScripts.common.rules import HORSES, VILLAGERS, PETS, ORBS, FRAMES
from WawlaScripts.common.inspection import VEHICLES
from WawlaScripts.server.storage import summarize
from WawlaScripts.common.values import (MC, leaf, compact, field, number, clean, utf8,
                                        sequence, identifier, inspected_item)

EQUIPMENT = ('mainhand', 'offhand', 'feet', 'legs', 'chest', 'head')
TIMERS = {'chicken': ('egg', 'EggLayTime', 'EggLayTimer'),
          'allay': ('duplicate', 'AllayDuplicationCooldown', 'DuplicationCooldown', 'DuplicationCooldownTicks'),
          'zombie_villager': ('convert', 'ConversionTime', 'ConversionTimeRemaining'),
          'zombie_villager_v2': ('convert', 'ConversionTime', 'ConversionTimeRemaining')}


def effects(raw):
    entries = []
    for effect in sequence(raw)[:24]:
        name = clean(field(effect, 'effectName', 'name'), 64)
        if not name:
            continue
        amp = max(0, min(255, int(number(field(effect, 'amplifier')))))
        duration = number(field(effect, 'duration_f', 'duration'), -1)
        entries.append([name, amp, -1 if duration < 0 else int(duration*20)])
    return entries


def describe_entity(out, key, tag, features):
    if 'timers' in features and key in TIMERS:
        keys = TIMERS[key]
        left = int(number(field(tag, *keys[1:])))
        if left > 0:
            out['timers'] = [keys[0], left]
    if key in VILLAGERS:
        tier = number(field(tag, 'TradeTier'), -1)
        if 0 <= tier < 5:
            out['trade'] = int(tier)+1
    if key in ('llama', 'trader_llama'):
        strength = number(field(tag, 'Strength', 'strength'))
        if 0 < strength <= 5:
            out['strength'] = int(strength)
    if key == 'painting' and 'painting' in features:
        art = clean(field(tag, 'Motive', 'Motif', 'variant'), 48)
        if art:
            out['painting'] = art
    if key == 'falling_block' and 'falling' in features:
        block = field(tag, 'FallingBlock', 'BlockState', 'Block')
        name = clean(field(block, 'name', 'Name'), 100)
        if name:
            out['falling'] = {'id': identifier(name), 'aux': 0}
    if key == 'spawner_minecart':
        spawn = clean(field(tag, 'EntityIdentifier') or field(field(tag, 'SpawnData'), 'id', 'identifier'))
        if spawn:
            out['spawn'] = identifier(spawn)


def animal_age(tag):
    # Vanilla Bedrock splits Java's signed getGrowingAge into two NBT fields.
    age = int(number(field(tag, 'Age', 'GrowingAge')))
    cooldown = int(number(field(tag, 'BreedCooldown', 'BreedingCooldown')))
    return age if age < 0 else max(0, age, cooldown)


def profession(name, variant):
    if name == 'witch':
        return 'witch'
    job = PROFESSIONS.get(str(variant))
    if name.startswith('zombie_') and job in (None, 'unskilled'):
        return 'zombie'
    return job or ''


def food_list(components):
    breed = (components or {}).get('minecraft:breedable') or {}
    items = breed.get('breed_items')
    choices = sequence(items) or ([items] if items else [])
    food = []
    for entry in choices[:48]:
        key = entry.get('item') if isinstance(entry, dict) else entry
        if key:
            food.append(identifier(clean(key, 100)))
    return food


def public_debug(nbt, result):
    # Wawla only synchronizes a small provider tag. Do not expose private player
    # data or an arbitrary mod's serialized inventory, trading or command data.
    fields = ('Age', 'BreedCooldown', 'IsBaby', 'InLove', 'IsTamed', 'Sitting',
              'Variant', 'MarkVariant', 'Fuse', 'IsFuseLit', 'experience value',
              'Color', 'IsAngry', 'OnGround', 'Saddled', 'Sheared', 'Health')
    visible = {}
    for key in fields:
        item = number(field(nbt, key), None)
        if item is not None:
            visible[key] = item
    if 'age' in result:
        visible['AnimalGrowingAge'] = result['age']
    if result.get('job') and leaf(result['id']).startswith('zombie_villager'):
        visible['WAWLAZombieType'] = result['job']
    return visible


class EntityReader(object):
    def __init__(self, factory, enums, level=None):
        self.cf = factory
        self.enums = enums
        self.level = level
        pos = enums.ItemPosType
        armor = enums.ArmorSlotType
        self.slots = ((pos.CARRIED, 0), (pos.OFFHAND, 0), (pos.ARMOR, armor.FOOT),
                      (pos.ARMOR, armor.LEG), (pos.ARMOR, armor.BODY), (pos.ARMOR, armor.HEAD))

    def gear(self, entity):
        comp = self.cf.CreateItem(entity)
        result = {}
        for slot, (position, index) in zip(EQUIPMENT, self.slots):
            stack = comp.GetEntityItem(position, index, True)
            brief = compact(stack)
            if brief:
                if 'name' not in brief and stack.get('userData'):
                    name = clean(comp.GetCustomName(stack))
                    if name:
                        brief['name'] = name
                result[slot] = brief
        return result

    def living(self, entity, options, name, out):
        attr = self.cf.CreateAttr(entity)
        kinds = self.enums.AttrType
        max_hp = attr.GetAttrMaxValue(kinds.HEALTH)
        if max_hp and max_hp > 0:
            hp = attr.GetAttrValue(kinds.HEALTH)
            if hp is not None and hp >= 0:
                out['hp'] = [hp, max_hp]
        armor = attr.GetAttrValue(kinds.ARMOR)
        if armor and armor > 0:
            out['armor'] = int(armor)
        if name in HORSES:
            for key, code in (('jump', kinds.JUMP_STRENGTH), ('speed', kinds.SPEED)):
                stat = attr.GetAttrValue(code)
                if stat is not None and stat >= 0:
                    out[key] = stat
        if options.gear:
            out['gear'] = self.gear(entity)
        if 'effects' in options.features and name != 'armor_stand':
            active = effects(self.cf.CreateEffect(entity).GetAllEffects())
            if active:
                out['effects'] = active

    def inventory_entity(self, entity, key, options):
        out = {'id':key}
        if key == MC+'item':
            if 'drops' not in options.features:
                return None
            item = inspected_item(self.cf.CreateItem(self.level).GetDroppedItem(entity, True))
            if item:
                out['drops'] = item
            return out
        if 'vehicles' in options.features:
            rights = self.cf.CreatePlayer(options.player).GetPlayerAbilities() or {}
            if rights.get('opencontainers'):
                tag = self.cf.CreateEntityDefinitions(entity).GetEntityNBTTags() or {}
                store = summarize([tag], VEHICLES[leaf(key)], options.sneak, options.item_limit)
                if store is not None:
                    out['store'] = store
        return out

    def read(self, entity, options):
        engine = self.cf.CreateEngineType(entity)
        key = utf8(engine.GetEngineTypeStr())
        if not key:
            return None
        name = leaf(key)
        if key == MC+'item' or (key.startswith(MC) and name in VEHICLES):
            return self.inventory_entity(entity, key, options)
        code = engine.GetEngineType() or 0
        living = bool(code & self.enums.EntityType.Mob) or name in ('player', 'armor_stand')
        out = {'id': key}
        title = clean(self.cf.CreateName(entity).GetName())
        if title:
            out['title'] = title
        if living:
            self.living(entity, options, name, out)
        tag = self.attributes(entity, options, out, code, living)
        if options.debug:
            out['debug'] = True
            out['typeCode'] = code
            if options.sneak:
                out['nbt'] = public_debug(tag, out)
        return out

    def attributes(self, entity, options, out, code, living):
        key = out['id']
        name = leaf(key)
        defs = self.cf.CreateEntityDefinitions(entity)
        custom = not key.startswith(MC)
        mask = self.enums.EntityType.Animal
        animal = name in FOOD or name in HORSES or code & mask == mask
        if custom and living:
            foods = food_list(self.cf.CreateEntityEvent(entity).GetComponents())
            if foods:
                animal = True
                out['food'] = foods
        tag = {}
        more = (name in VILLAGERS or name in ('tadpole', 'spawner_minecart') or
                ('timers' in options.features and name in TIMERS) or
                (name == 'painting' and 'painting' in options.features) or
                (name == 'falling_block' and 'falling' in options.features))
        if name != 'player' and (animal or name == 'tnt' or name in FRAMES or options.debug or more):
            tag = defs.GetEntityNBTTags() or {}
            if not custom:
                describe_entity(out, name, tag, options.features)
        if animal or name == 'tadpole':
            out['age'] = animal_age(tag)
        if name in PETS or name in HORSES or (custom and living):
            out['tamed'] = bool(defs.IsTamed())
            out['sitting'] = bool(defs.IsSitting())
            if 'owner' in options.features and out['tamed']:
                owner = self.cf.CreateTame(entity).GetOwnerId()
                if owner and owner != '-1':
                    display = clean(self.cf.CreateName(owner).GetName(), 40)
                    if display:
                        out['owner'] = display
        if name in ORBS:
            amount = self.cf.CreateExp(entity).GetOrbExperience()
            if amount and amount > 0:
                out['xp'] = amount
        elif name == 'tnt':
            fuse = number(field(tag, 'Fuse', 'FuseTime'), None)
            if fuse is not None:
                out['fuse'] = max(0, int(fuse))
        elif name in VILLAGERS:
            out['job'] = profession(name, defs.GetVariant() if name != 'witch' else -1)
        elif name in FRAMES:
            out['frame'] = inspected_item(field(tag, 'Item'))
        return tag

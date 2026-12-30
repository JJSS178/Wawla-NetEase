# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Read-only block snapshots. Never copy a whole block entity to the network."""
from WawlaScripts.common.blocks import block_stats, CROPS, SIGNALS, java_key
from WawlaScripts.common.rules import FURNACES, SKULLS, FRAMES
from WawlaScripts.common.inspection import (extra_key, HAS_STATES, CONTAINER_STATIONS, CAULDRONS)
from WawlaScripts.server.stations import details
from WawlaScripts.server.storage import storage, restricted
from WawlaScripts.common.values import (MC, field, value, number, compact, sequence, utf8, clean, leaf,
                                        identifier, inspected_item)

SPECIAL = ('jukebox', 'mob_spawner', 'spawner')


def furnace(tag):
    slots = {}
    for index, item in enumerate(sequence(field(tag, 'Items', 'items'))):
        slot = int(number(field(item, 'Slot', 'slot'), index))
        brief = compact(item)
        if 0 <= slot <= 2 and brief:
            slots[str(slot)] = brief
    data = {'slots': slots}
    for key, names in (('burn', ('BurnTime', 'burn_time', 'BurnTimeRemaining')),
                       ('cook', ('CookTime', 'cook_time', 'CookingTime')),
                       ('total', ('CookTimeTotal', 'CookingTotalTime'))):
        n = number(field(tag, *names))
        if n > 0:
            data[key] = int(n)
    return data


def profile_name(tag):
    for key in ('SkullOwner', 'Owner', 'Profile', 'profile', 'PlayerProfile'):
        owner = field(tag, key)
        name = owner if isinstance(owner, basestring) else field(owner, 'Name', 'name')
        if name:
            return clean(name, 40)
    return clean(field(tag, 'OwnerName', 'PlayerName', 'SkullOwnerName'), 40)


def public_states(states):
    result = {}
    for key, data in (states or {}).items():
        name, v = clean(key, 64), value(data)
        if isinstance(v, basestring):
            result[name] = clean(v)
        elif isinstance(v, (bool, int, long, float)):
            result[name] = v
        if len(result) >= 32:
            break
    return result


class BlockReader(object):
    def __init__(self, factory, level, rules):
        self.info = factory.CreateBlockInfo(level)
        self.state = factory.CreateBlockState(level)
        self.frames = factory.CreateBlockEntity(level)
        self.items = factory.CreateItem(level)
        self.rules = rules
        self.cache = {}

    def stats(self, name):
        if name not in self.cache:
            if len(self.cache) >= 2048:
                self.cache.clear()
            if name.startswith(MC) and java_key(leaf(name)):
                basic, tags = {}, ()
            else:
                basic = self.info.GetBlockBasicInfo(name) or {}
                tags = basic.get('tags') or self.info.GetBlockTags(name) or ()
            self.cache[name] = block_stats(name, basic, tags, self.rules)
        return self.cache[name]

    def read(self, dim, pos, block, options):
        name = utf8(block['name'])
        key = leaf(name) if name.startswith(MC) else name
        aux = int(number(block.get('aux', block.get('auxValue'))))
        result = {'id': name, 'aux': aux, 'stats': self.stats(name)}
        feature = extra_key(name) if options.extra else ''
        if options.states or key in CROPS or key in SIGNALS or (feature and (
                key in HAS_STATES or feature in ('tnt', 'redstone'))):
            result['states'] = public_states(self.state.GetBlockStates(pos, dim))
        private = key in FURNACES or key in CONTAINER_STATIONS or feature == 'storage'
        allowed = (not private or options.containers) and (feature != 'commands' or options.operator)
        need_tag = feature and key not in CAULDRONS and key not in ('enchanting_table', 'tnt')
        if allowed and (key in FURNACES or key in SKULLS or key in FRAMES or key in SPECIAL or
                        need_tag or options.debug):
            tag = value(self.info.GetBlockEntityData(dim, pos)) or {}
            if feature == 'storage':
                store = storage(self.info, dim, pos, key, tag, options.sneak, options.item_limit)
                if store is not None:
                    result['store'] = store
            elif private and restricted(tag):
                result['store'] = {'state': restricted(tag)}
            else:
                self.special(result, key, tag, pos, dim)
                if feature:
                    details(self, dim, pos, key, tag, result)
            if options.debug:
                result['tile'] = clean(field(tag, 'id', 'identifier'), 100)
        elif feature == 'workstations' and key == 'enchanting_table':
            details(self, dim, pos, key, {}, result)
        if options.debug:
            result['debug'] = True
        # The item form may differ from the runtime block (door, crop, wall sign, lit furnace).
        if key not in ('water', 'flowing_water', 'lava', 'flowing_lava'):
            icon = compact(self.items.GetItemInfoByBlockName(name, aux))
            if icon:
                result['icon'] = icon
        return result

    def special(self, result, key, tag, pos, dim):
        if key in FURNACES:
            result.update(furnace(tag))
            slots = result['slots']
            if '0' not in slots:
                first = compact(self.items.GetInputSlotItem(pos, dim))
                if first:
                    slots['0'] = first
            if '2' not in slots:
                last = compact(self.items.GetOutputSlotItem(pos, dim))
                if last:
                    slots['2'] = last
        elif key in FRAMES:
            raw = inspected_item(field(tag, 'Item'))
            item = inspected_item(self.frames.GetFrameItem(pos, dim))
            if item and raw and item['id'] == raw['id']:
                for extra in ('name','star','enchants'):
                    if raw.get(extra):
                        item[extra] = raw[extra]
            result['frame'] = item or raw
        elif key in SKULLS:
            result['owner'] = profile_name(tag)
        elif key == 'jukebox':
            result['record'] = compact(field(tag, 'RecordItem', 'Record'))
        elif key in ('mob_spawner', 'spawner'):
            spawn = field(tag, 'EntityIdentifier') or field(field(tag, 'SpawnData'), 'id', 'identifier')
            if spawn:
                result['spawn'] = identifier(clean(spawn))

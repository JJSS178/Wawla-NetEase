# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Read already generated vanilla container slots without opening or changing the container."""
from WawlaScripts.common.inspection import capacity
from WawlaScripts.common.values import MC, compact, field, number, sequence, value


def partner(info, dim, pos, key, tag):
    if key not in ('chest', 'trapped_chest'):
        return None
    x, y, z = pos
    px = number(field(tag, 'pairx'), None)
    pz = number(field(tag, 'pairz'), None)
    if px is None or pz is None or abs(px-x) + abs(pz-z) != 1:
        return None
    other = (int(px), y, int(pz))
    if (info.GetBlockNew(other, dim) or {}).get('name') != MC + key:
        return None
    pair = value(info.GetBlockEntityData(dim, other))
    if field(pair, 'pairx') == x and field(pair, 'pairz') == z:
        return pair


def restricted(tag):
    if any(field(tag, k) for k in ('Lock', 'lock', 'Locked', 'isLocked')):
        return 'locked'
    if field(tag, 'LootTable', 'loot_table'):
        return 'loot'


def summarize(tags, slots, expanded, limit=None):
    if limit is None:
        limit = 54 if expanded else 9
    if limit <= 0:
        return None
    stacks, lookup, used = [], {}, 0
    for tag in tags:
        state = restricted(tag)
        if state:
            return {'state': state}
        items = field(tag, 'Items', 'items', 'ChestItems')
        if not isinstance(items, (list, tuple)):
            return None
        seen = set()
        for index, raw in enumerate(sequence(items)[:slots]):
            slot = int(number(field(raw, 'Slot', 'slot'), index))
            if slot in seen or not 0 <= slot < slots:
                continue
            stack = compact(raw)
            if not stack or len(stack['id']) > 128:
                continue
            seen.add(slot)
            used += 1
            # Group only equivalent public descriptions. Never send nested tags.
            identity = (stack['id'], stack['aux'], stack.get('name'), stack.get('star'))
            if identity in lookup:
                lookup[identity]['count'] += stack['count']
            else:
                lookup[identity] = stack
                stacks.append(stack)
    return {'items': stacks[:min(54, limit)], 'types': len(stacks), 'used': used,
            'capacity': len(tags)*slots}


def storage(info, dim, pos, key, tag, expanded, limit=None):
    pair = partner(info, dim, pos, key, tag)
    tags = [tag, pair] if pair else [tag]
    return summarize(tags, capacity(key), expanded, limit)

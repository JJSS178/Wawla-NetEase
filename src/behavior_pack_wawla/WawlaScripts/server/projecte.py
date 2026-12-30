# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""A read-only projection of the loaded ProjectE 1.0.8 tile at the verified coordinates."""
from __future__ import absolute_import
from WawlaScripts.common.values import include_item


def project_snapshot(host, kind, coord):
    store = host.store
    tile = store.tiles.get(coord)
    # Never use store.tile(): it can create a machine or release drops on a mismatch.
    if tile is None or tile.kind != kind or coord in store.swapping:
        return None
    # ProjectE is optional. Reuse its active price, metadata and stack rules only
    # after its server system has registered and created this particular tile.
    from ProjectE import config
    from ProjectE.core import stacks
    if tile.type == 'furnace':
        return furnace(tile, stacks)
    if tile.type == 'condenser':
        return condenser(tile, stacks)
    if tile.type == 'collector':
        return collector(tile, stacks)
    if tile.type == 'relay':
        return relay(tile, stacks)
    if kind == 'dm_pedestal':
        item = tile.inv.items[0]
        data = {'mode': 'pedestal'}
        include_item(data, 'input', item)
        period = config.PEDESTAL_TICKS.get(stacks.short(item), 0)
        if tile.active and period:
            data['status'] = 'running'
            if period > 1:
                data.update(done=tile.age % period, total=period)
        elif not item:
            data['status'] = 'empty'
        else:
            data['status'] = 'off' if period else 'display'
        return data
    if kind == 'interdiction_torch':
        return {'mode': 'repel', 'done': tile.age % 3, 'total': 3}
    if kind == 'alchemical_chest':
        return chest(tile, stacks, config)


def meter(data, value, limit):
    # World price overrides may be larger than the network's signed integer.
    if limit > 0:
        data.update(done=str(max(0, value)), total=str(limit))


def first(tile):
    index = tile.first()
    return tile.inv.items[index] if index >= 0 else None


def output(data, tile, stacks, template=None):
    """Total the current product only. Return available space without simulating a transfer."""
    items = tile.inv.items
    if not template:
        template = next((items[i] for i in tile.outputs if items[i]), None)
    if not template:
        return 0
    wanted = stacks.name(template)
    maximum = tile.reg.maximum(template)
    space = count = 0
    selected = None
    for i in tile.outputs:
        item = items[i]
        if not item:
            space += maximum
        elif stacks.name(item) == wanted:
            selected = selected or item
            count += item['count']
            if item['count'] < maximum and stacks.same(item, template):
                space += maximum - item['count']
    if selected:
        item = include_item(data, 'output', selected)
        if item:
            item['count'] = count
    return space


def furnace(tile, stacks):
    dark = tile.kind == 'dm_furnace'
    interval = 10 if dark else 3
    current = first(tile)
    fuel = tile.inv.items[tile.aux]
    data = {'mode': 'smelt'}
    include_item(data, 'input', current)
    include_item(data, 'fuel', fuel)
    if tile.burn > 0:
        if tile.burn_total == interval and tile.burn == 1:
            data['powered'] = True
        else:
            data['burn'] = tile.burn
    if stacks.raw(fuel) in stacks.STARS:
        data['fuelStar'] = [str(stacks.power(fuel)), str(stacks.STARS[stacks.raw(fuel)])]
    key = stacks.name(current)
    recipe = tile.reg.smelting(key) if current else None
    result = tile.reg.resolve(recipe[0]) if recipe else None
    room = output(data, tile, stacks, result)
    if not result:
        data['status'] = 'invalid' if current else 'empty'
        return data
    include_item(data, 'target', result)
    # Match ProjectE.server.views.View.machine, including the red furnace's
    # one-step animation offset. The dark furnace's double yield is random.
    step = int(not dark and tile.burn > 0)
    data.update(done=min(interval, tile.progress + step), total=interval)
    amount = recipe[1]
    if not dark and (key.endswith('_ore') or key in ('minecraft:raw_iron', 'minecraft:raw_gold', 'minecraft:raw_copper')):
        amount *= 2
    if room < amount:
        data['status'] = 'full'
    elif tile.burn <= 0 and tile.emc < 2:
        from ProjectE.core.machine import burn
        if stacks.raw(fuel) in stacks.STARS:
            if stacks.power(fuel) < 2:
                data['status'] = 'noFuel'
        elif burn(tile.reg, fuel)*interval//200 <= 0:
            data['status'] = 'noFuel'
    return data


def condenser(tile, stacks):
    data = {'mode': 'condense', 'energy': str(tile.emc)}
    price = tile.reg.cost(tile.target)
    result = tile.reg.resolve(tile.target) if tile.target else None
    include_item(data, 'target', result)
    if not tile.target:
        data['status'] = 'noTarget'
        return data
    if not result or price <= 0:
        data['status'] = 'noValue'
        return data
    meter(data, tile.emc, price)
    # MK1 shares input and output cells. Skip existing products when
    # identifying feedstock. MK2 has separate output-only cells.
    room = output(data, tile, stacks, result)
    for index in tile.inputs:
        item = tile.inv.items[index]
        if item and stacks.name(item) != tile.target and tile.reg.sell(item) > 0:
            include_item(data, 'input', item)
            break
    if not room and (tile.tier or tile.emc >= price):
        data['status'] = 'full'
    return data


def energy(tile):
    return {'mode': 'energy', 'energy': str(tile.emc), 'capacity': str(tile.capacity)}


def collector(tile, stacks):
    data = energy(tile)
    data['light'] = tile.light
    current = first(tile)
    include_item(data, 'input', current)
    include_item(data, 'output', tile.inv.items[tile.outputs[0]])
    key = stacks.name(current)
    fuels = tile.reg.fuels
    if key in stacks.STARS:
        data['mode'] = 'charge'
        meter(data, stacks.power(current), stacks.STARS[key])
    elif key in fuels and key != fuels[-1]:
        data['mode'] = 'upgrade'
        target = tile.target or fuels[fuels.index(key) + 1]
        cost = tile.reg.cost(target) - tile.reg.cost(key)
        result = tile.reg.resolve(target)
        include_item(data, 'target', result)
        if target not in fuels or not result or cost < 0:
            data['status'] = 'badFuel'
        else:
            meter(data, tile.emc, cost)
            stored = tile.inv.items[tile.outputs[0]]
            if stored and (not stacks.same(stored, result) or stored['count'] >= tile.reg.maximum(result)):
                data['status'] = 'full'
            elif cost > tile.capacity:
                data['status'] = 'capacity'
            elif cost == 0:
                data['status'] = 'free'
    else:
        if tile.target:
            include_item(data, 'target', tile.reg.resolve(tile.target))
        meter(data, tile.emc, tile.capacity)
    return data


def relay(tile, stacks):
    data = energy(tile)
    source = first(tile)
    dest = tile.inv.items[tile.aux]
    include_item(data, 'input', source)
    include_item(data, 'target', dest)
    if stacks.raw(source) in stacks.STARS:
        data['drain'] = [str(stacks.power(source)), str(stacks.STARS[stacks.raw(source)])]
    if stacks.raw(dest) in stacks.STARS:
        data['mode'] = 'charge'
        meter(data, stacks.power(dest), stacks.STARS[stacks.raw(dest)])
    else:
        meter(data, tile.emc, tile.capacity)
    return data


def chest(tile, stacks, config):
    """Only active effects. Do not reveal chest contents or gem filters."""
    result = {}
    for item in tile.inv.items:
        kind = stacks.short(item)
        if kind == 'repair_talisman':
            result['repair'] = True
        elif kind in ('gem_density', 'black_hole', 'void_ring'):
            meta = stacks.info(item)
            if not meta.get('active'):
                continue
            if kind in ('black_hole', 'void_ring'):
                result['pull'] = True
            if kind != 'black_hole' and 'target' not in result:
                target = config.DENSITY[meta.get('mode', 0) % len(config.DENSITY)]
                include_item(result, 'target', tile.reg.resolve(target))
                meter(result, stacks.power(item), tile.reg.cost(target))
    if not result:
        return None
    if 'target' in result:
        result['mode'] = 'density'
    elif result.get('repair'):
        result.update(mode='repair', done=tile.age % 20, total=20)
    else:
        result.update(mode='pull', done=tile.age % 5, total=5)
    return result

# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Small public snapshots for vanilla workplaces, instruments and apiaries."""
from WawlaScripts.common.inspection import FIRES, HIVES, NOTES, COMMANDS
from WawlaScripts.common.values import MC, field, compact, number, sequence, clean, leaf, inspected_item


def block_at(info, pos, dim):
    return (info.GetBlockNew(pos, dim) or {}).get('name', '')


def enchant_power(info, dim, pos, rules):
    x, y, z = pos
    power = 0.
    # One empty column between the table and each of the eight directions.
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if not (dx or dz):
                continue
            if any(block_at(info, (x+dx, y+h, z+dz), dim) != MC+'air' for h in (0, 1)):
                continue
            offsets = [(dx*2, dz*2)]
            if dx and dz:
                offsets.extend(((dx*2, dz), (dx, dz*2)))
            for a, b in offsets:
                for h in (0, 1):
                    power += rules.enchant_power(block_at(info, (x+a, y+h, z+b), dim))
    return power


def brew(tag):
    slots = {}
    for i, raw in enumerate(sequence(field(tag, 'Items'))[:5]):
        slot = int(number(field(raw, 'Slot'), i))
        stack = compact(raw)
        if 0 <= slot < 5 and stack:
            slots[str(slot)] = stack
    return {'slots': slots, 'left': max(0, int(number(field(tag, 'CookTime', 'BrewTime')))),
            'fuel': max(0, int(number(field(tag, 'FuelAmount', 'Fuel'))))}


def details(reader, dim, pos, key, tag, result):
    states = result.get('states', {})
    if key in HIVES:
        result['honey'] = max(0, min(5, int(number(states.get('honey_level')))))
        if tag:
            result['bees'] = len(sequence(field(tag, 'Occupants', 'Bees', 'bees')))
    elif key in NOTES:
        note = number(field(tag, 'note', 'Note'), None)
        if note is not None:
            result['note'] = min(24, max(0, int(note)))
            x, y, z = pos
            result['below'] = clean(leaf(block_at(reader.info, (x,y-1,z), dim)))
            head = leaf(block_at(reader.info, (x,y+1,z), dim))
            if head.endswith(('_head', '_skull')):
                result['head'] = clean(head)
    elif key == 'chiseled_bookshelf':
        books = {}
        for i, raw in enumerate(sequence(field(tag, 'Items', 'Books'))[:6]):
            slot = int(number(field(raw, 'Slot'), i))
            stack = inspected_item(raw)
            if stack and 0 <= slot < 6:
                books[str(slot)] = stack
        if books:
            result['books'] = books
    elif key in COMMANDS:
        command = clean(field(tag, 'Command'), 41).decode('utf8', 'replace')
        if command:
            result['command'] = (command if len(command) <= 40 else command[:37]+u'...').encode('utf8')
    elif key.endswith('_sign') or key == 'sign':
        if field(tag, 'IsWaxed', 'is_waxed', 'Waxed'):
            result['waxed'] = True
    elif key.endswith('comparator') or key == 'calibrated_sculk_sensor':
        strength = number(field(tag, 'OutputSignal', 'OutputStrength', 'InputSignal'), None)
        if strength is not None:
            result['signal'] = min(15, max(0, int(strength)))
    elif key == 'enchanting_table':
        result['power'] = enchant_power(reader.info, dim, pos, reader.rules)
    elif key == 'brewing_stand' and tag:
        result['brew'] = brew(tag)
    elif key in FIRES:
        result['fire'] = []
        for i in range(1, 5):
            stack = compact(field(tag, 'Item%d' % i))
            if stack:
                result['fire'].append([stack, int(number(field(tag, 'ItemTime%d' % i)))])
    elif key == 'lectern':
        book = field(tag, 'book', 'Book')
        if book:
            result['book'] = {'name': clean(field(field(book, 'tag'), 'title', 'Title')),
                              'page': int(number(field(tag, 'page', 'Page'))) + 1,
                              'pages': int(number(field(tag, 'totalPages'),
                                           len(sequence(field(field(book, 'tag'), 'pages')))))}

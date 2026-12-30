# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Normalize engine dictionaries at the boundary. No engine imports here."""
import re

MC = 'minecraft:'
FORMAT = re.compile(ur'\xa7.')
WRAPPERS = ('__value__', '**value**')


def utf8(value):
    if isinstance(value, unicode):
        return value.encode('utf-8')
    return value if isinstance(value, str) else ''


def plain(value):
    return FORMAT.sub(u'', utf8(value).decode('utf-8', 'replace')).encode('utf-8')


def clean(value, limit=64):
    text = utf8(value).replace('\r', ' ').replace('\n', ' ').replace('\x00', '').strip()
    if len(text) <= limit:
        return text
    return text.decode('utf-8', 'replace')[:limit].encode('utf-8')


def identifier(value):
    name = utf8(value)
    if name and ':' not in name:
        return MC + name
    return name


def leaf(name):
    return name.split(':', 1)[-1]


def value(raw):
    if isinstance(raw, dict):
        for key in WRAPPERS:
            if key in raw:
                return raw[key]
    return raw


def field(tag, *names):
    source = value(tag)
    if isinstance(source, dict):
        for name in names:
            if name in source:
                return value(source[name])
    return None


def number(raw, default=0):
    n = value(raw)
    if isinstance(n, (int, long, float)) and -1.e30 < n < 1.e30:
        return n
    if isinstance(n, basestring) and len(n) < 16 and n.lstrip('-').isdigit() and n.count('-') <= 1:
        return int(n)
    return default


def sequence(raw):
    items = value(raw)
    return items if isinstance(items, (list, tuple)) else ()


def item_id(stack):
    info = value(stack)
    if not isinstance(info, dict):
        return ''
    key = identifier(field(info, 'newItemName') or field(info, 'itemName') or field(info, 'Name', 'id'))
    if key in ('minecraft:air', 'minecraft:', 'minecraft:unknown') or number(field(info, 'count', 'Count'), 1) < 1:
        return ''
    return key


def item_aux(stack):
    return int(number(field(stack, 'newAuxValue', 'auxValue', 'Damage', 'aux')))


def custom_name(stack):
    name = field(stack, 'customName', 'CustomName', 'name')
    if not name:
        data = field(stack, 'userData', 'tag')
        name = field(field(data, 'display'), 'Name')
    return clean(name)


def enchanted(stack):
    if any(field(stack, key) for key in ('isEnchanted', 'enchantData', 'modEnchantData', 'ench')):
        return True
    return bool(field(field(stack, 'tag', 'userData'), 'ench', 'StoredEnchantments'))


def compact(stack):
    """Do not forward lore, arbitrary NBT, inventories, or account data."""
    key = item_id(stack)
    if not key:
        return None
    brief = {'id': key, 'aux': item_aux(stack),
             'count': int(number(field(stack, 'count', 'Count'), 1))}
    name = custom_name(stack)
    if name:
        brief['name'] = name
    if enchanted(stack):
        brief['star'] = True
    return brief


def inspected_item(stack):
    """Public enchantment names and levels for a focused item, without arbitrary item tags."""
    brief = compact(stack)
    if not brief:
        return None
    tag = field(stack, 'userData', 'tag')
    pairs = []
    for group in (field(stack, 'enchantData'), field(stack, 'modEnchantData'),
                  field(tag, 'ench'), field(tag, 'StoredEnchantments'), field(stack, 'ench')):
        for raw in sequence(group)[:12]:
            row = value(raw)
            if isinstance(row, (tuple, list)) and len(row) >= 2:
                key, level = value(row[0]), number(row[1])
            else:
                key = field(row, 'id', 'identifier', 'modEnchant', 'type')
                level = number(field(row, 'lvl', 'level'))
            if type(key) not in (int, long):
                key = clean(key, 64)
                if not key:
                    continue
            pair = [key, int(min(255, level))]
            if level > 0 and pair not in pairs and len(pairs)<12:
                pairs.append(pair)
    if pairs:
        brief.update(enchants=pairs, star=True)
    return brief


def include_item(data, name, stack):
    """Copy the public representation of a nonempty slot, never the stack itself."""
    item = compact(stack)
    if item:
        data[name] = item
    return item


def ticks_text(ticks):
    seconds = max(0, int(ticks)) // 20
    return '%d:%02d' % (seconds // 60, seconds % 60)


def decimal(n):
    # Java's Float.toString always includes a decimal point for whole values.
    if abs(n) >= 10000000:
        mantissa, exp = ('%.6E' % n).split('E')
        return decimal(float(mantissa)) + 'E' + str(int(exp))
    digits = ('%.5f' % n).rstrip('0')
    return digits + '0' if digits.endswith('.') else digits

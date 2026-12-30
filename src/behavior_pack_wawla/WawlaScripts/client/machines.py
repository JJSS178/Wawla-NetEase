# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Render a bounded, localized view of a server-confirmed job using Wawla's furnace row."""
from WawlaScripts.common.values import ticks_text

LABELS = {
    'collect': '收集进度', 'compress': '压缩进度', 'smelt': '烧炼进度', 'energy': '储能进度',
    'upgrade': '燃料升级', 'charge': '充能进度', 'condense': '凝聚进度', 'density': '压缩进度',
    'pedestal': '触发周期', 'repair': '修复周期', 'pull': '吸取周期', 'repel': '驱离周期',
}
STATUS = {
    'full': '输出已满', 'blocked': '请取出原有产物', 'invalid': '材料不适用', 'refill': '等待补料',
    'mismatch': '材料与当前任务不符', 'empty': '等待放入材料', 'noTarget': '尚未设置目标',
    'noValue': '目标不可转化', 'badFuel': '请更换目标燃料', 'capacity': '所需能量超过容量',
    'free': '无需额外 EMC', 'noFuel': '等待燃料或 EMC', 'running': '运行中',
    'display': '仅展示', 'off': '未激活',
}
ARROWS = frozenset(('collect', 'compress', 'condense', 'smelt', 'upgrade', 'density', 'table'))


def amount(value):
    return '{:,}'.format(long(value))


def ratio(value, maximum):
    """Tenths of one percent. Keep even 64-bit EMC prices in integer arithmetic."""
    current, goal = long(value), long(maximum)
    if goal <= 0:
        return None
    if current >= goal:
        return 1000
    # A large EMC target can be one unit short. Reserve a complete bar for
    # real completion even when the nearest tenth would round up to 100%.
    return min(999, max(0, (current*1000 + goal//2)//goal))


def percent(tenths, decimal=False):
    if decimal or tenths % 10:
        return '%d.%d%%' % (tenths // 10, tenths % 10)
    return '%d%%' % (tenths // 10)


def quantity(label, stack, names):
    return '%s: %s × %s' % (label, names.item(stack), amount(stack['count']))


def charge(label, values):
    return '%s: %s / %s EMC' % (label, amount(values[0]), amount(values[1]))


def show_machine(out, data, names, elapsed, sneak=False):
    mode = data['mode']
    prefs = names.prefs
    smelting = mode == 'smelt'
    incoming = data.get('input') if not smelting or prefs['furnace.input'] else None
    fuel = data.get('fuel') if prefs['furnace.fuel'] else None
    output = data.get('output') if not smelting or prefs['furnace.output'] else None
    target = data.get('target') if not smelting or prefs['furnace.output'] else None
    preview = target and (not output or (target['id'], target.get('aux')) != (output['id'], output.get('aux')))
    level = ratio(data.get('done', 0), data.get('total', 0))
    progress_lines(out.lines, data, names, level, elapsed)
    show_power = prefs['energystorage'] and (sneak or not prefs['energy_detail'])
    if show_power:
        energy_lines(out.lines, data)
    item_lines(out.lines, data, names, (incoming, fuel), elapsed)
    if preview:
        caption = '产物' if mode in ('collect', 'smelt') else ('充能物品' if mode == 'charge' else '目标')
        out.lines.append(caption + ': ' + names.item(target))
    if output:
        line = quantity('可合成' if mode == 'table' else '输出', output, names)
        if mode == 'collect':
            line += ' / %d' % data['limit']
        out.lines.append(line)
    if prefs['furnacedisplay']:
        destination = target if preview else output
        if mode == 'table' and output:
            level = 1000
        if mode in ARROWS and (incoming or fuel or destination):
            # A partial job retains its ingredient even after running out of supplies.
            source = incoming or (data.get('ingredient') if mode == 'compress' else None)
            out.furnace = ([source, fuel, destination], int(28*(level or 0)//1000))
        elif level is not None and (mode != 'energy' or show_power):
            out.meter = int(level)
            if mode in ('energy', 'charge', 'density'):
                out.meter_kind = 'energy'


def progress_lines(lines, data, names, level, elapsed):
    mode = data['mode']
    status = data.get('status')
    if level is not None:
        label = LABELS[mode]
        pct = percent(level, mode == 'collect')
        if mode == 'compress':
            pct = '%d / %d（%s）' % (data['done'], data['total'], pct)
        lines.append('%s: §b%s' % (label, pct))
    if status in STATUS:
        text = STATUS[status]
        if status == 'empty' and mode == 'pedestal':
            text = '未放置物品'
        if status in ('refill', 'mismatch') and data.get('ingredient'):
            text += ' · ' + names.item(data['ingredient'])
        color = '§a' if status == 'running' else ('§c' if status in ('full','blocked','invalid','mismatch') else '§e')
        lines.append(color + text)
    if mode == 'collect' and 'remaining' in data:
        remaining = max(0, data['remaining'] - elapsed)
        lines.append('下次产出: ' + ticks_text(remaining + 19))
    if mode == 'table':
        lines.append('材料格: %d / %d' % (data['used'], data['cells']))


def energy_lines(lines, data):
    mode = data['mode']
    done, total = data.get('done'), data.get('total')
    if mode == 'condense':
        if total:
            lines.append(charge('凝聚所需', (min(long(done), long(total)), total)))
        else:
            lines.append('储能: %s EMC' % amount(data['energy']))
    elif 'capacity' in data:
        lines.append(charge('储能', (data['energy'], data['capacity'])))
    if mode == 'upgrade' and total:
        lines.append('升级所需: %s EMC' % amount(total))
    elif mode in ('charge', 'density') and total:
        lines.append(charge('充能' if mode == 'charge' else '压缩储能', (done, total)))
    if 'drain' in data:
        lines.append(charge('输入星余量', data['drain']))
    if 'light' in data:
        lines.append('光照: %d / 15' % data['light'])
    if data.get('repair') and mode != 'repair':
        lines.append('修复护符已生效')
    if data.get('pull') and mode != 'pull':
        lines.append('自动吸取已开启')


def item_lines(lines, data, names, slots, elapsed):
    mode = data['mode']
    incoming, fuel = slots
    if incoming:
        if mode == 'pedestal':
            lines.append('物品: ' + names.item(incoming))
        elif mode == 'charge' and 'light' in data:
            lines.append('充能物品: ' + names.item(incoming))
        else:
            lines.append(quantity('输入', incoming, names))
    if fuel:
        lines.append(quantity('燃料', fuel, names))
        if data.get('fuelStar'):
            lines.append(charge('燃料星余量', data['fuelStar']))
    if mode == 'smelt' and names.prefs['furnace.burntime']:
        if data.get('powered'):
            lines.append('供能: EMC')
        elif data.get('burn', 0) > elapsed:
            lines.append('剩余燃烧时间: ' + ticks_text(data['burn'] - elapsed + 19))

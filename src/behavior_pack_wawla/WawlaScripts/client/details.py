# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Display-only views of the public server snapshots. No game data is changed here."""
from WawlaScripts.common.inspection import CAULDRONS, HIVES, NOTES, FIRES
from WawlaScripts.common.values import MC, clean, leaf, number, ticks_text, utf8
from WawlaScripts.client.machines import ratio, amount, percent
from WawlaScripts.client.items import ENCHANTS, CN, token

PITCH = ('F♯/G♭', 'G', 'G♯/A♭', 'A', 'A♯/B♭', 'B', 'C', 'C♯/D♭', 'D', 'D♯/E♭', 'E', 'F')
INSTRUMENTS = {
    'gold_block': '铃铛', 'clay': '长笛', 'packed_ice': '管钟', 'bone_block': '木琴',
    'iron_block': '铁木琴', 'soul_sand': '牛铃', 'pumpkin': '迪吉里杜管', 'carved_pumpkin': '迪吉里杜管',
    'emerald_block': '方波', 'hay_block': '班卓琴', 'hay_bale': '班卓琴', 'glowstone': '电钢琴',
    'zombie_head': '僵尸', 'skeleton_skull': '骷髅', 'creeper_head': '苦力怕',
    'dragon_head': '末影龙', 'piglin_head': '猪灵', 'wither_skeleton_skull': '凋灵骷髅',
}
EFFECTS = {
    'speed': '速度', 'slowness': '缓慢', 'haste': '急迫', 'mining_fatigue': '挖掘疲劳',
    'strength': '力量', 'instant_health': '瞬间治疗', 'instant_damage': '瞬间伤害', 'jump_boost': '跳跃提升',
    'nausea': '反胃', 'regeneration': '生命恢复', 'resistance': '抗性提升', 'fire_resistance': '防火',
    'water_breathing': '水下呼吸', 'invisibility': '隐身', 'blindness': '失明', 'night_vision': '夜视',
    'hunger': '饥饿', 'weakness': '虚弱', 'poison': '中毒', 'wither': '凋零', 'health_boost': '生命提升',
    'absorption': '伤害吸收', 'saturation': '饱和', 'levitation': '飘浮', 'fatal_poison': '致命中毒',
    'conduit_power': '潮涌能量', 'slow_falling': '缓降', 'bad_omen': '不祥之兆', 'darkness': '黑暗',
    'village_hero': '村庄英雄', 'hero_of_the_village': '村庄英雄', 'trial_omen': '试炼之兆',
    'raid_omen': '袭击之兆', 'wind_charged': '蓄风', 'weaving': '盘丝', 'oozing': '渗浆', 'infested': '虫蚀',
}
BAD = frozenset(('slowness', 'mining_fatigue', 'instant_damage', 'nausea', 'blindness', 'hunger', 'weakness',
                 'poison', 'wither', 'levitation', 'fatal_poison', 'bad_omen', 'darkness', 'raid_omen'))
ROMAN = ('', ' II', ' III', ' IV', ' V', ' VI', ' VII', ' VIII', ' IX', ' X')
TIMER_NAMES = {'egg': '产卵冷却', 'duplicate': '复制冷却', 'convert': '转化时间'}
TRADES = ('', '新手', '学徒', '老手', '专家', '大师')
FLUIDS = {'water': '水', 'lava': '熔岩', 'powder_snow': '细雪', 'potion': '药水'}
ENCHANT_NAMES = dict(zip(ENCHANTS,CN))


def enchant_lines(out, stack, names):
    if not names.prefs['focus_enchants']:
        return
    entries = stack.get('enchants')
    if not entries and stack.get('star'):
        out.lines.append('§d已附魔')
    for key, level in entries or ():
        identifier = token(key)
        if not identifier:
            continue
        rule = names.rules.enchants.get(identifier) or {}
        title = ENCHANT_NAMES.get(identifier) or clean(rule.get('name')) or identifier
        suffix = ' I' if level == 1 else (ROMAN[level-1] if 1 < level <= 10 else ' %d'%level)
        out.lines.append(('§c' if identifier.endswith('_curse') else '§7')+title+suffix)


def instrument(base):
    if base in INSTRUMENTS:
        return INSTRUMENTS[base]
    if base in ('sand', 'red_sand', 'gravel', 'concrete_powder') or base.endswith('_concrete_powder'):
        return '小军鼓'
    if base.endswith(('glass', 'glass_pane')) or base == 'sea_lantern':
        return '击鼓沿'
    if base == 'wool' or base.endswith('_wool'):
        return '吉他'
    if base.startswith(('log', 'planks')) or base.endswith(('_planks', '_log', '_wood', '_stem', '_hyphae')):
        return '贝斯'
    if (base.endswith(('stone', 'bricks', 'brick', '_concrete', '_terracotta', '_ore')) or
            base in ('deepslate', 'granite', 'diorite', 'andesite', 'netherrack', 'obsidian', 'basalt', 'tuff')):
        return '底鼓'
    return '竖琴'


def meter(out, prefs, part, total, kind='meter'):
    if prefs['meters'] and total > 0:
        out.meter = ratio(part, total)
        out.meter_kind = kind


def inventory(out, names, store, sneak):
    state = store.get('state')
    if state:
        out.lines.append('§c容器已上锁' if state == 'locked' else '§e物品尚未生成')
        return
    p = names.prefs
    limit = p['expanded' if sneak else 'preview']
    if not limit:
        return
    stacks = store.get('items', [])[:limit]
    total = store.get('types', len(stacks))
    if total == 0:
        out.lines.append('§7空')
    elif total <= p['named_limit']:
        for stack in stacks:
            out.named.append((stack, '§f%d §7× %s' % (stack['count'], names.item(stack))))
    else:
        out.stacks = stacks
    if total > len(stacks):
        hint = '  §e潜行展开' if not sneak and p['expanded'] > len(stacks) else ''
        out.lines.append('§7还有 %d 种物品' % (total-len(stacks)) + hint)
    elif sneak and 'capacity' in store:
        out.lines.append('已用格数: §f%d / %d' % (store['used'], store['capacity']))


def public_details(out, names, fields, sneak):
    p = names.prefs
    if p['storage'] and fields.get('store'):
        inventory(out, names, fields['store'], sneak)
    for key, switch, kind in (('progress','customprogress','meter'), ('energy','energystorage','energy'),
                              ('fluid','fluidstorage','water')):
        raw = fields.get(key)
        if not raw or not p[switch] or (not sneak and p.get(key+'_detail')):
            continue
        part = ratio(raw['value'],raw['max'])
        if part is None:
            continue
        if key == 'progress':
            value = percent(part)
        else:
            value = '%s / %s %s' % (amount(raw['value']), amount(raw['max']), utf8(raw['unit']))
        text = utf8(raw['label']) + ': §f' + value
        if p['meters']:
            out.gauges.append((kind,text,part))
        else:
            out.lines.append(text)


def focus_book(target, states):
    if not target or not target.hit or target.face not in (2, 3, 4, 5):
        return None
    # Direction 0, 1, 2, 3 corresponds to south, west, north, east.
    facing = (3, 4, 2, 5)[int(number(states.get('direction'))) % 4]
    if facing != target.face:
        return None
    x, y, z = (a-b for a,b in zip(target.hit, target.address))
    across = {2: 1-x, 3: x, 4: z, 5: 1-z}[facing]
    return str((0 if y >= .5 else 3) + (0 if across < .375 else 1 if across < .6875 else 2))


def workstation(out, data, key, names, elapsed, sneak, target):
    p = names.prefs
    states = data.get('states', {})
    if key == 'enchanting_table' and 'power' in data:
        power = data['power']
        out.lines.append('附魔能力: %s%g / 15' % ('§a' if power >= 15 else '§f', power))
        meter(out, p, power, 15, 'magic')
    elif key == 'brewing_stand' and 'brew' in data:
        brew = data['brew']
        left = max(0, brew['left']-elapsed)
        out.named.append(({'id': MC+'blaze_powder'}, '燃料: §f%d' % brew['fuel']))
        if left:
            out.named.append(({'id': MC+'clock'}, '剩余: §f%d 秒' % ((left+19)//20)))
            meter(out, p, 400-left, 400, 'magic')
        if p['storage']:
            out.stacks = [v for _, v in sorted(brew['slots'].items())]
    elif key in FIRES:
        unlit = states.get('extinguished')
        if unlit:
            out.lines.append('§7已熄灭')
        for stack, cooked in data.get('fire', ()):
            remaining = max(0, 600-cooked-(0 if unlit else elapsed))
            out.named.append((stack, '%s  §f%d 秒' % (names.item(stack), (remaining+19)//20)))
    elif key == 'lectern' and data.get('book'):
        book = data['book']
        out.named.append(({'id': MC+'written_book'}, '《%s》' % (clean(book['name']) or '书与笔')))
        if book['pages'] > 0:
            out.lines.append('页码: §f%d / %d' % (max(1, book['page']), book['pages']))
    elif key == 'chiseled_bookshelf':
        books = data.get('books', {})
        book = books.get(focus_book(target, states))
        if book and not sneak:
            if p['showitem']:
                out.icon = book
            out.lines.append(names.item(book))
            enchant_lines(out, book, names)
        else:
            out.stacks = [v for _, v in sorted(books.items())]
            out.lines.append('藏书: §f%d / 6' % (len(books) if books else states.get('books_stored', 0)))


def block_details(out, data, key, names, elapsed, sneak, target):
    p = names.prefs
    states = data.get('states', {})
    if data.get('store') and p['storage']:
        inventory(out, names, data['store'], sneak)
    if p['redstone']:
        if key == 'hopper' and states.get('toggle_bit'):
            out.lines.insert(0, '§c漏斗已关闭')
        if 'signal' in data:
            label = '输入信号' if key == 'calibrated_sculk_sensor' else '红石强度'
            out.lines.append('%s: §f%d' % (label, data['signal']))
    if key in HIVES and p['bees'] and 'honey' in data:
        full = data['honey'] >= 5
        out.lines.append('储蜜量: %s%d / 5' % ('§a' if full else '§f', data['honey']))
        if 'bees' in data:
            out.lines.append('蜜蜂数量: %s%d' % ('§a' if data['bees'] >= 3 else '§f', data['bees']))
        meter(out, p, data['honey'], 5, 'honey')
    if key in NOTES and p['note'] and 'note' in data:
        pitch = data['note']
        if data.get('head') in INSTRUMENTS:
            out.lines.append(INSTRUMENTS[data['head']])
        else:
            tone = ('§f', '§e', '§6')[pitch//12]
            out.lines.append('%s  %s%s §7(%d)' % (instrument(utf8(data.get('below'))), tone,
                                                PITCH[pitch % 12], pitch))
    if p['workstations'] and not data.get('store'):
        workstation(out, data, key, names, elapsed, sneak, target)
    if p['fluidstorage'] and key in CAULDRONS and 'fill_level' in states:
        level = min(6, max(0, int(number(states.get('fill_level')))))
        fluid = utf8(states.get('cauldron_liquid')) or key.replace('_cauldron', '')
        out.lines.append('%s  §f%d / 6' % (FLUIDS.get(fluid, '液体'), level) if level else '空')
        meter(out, p, level, 6, 'honey' if fluid == 'lava' else 'water')
    if p['waxed'] and data.get('waxed'):
        out.badge = {'id': MC+'honeycomb'} if out.icon else None
        out.lines.append('§6已上蜡')
    if p['commands'] and data.get('command'):
        out.lines.append('§7> §f'+clean(data['command'], 40))
    if p['tnt'] and key == 'tnt' and (states.get('explode_bit') or states.get('unstable')):
        out.lines.append('§c不稳定 · 破坏时会爆炸')


def horse_stats(out, data, prefs, sneak):
    if 'strength' in data:
        out.lines.append('力量: §f%d' % data['strength'] + (' / 5' if sneak else ''))
        return
    if 'jump' in data and prefs['horses.jump']:
        # Convert the movement attribute to the equivalent jump height in blocks.
        strength = data['jump']
        high = max(0., ((3.689714-.1817585*strength)*strength+2.128599)*strength-.34393)
        out.lines.append('跳跃高度: §f%.2f%s 格' % (high, ' / 5.29' if sneak else ''))
    if 'speed' in data and prefs['horses.speed']:
        out.lines.append('速度: §f%.2f%s 格/秒' % (data['speed']*42.16, ' / 14.23' if sneak else ''))


def effect_lines(out, names, effects, elapsed):
    for identifier, amp, ticks in effects:
        if ticks >= 0 and ticks <= elapsed:
            continue
        key = leaf(utf8(identifier))
        name = EFFECTS.get(key) or names.localized('effect.'+key) or key.replace('_', ' ')
        suffix = ROMAN[amp] if 0 <= amp < len(ROMAN) else ' %d' % (amp+1)
        time = '∞' if ticks < 0 else ticks_text(ticks-elapsed+19)
        out.lines.append('%s%s%s §7(%s)' % ('§c' if key in BAD else '§a', name, suffix, time))


def entity_details(out, data, names, elapsed, sneak):
    p = names.prefs
    if p['vehicles'] and data.get('store'):
        inventory(out, names, data['store'], sneak)
    if p['owner'] and data.get('owner'):
        out.lines.append('主人: §f' + clean(data['owner']))
    if p['effects'] and data.get('effects'):
        effect_lines(out, names, data['effects'], elapsed)
    if p['timers'] and data.get('timers'):
        key, left = data['timers']
        if key in TIMER_NAMES and left > elapsed:
            out.lines.append('%s: §f%s' % (TIMER_NAMES[key], ticks_text(left-elapsed+19)))
    if p['painting'] and data.get('painting'):
        token = leaf(clean(data['painting'])).lower()
        title = names.localized('painting.minecraft.'+token+'.title') or clean(data['painting'])
        author = names.localized('painting.minecraft.'+token+'.author')
        out.lines.append('§e' + title)
        if author:
            out.lines.append(author)
    if p['special'] and data.get('spawn'):
        out.title += '（%s）' % names.entity(data['spawn'])

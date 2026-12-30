# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Build a target card with a title, compact visuals, details and source footer."""
from WawlaScripts.common.blocks import CROPS, SIGNALS, harvest, harvest_hint
from WawlaScripts.common.rules import FURNACES, FRAMES, SKULLS
from WawlaScripts.common.values import MC, leaf, utf8, number, ticks_text, decimal, item_id
from WawlaScripts.client.chinese import state_line, tile_description
from WawlaScripts.common.machines import enabled
from WawlaScripts.client.machines import show_machine
from WawlaScripts.client.details import (block_details, entity_details, horse_stats, TRADES, meter,
                                          public_details, enchant_lines)

SLOTS = ('mainhand', 'offhand', 'feet', 'legs', 'chest', 'head')


def horse_stat(label, value, reference, zh=False):
    # en_US has a Java format specifier, zh_CN ships just a label.
    label = label.split('%', 1)[0].rstrip(' :')
    stat = int(value * 10000. + .5) / 10000.
    relative = int(value / reference * 10 + .5) / 10.
    fmt = '%s: %s（玩家的 %.1f 倍）' if zh else '%s: %s (%.1fX)'
    return fmt % (label, decimal(stat), relative)


def lines_for_states(states, zh=False):
    for key, v in sorted(states.items()):
        yield state_line(key, v, zh)


def signal(key, states, aux):
    if key == 'lever':
        return '状态: ' + ('开' if states.get('open_bit', aux & 8) else '关')
    if key.endswith('repeater'):
        return '延迟: %d 红石刻' % (int(states.get('repeater_delay', (aux >> 2) & 3)) + 1)
    if key.endswith('comparator'):
        return '模式: ' + ('减法' if states.get('output_subtract_bit', aux & 4) else '比较')
    return '红石强度: %d' % states.get('redstone_signal', aux & 15)


def growth_stage(key, states, aux):
    if key in ('cocoa', 'nether_wart', 'sweet_berry_bush'):
        age = states.get('age', aux >> 2 if key == 'cocoa' else aux)
    else:
        age = states.get('growth', aux)
    return min(CROPS[key], max(0, number(age)))


def growth(key, states, aux):
    pct = int(100. * growth_stage(key, states, aux) / CROPS[key]+.5)
    return '生长进度: ' + ('§a已成熟' if pct >= 100 else '§f%d%%' % pct)


class Card(object):
    def __init__(self, title, source):
        self.title = '§f' + title
        self.source = ('§9§o' + source) if source else ''
        self.icon = None
        self.badge = None
        self.tool = None
        self.tool_ok = None
        self.tool_line = False
        self.breaking = 0
        self.break_text = ''
        self.can_drop = True
        self.heart_columns = 10
        self.item_columns = 9
        self.hearts = ()
        self.armor = ()
        self.stacks = []
        self.named = []
        self.gauges = []
        self.furnace = None
        self.meter = None
        self.meter_kind = 'meter'
        self.lines = []

    def signature(self):
        return (self.title, self.source, self.icon, self.badge, self.tool, self.tool_ok, self.tool_line,
                self.breaking, self.can_drop, self.hearts, self.armor, self.stacks, self.named,
                self.furnace, self.meter, self.meter_kind, self.gauges, self.lines,
                self.heart_columns, self.item_columns)

    def simplify(self):
        self.named = []
        self.gauges = []
        self.stacks = []
        self.furnace = self.meter = None
        self.hearts = self.armor = ()
        self.lines = [self.break_text] if self.break_text else []

    def health(self, hp, maximum, fractions=False, limit=40):
        if maximum > limit or fractions:
            fmt = '生命值: %.1f / %.1f' if fractions else '生命值: %.0f / %.0f'
            self.lines.append(fmt % (hp, maximum))
        elif maximum > 0:
            self.hearts = tuple(2 if hp >= i+2 else 1 if hp > i else 0
                                for i in xrange(0, int(maximum + .9999), 2))


class Cards(object):
    def __init__(self, names):
        self.names = names
        self.p = names.prefs
        self.tr = names.tr
        self.rules = names.rules

    def new(self, title, key):
        card = Card(title, self.rules.owner(key) if self.p['modname'] else '')
        card.heart_columns = self.p['heart_columns']
        card.item_columns = self.p['item_columns']
        return card

    def block(self, data, held, progress, elapsed, sneak=False, target=None):
        key = data['id']
        short = leaf(key) if key.startswith(MC) else key
        name, icon = self.names.block(data)
        out = self.new(name, key)
        if self.p['showitem'] and short not in FRAMES:
            out.icon = icon
        aux = data.get('aux', 0)
        if self.p['metadata']:
            out.lines.append('§7[%s@%d]' % (key, aux))
        if 'states' in data:
            self.states(out, short, data['states'], aux)
        if self.p['breakprogress'] and progress > 0:
            out.breaking = min(100, int(progress))
            if self.p['breakprogress.percent']:
                out.break_text = self.tr('generic.progression') + ': %d%%' % out.breaking
                out.lines.append(out.break_text)
        info = data.get('stats', {})
        for preference, field, text in (('hardness', 'hardness', 'generic.hardness'),
                                        ('blastres', 'blast', 'generic.blastresist')):
            if self.p[preference] and field in info:
                out.lines.append(self.tr(text) + ': ' + decimal(info[field]))
        power = self.rules.enchant_power(key)
        if self.p['enchpower'] and power > 0:
            out.lines.append(self.tr('generic.enchpower') + ': ' + decimal(power))
        if info:
            self.tools(out, info, held, data.get('creative'), sneak)
        if data.get('machine') and enabled(key, self.p):
            show_machine(out, data['machine'], self.names, elapsed, sneak)
        elif short in FURNACES and self.p['furnace'] and 'slots' in data:
            self.furnace(out, data, elapsed, sneak)
        elif short in SKULLS and self.p['skulls'] and data.get('owner'):
            out.lines.append(self.tr('name') + ': ' + utf8(data['owner']))
        elif short in FRAMES:
            self.frame(out, data)
        elif self.p['special'] and 'record' in data:
            if data['record']:
                out.named.append((data['record'], '正在播放: ' + self.names.item(data['record'])))
            else:
                out.lines.append('空')
        elif self.p['special'] and data.get('spawn'):
            out.title += '（%s）' % self.names.entity(data['spawn'])
        block_details(out, data, short, self.names, elapsed, sneak, target)
        if data.get('public'):
            public_details(out, self.names, data['public'], sneak)
        if self.p['debugTiles'] and self.p['advanced'] and data.get('debug'):
            zh = not self.p['language']
            out.lines.extend(('类型: 方块' if zh else 'Class: Block', 'ID: ' + key))
            if data.get('tile'):
                tile = utf8(data['tile'])
                if zh:
                    out.lines.extend(('附加类型: 方块实体', '方块实体 ID: ' + tile_description(tile)))
                else:
                    out.lines.extend(('Tile Class: BlockEntity', 'Tile ID: ' + tile))
        return out

    def tools(self, out, info, held, creative, sneak):
        if creative and not self.p['toolcreative']:
            return
        if info.get('hardness', 0) < 0:
            if self.p['unbreakable']:
                out.lines.append('§c无法破坏')
            return
        tool = self.names.tool(held)
        icon, out.can_drop, check = harvest_hint(info, tool)
        if icon and self.p['toolicons'] and (self.p['effective'] or info.get('required', True)):
            out.tool = {'id': icon}
            out.tool_ok = check
            out.tool_line = self.p['toolline']
        if self.p['harvestable'] and (sneak or self.p['verbose'] or not self.p['toolicons']):
            out.lines.extend(harvest(info, tool, self.p, self.tr))

    def states(self, out, key, states, aux):
        if self.p['showstates']:
            out.lines.extend(lines_for_states(states, not self.p['language']))
        if self.p['showcrop'] and key in CROPS:
            out.lines.append(growth(key, states, aux))
            meter(out, self.p, growth_stage(key, states, aux), CROPS[key], 'crop')
        if self.p['redstone'] and key in SIGNALS:
            out.lines.append(signal(key, states, aux))

    def furnace(self, out, data, elapsed, sneak):
        slots = []
        verbose = sneak or self.p['verbose'] or not self.p['furnacedisplay']
        for i, kind in enumerate(('input', 'fuel', 'output')):
            item = data['slots'].get(str(i)) if self.p['furnace.' + kind] else None
            slots.append(item)
            if item and verbose:
                out.lines.append('%s: %s * %d' % (self.tr('vanilla.' + kind),
                                                  self.names.item(item), item['count']))
        remaining = data.get('burn', 0) - elapsed
        if self.p['furnace.burntime'] and remaining > 0 and verbose:
            out.lines.append(self.tr('vanilla.burntime') + ': ' + ticks_text(remaining))
        if self.p['furnacedisplay'] and any(slots):
            total = data.get('total') or (200 if leaf(data['id']) in ('furnace', 'lit_furnace') else 100)
            done = float(data.get('cook', 0)) / total
            out.furnace = (slots, max(0, min(28, int(28 * done))))

    def frame(self, out, data):
        if data.get('frame') and self.p['itemframes']:
            out.lines.append(self.tr('item') + ': ' + self.names.item(data['frame']))
            enchant_lines(out, data['frame'], self.names)
            if self.p['showitem']:
                out.icon = data['frame']

    def entity(self, data, held, sneak, elapsed, sneak_key):
        key = data['id']
        stand = key == MC+'armor_stand'
        displayed = data.get('drops') if self.p['drops'] else None
        if not displayed and self.p['falling']:
            displayed = data.get('falling')
        if displayed:
            out = self.new(self.names.item(displayed), displayed['id'])
            if displayed.get('count', 1) > 1:
                out.title += ' §7× %d' % displayed['count']
            if self.p['showitem']:
                out.icon = displayed
            enchant_lines(out, displayed, self.names)
            if self.p['metadata']:
                out.lines.append('§7' + displayed['id'])
            return out
        out = self.new(utf8(data.get('title')) or self.names.entity(key), key)
        if self.p['metadata']:
            out.lines.append('§7' + key)
        if self.p['showhp'] and data.get('hp') and not stand:
            out.health(data['hp'][0], data['hp'][1], self.p['fractions'], self.p['heart_limit'])
        if self.p['armor'] and data.get('armor'):
            amount = int(data['armor'])
            if self.p['statusicons'] and 0 < amount <= self.p['armor_limit']:
                out.armor = (2,)*(amount//2) + ((1,) if amount % 2 else ())
            else:
                out.lines.append(self.tr('generic.armor') + ': %d' % amount)
        entity_details(out, data, self.names, elapsed, sneak)
        if data.get('public'):
            public_details(out, self.names, data['public'], sneak)
        if self.p['animals']:
            self.animal(out, data, held, elapsed)
        if self.p['tameable']:
            if self.p['tameable.showTamed'] and data.get('tamed'):
                out.lines.append('§e' + self.tr('generic.tamed'))
            if self.p['tameable.showSitting'] and data.get('sitting'):
                out.lines.append(self.tr('generic.sitting'))
        if self.p['horses']:
            horse_stats(out, data, self.p, sneak)
            for k, baseline in (('jump', .45), ('speed', .1)):
                if k in data and self.p['horses.' + k] and self.p['verbose']:
                    out.lines.append(horse_stat(self.tr('vanilla.' + k), data[k], baseline, not self.p['language']))
        if self.p['professions'] and data.get('job'):
            job = self.names.job(data['job'])
            if data['job'] not in ('witch', 'unskilled', 'nitwit', 'zombie') and 1 <= data.get('trade', 0) <= 5:
                job += ' §7- §f' + TRADES[data['trade']]
            out.lines.append(self.tr('vanilla.career') + ': ' + job)
        if self.p['exp'] and data.get('xp'):
            out.lines.append(self.tr('vanilla.experience') + ': %d' % data['xp'])
        if self.p['tnt'] and 'fuse' in data:
            out.lines.append(self.tr('vanilla.fuse') + ': ' + ticks_text(data['fuse'] - elapsed))
        self.frame(out, data)
        if self.p['equipment'] and (stand or sneak or not self.p['equipment.requireSneak']):
            self.equipment(out, data.get('gear', {}), stand)
        if data.get('debug') and self.p['advanced'] and self.p['debugEntities']:
            self.debug(out, data, sneak, sneak_key)
        return out

    def animal(self, out, data, held, elapsed):
        age = data.get('age', 0)
        if age and abs(age) > elapsed:
            option, key = (('showBreedingCooldown', 'growingage') if age < 0 else
                           ('showGrowingCooldown', 'breedingtime'))
            if self.p['animals.' + option]:
                out.lines.append(self.tr('generic.' + key) + ': ' + ticks_text(abs(age) - elapsed))
        if self.p['animals.showBreedingItem'] and self.rules.can_breed(
                data['id'], item_id(held), data.get('food', ())):
            out.lines.append('§e' + self.tr('generic.breedingitem'))

    def equipment(self, out, gear, stand):
        for label in SLOTS:
            stack = gear.get(label)
            if stack:
                star = '§d' + self.tr('star') if self.p['equipment.enchantmentStar'] and stack.get('star') else ''
                text = self.names.item(stack) + star
                if stand:
                    out.named.append((stack, text))
                else:
                    out.lines.append(self.tr(label) + ': ' + text)

    def debug(self, out, data, sneak, sneak_key):
        zh = not self.p['language']
        kind = '类型: 实体（%d）' if zh else 'Class: Actor (%d)'
        out.lines.extend((kind % data.get('typeCode', 0), 'ID: ' + data['id']))
        if sneak and 'nbt' in data:
            pairs = ['%s:%s' % (k, v) for k, v in sorted(data['nbt'].items())]
            out.lines.append('NBT: {' + ', '.join(pairs) + '}')
        else:
            prompt = '按住 §d%s§7 查看 NBT' if zh else 'Hold §d%s§7 for NBT'
            out.lines.append(prompt % sneak_key)

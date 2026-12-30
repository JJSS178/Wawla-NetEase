# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Append Wawla's own text to the current client tooltip, never to item NBT."""
import re
from WawlaScripts.common.values import (MC, field, sequence, item_id, item_aux,
                                       value, utf8, leaf, plain, decimal)

BOOK = MC + 'enchanted_book'
# Bedrock EnchantType 0..40 plus lunge (runtime index 41 in ModPC 3.11).
ENCHANTS = (
    'protection fire_protection feather_falling blast_protection projectile_protection thorns '
    'respiration depth_strider aqua_affinity sharpness smite bane_of_arthropods knockback '
    'fire_aspect looting efficiency silk_touch unbreaking fortune power punch flame infinity '
    'luck_of_the_sea lure frost_walker mending binding_curse vanishing_curse impaling riptide '
    'loyalty channeling multishot piercing quick_charge soul_speed swift_sneak wind_burst density breach lunge'
).split()
CN = ('保护 火焰保护 摔落保护 爆炸保护 弹射物保护 荆棘 水下呼吸 深海探索者 水下速掘 锋利 亡灵杀手 '
      '节肢杀手 击退 火焰附加 抢夺 效率 精准采集 耐久 时运 力量 冲击 火矢 无限 海之眷顾 饵钓 冰霜行者 '
      '经验修补 绑定诅咒 消失诅咒 穿刺 激流 忠诚 引雷 多重射击 穿透 快速装填 灵魂疾行 迅捷潜行 风爆 致密 破甲 戳刺').split()
LATER = {
    'impaling': '三叉戟对接触水或雨水的目标造成额外伤害。',
    'riptide': '在水中或雨中投掷三叉戟时，带动使用者向前冲刺。',
    'loyalty': '掷出的三叉戟会自动返回。',
    'channeling': '雷暴时，三叉戟命中露天目标会引来闪电。',
    'multishot': '弩一次射出三发弹射物，只消耗一份弹药。',
    'piercing': '弩箭可以穿过多个目标。',
    'quick_charge': '缩短弩的装填时间。',
    'soul_speed': '在灵魂沙和灵魂土上移动得更快。',
    'swift_sneak': '提高潜行时的移动速度。',
    'wind_burst': '重锤猛击命中时产生风爆，将使用者弹向空中。',
    'density': '增加重锤每下落一格带来的额外伤害。',
    'breach': '减少目标护甲对重锤伤害的抵消效果。',
    'lunge': '使用长矛发动戳刺攻击时向前突进，并消耗饥饿值。',
}
ALIAS = {'binding': 'binding_curse', 'vanishing': 'vanishing_curse', 'sweeping_edge': 'sweeping'}
MARK = '\n§r§7§r§7'
END = '§r§r§7§r'
PARTS = re.compile(ur'[A-Za-z0-9_.:/-]+|\n|.', re.UNICODE)


def original(text):
    """Allow other mods to add rows after ours, even while Shift stays down."""
    start = text.find(MARK)
    while start >= 0:
        stop = text.find(END, start + len(MARK))
        if stop < 0:
            break
        text = text[:start] + text[stop + len(END):]
        start = text.find(MARK)
    return text


def token(entry):
    entry = value(entry)
    if isinstance(entry, dict):
        raw = field(entry, 'modEnchant') or field(entry, 'id', 'identifier', 'type')
    elif isinstance(entry, (tuple, list)) and entry:
        raw = value(entry[0])
    else:
        raw = entry
    if isinstance(raw, (int, long)) or (isinstance(raw, basestring) and raw.isdigit()):
        n = int(raw)
        return ENCHANTS[n] if 0 <= n < len(ENCHANTS) else ''
    label = utf8(raw)
    if label.startswith(MC):
        label = leaf(label)
    return ALIAS.get(label, label)


def enchantments(stack):
    data = field(stack, 'userData', 'tag') or {}
    unique = []
    for group in (field(stack, 'enchantData'), field(stack, 'modEnchantData'), field(data, 'ench'),
                  field(data, 'StoredEnchantments'), field(stack, 'ench')):
        for entry in sequence(group):
            key = token(entry)
            if key and key not in unique:
                unique.append(key)
    return unique


def wrap(text, width=56):
    """Break between words, keeping short localization keys intact."""
    words, line, count = [], u'', 0
    for part in PARTS.findall(utf8(text).decode('utf-8', 'replace')):
        span = sum(1 if ord(char) < 128 else 2 for char in part)
        if part == u'\n' or (count and count + span > width):
            words.append(line.rstrip().encode('utf-8'))
            line, count = u'', 0
        if part == u'\n' or (not line and part.isspace()):
            continue
        while span > width and len(part) > width:
            words.append(part[:width].encode('utf-8'))
            part, span = part[width:], span - width
        line += part
        count += span
    if line:
        words.append(line.encode('utf-8'))
    return words


class ItemTips(object):
    def __init__(self, names):
        self.names = names
        self.p = names.prefs
        self.rules = names.rules
        self.tr = names.tr
        self.labels = dict(zip(ENCHANTS, CN))
        self.labels['sweeping'] = '横扫之刃'
        self.ready = False

    def register(self):
        if self.ready:
            return
        self.ready = True
        for record in self.names.items.GetAllEnchantsInfo() or []:
            key = token(record.get('identifier'))
            lang = utf8(record.get('description'))
            if key and lang and key not in self.labels:
                self.labels[key] = self.names.localized(lang) or leaf(key).replace('_', ' ').title()
        for key, record in self.rules.enchants.items():
            if record.get('name'):
                self.labels[utf8(key)] = utf8(record['name'])

    def from_caption(self, text):
        result = []
        # Chests and the creative catalogue can have no physical player slot.
        for line in plain(text).split('\n')[1:]:
            title = line.strip()
            for key, name in self.labels.items():
                if title == name or title.startswith(name + ' '):
                    if key not in result:
                        result.append(key)
                    break
        return result

    def description(self, key):
        owner = self.rules.owner(key) if ':' in key else self.rules.owner(MC)
        tag = 'enchantment.' + (key.replace(':', '.') if ':' in key else 'minecraft.' + key) + '.desc'
        desc = utf8((self.rules.enchants.get(key) or {}).get('description'))
        if not desc:
            desc = LATER.get(key) or self.tr(key + '.desc')
        if desc == key + '.desc':
            desc = self.names.localized(tag) or self.tr('enchdesc.missing') % (owner, tag)
        heading = self.labels.get(key) or key
        return [self.tr('enchdesc.name') + ': ' + heading] + wrap(desc) + self.owner('enchdesc', owner)

    def owner(self, group, name):
        if self.p[group + '.showOwner']:
            return [self.tr('enchdesc.addedby') + ': §9' + name]
        return []

    def interested(self, key):
        return bool((key and self.p['itemmodname']) or (self.p['enchdesc'] and key == BOOK) or
                    (self.p['enchpower'] and key in self.rules.power) or
                    (self.p['fluidcontainer'] and (key in self.rules.fluids or key == MC + 'bucket')))

    def lines(self, stack, caption, expanded, sneak_key):
        key = item_id(stack)
        if key == BOOK and self.p['enchdesc']:
            if not expanded and not self.p['booksAlways']:
                return [self.tr('enchdesc.activate') % ('§d', sneak_key, '§7')]
            self.register()
            lines = []
            for effect in enchantments(stack) or self.from_caption(caption):
                lines.extend(self.description(effect))
            return lines
        rows = []
        power = self.rules.enchant_power(key)
        if self.p['enchpower'] and power > 0:
            rows.append(self.tr('enchPower') + ': ' + decimal(power))
        fluid = self.rules.fluid(key, item_aux(stack))
        if self.p['fluidcontainer'] and fluid:
            if self.p['fluidcontainer.showTemp']:
                rows.append(self.tr('generic.temperature') % fluid[0])
            rows.extend(self.owner('fluidcontainer', fluid[1]))
        return rows

    def append(self, text, stack, expanded, sneak_key):
        caption = original(utf8(text))
        if not caption or not self.interested(item_id(stack)):
            return caption
        rows = self.lines(stack, caption, expanded, sneak_key)
        if self.p['itemmodname']:
            owner = self.rules.owner(item_id(stack))
            if owner and owner not in plain(caption).splitlines() and not any(
                    plain(row).endswith(owner) for row in rows):
                rows.append('§9§o' + owner)
        if not rows:
            return caption
        return caption + MARK + '\n§r§7'.join(rows) + END

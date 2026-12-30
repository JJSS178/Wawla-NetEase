# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Java default-state facts, Bedrock id aliases and Forge harvest rules."""
from WawlaScripts.common.java_blocks import JAVA
from WawlaScripts.common.values import MC, leaf, number, utf8

ALIASES = {
    'grass_block': 'grass', 'dirt_path': 'grass_path', 'nether_quartz_ore': 'quartz_ore',
    'oak_fence': 'fence', 'oak_fence_gate': 'fence_gate', 'oak_door': 'wooden_door',
    'oak_trapdoor': 'trapdoor', 'oak_button': 'wooden_button', 'oak_pressure_plate': 'wooden_pressure_plate',
    'stone_bricks': 'stonebrick', 'mossy_stone_bricks': 'stonebrick',
    'chiseled_stone_bricks': 'stonebrick', 'cracked_stone_bricks': 'stonebrick',
    'bricks': 'brick_block', 'nether_bricks': 'nether_brick', 'red_nether_bricks': 'red_nether_brick',
    'end_stone_bricks': 'end_bricks', 'slime_block': 'slime', 'hay_bale': 'hay_block',
    'melon': 'melon_block', 'nether_portal': 'portal', 'cobweb': 'web', 'spawner': 'mob_spawner',
    'jack_o_lantern': 'lit_pumpkin', 'carved_pumpkin': 'pumpkin', 'beetroot': 'beetroots',
    'lily_pad': 'waterlily', 'sugar_cane': 'reeds', 'powered_rail': 'golden_rail',
    'magma_block': 'magma', 'terracotta': 'hardened_clay', 'undyed_shulker_box': 'white_shulker_box',
    'darkoak_standing_sign': 'standing_sign', 'darkoak_wall_sign': 'wall_sign',
    'player_head': 'skull', 'light_gray_glazed_terracotta': 'silver_glazed_terracotta',
    'skeleton_skull': 'skull', 'zombie_head': 'skull', 'creeper_head': 'skull',
    'wither_skeleton_skull': 'skull', 'dragon_head': 'skull',
    'coarse_dirt': 'dirt', 'podzol': 'dirt',
    'red_sand': 'sand', 'smooth_stone': 'stone', 'granite': 'stone', 'andesite': 'stone',
    'diorite': 'stone', 'polished_granite': 'stone', 'polished_diorite': 'stone',
    'polished_andesite': 'stone', 'normal_stone_stairs': 'stone_stairs',
    'cobblestone_stairs': 'stone_stairs', 'snow_block': 'snow', 'quartz_pillar': 'quartz_block',
    'chiseled_quartz_block': 'quartz_block', 'repeater': 'unpowered_repeater',
    'comparator': 'unpowered_comparator', 'lit_redstone_wire': 'redstone_wire',
    'chipped_anvil': 'anvil', 'damaged_anvil': 'anvil', 'piston_arm_collision': 'piston_head',
}
FAMILIES = ('stained_glass_pane', 'stained_glass', 'concrete_powder', 'concrete', 'carpet', 'wool',
            'leaves', 'log', 'planks', 'sapling', 'wall_sign', 'standing_sign', 'bed', 'shulker_box',
            'wall_banner', 'banner', 'terracotta', 'wood')
FAMILY_KEYS = {'shulker_box': 'white_shulker_box', 'banner': 'standing_banner',
               'terracotta': 'stained_hardened_clay', 'wood': 'log'}
DIGGER = {0: 'shovel', 1: 'pickaxe', 2: 'axe', 3: 'hoe', 'hatchet': 'axe'}
TOOLS = ('pickaxe', 'shovel', 'axe', 'hoe', 'sword')
TIER = {'wooden': 0, 'wood': 0, 'golden': 0, 'gold': 0, 'stone': 1, 'copper': 1,
        'iron': 2, 'diamond': 3, 'netherite': 4}
NEW_ORES = {'ancient_debris': 3, 'copper_ore': 1, 'nether_gold_ore': 0}
CROPS = {'wheat': 7, 'carrots': 7, 'potatoes': 7, 'melon_stem': 7, 'pumpkin_stem': 7,
         'beetroots': 7, 'beetroot': 7, 'nether_wart': 3, 'cocoa': 2, 'sweet_berry_bush': 3,
         'torchflower_crop': 2, 'pitcher_crop': 4}
SIGNALS = ('lever', 'powered_repeater', 'unpowered_repeater', 'repeater', 'powered_comparator',
           'unpowered_comparator', 'comparator', 'redstone_wire')


def java_key(name):
    if name in JAVA:
        return name
    if name in ('infested_stone', 'infested_cobblestone', 'infested_stone_bricks', 'infested_mossy_stone_bricks',
                'infested_cracked_stone_bricks', 'infested_chiseled_stone_bricks'):
        return 'monster_egg'
    if name in ALIASES:
        return ALIASES[name]
    for suffix in FAMILIES:
        if name.endswith('_' + suffix):
            return FAMILY_KEYS.get(suffix, suffix)
    return ''


def tool_id(name, info, rules):
    if not name:
        return '', -1
    rule = rules.tools.get(name) or {}
    if isinstance(rule, dict) and rule.get('tool'):
        return utf8(rule['tool']), int(number(rule.get('tier')))
    simple = leaf(name)
    if simple == 'shears':
        return 'shears', 0
    material, _, tool = simple.rpartition('_')
    if name.startswith(MC) and material in TIER and tool in TOOLS:
        return tool, TIER[material]
    kind = utf8(info.get('customItemType') or info.get('itemType')).lower()
    tags = info.get('tags') or ()
    for what in TOOLS:
        if tool == what or kind == what or MC + 'is_' + what in tags:
            return what, int(number(info.get('itemTierLevel'), TIER.get(material, 0)))
    return '', -1


def engine_tool(info, tags):
    tier = info.get('tier') if isinstance(info.get('tier'), dict) else {}
    kind = tier.get('digger')
    if isinstance(kind, (list, tuple)):
        kind = kind[0] if kind else None
    tool = DIGGER.get(kind, utf8(kind)) if isinstance(kind, (basestring, int, long)) else ''
    level = int(number(tier.get('level'), -1))
    if not tool:
        for kind in TOOLS:
            if MC + 'is_' + kind + '_item_destructible' in tags:
                tool = kind
                break
    if level < 0:
        for material in ('diamond', 'iron', 'stone'):
            if MC + material + '_tier_destructible' in tags:
                level = TIER[material]
                break
    return tool, level


def block_stats(name, info, tags, rules):
    """Return only the stat fields consumed by the overlay. Unknown values stay absent."""
    short = leaf(name)
    vanilla = name.startswith(MC)
    original = JAVA.get(java_key(short)) if vanilla else None
    tags = tags or info.get('tags') or ()
    ore = (short.endswith('_ore') or short.startswith('ore_') or short == 'ancient_debris'
           or any(utf8(tag).endswith((':ore', ':ores', '_ore', '_ores')) for tag in tags))
    if original:
        hardness, resistance, tool, level = original
    else:
        tool, level = engine_tool(info, tags)
        hardness = number(info.get('destroyTime'), None)
        resistance = number(info.get('explosionResistance'), None)
        if resistance is not None:
            resistance *= 5.0
        base = short.replace('deepslate_', '', 1).replace('lit_', '', 1)
        if vanilla and ore:
            tool = 'pickaxe'
            level = NEW_ORES.get(base, JAVA.get(base, (None, None, None, max(level, 0)))[3])
        elif vanilla and short in ('crying_obsidian', 'netherite_block', 'respawn_anchor'):
            tool, level = 'pickaxe', 3
        elif not tool and ore:
            tool = 'pickaxe'
    if vanilla and not tool:
        if short in ('web', 'cobweb'):
            tool, level = 'sword', 0
        elif short.endswith(('_leaves', '_wool')) or short in ('leaves', 'leaves2', 'wool', 'vine'):
            tool = 'shears'
        elif short in ('hay_block', 'dried_kelp_block', 'moss_block', 'sculk', 'sculk_catalyst'):
            tool = 'hoe'
        elif short.endswith(('_hyphae', '_bamboo_block')) or short in (
                'crimson_stem', 'warped_stem', 'stripped_crimson_stem', 'stripped_warped_stem', 'bamboo_block',
                'barrel', 'campfire', 'soul_campfire', 'bee_nest', 'beehive', 'lectern', 'chiseled_bookshelf'):
            tool = 'axe'
    stats = {'tool': tool, 'tier': max(level, 0), 'ore': ore, 'required': level >= 0 and bool(tool)}
    if hardness is not None:
        stats['hardness'] = hardness
    if resistance is not None:
        stats['blast'] = resistance
    overrides = rules.blocks.get(name)
    if isinstance(overrides, dict):
        for key, val in overrides.items():
            if key == 'tool' and isinstance(val, basestring):
                stats['tool'] = utf8(val)
            elif key == 'ore' and isinstance(val, (int, bool)):
                stats['ore'] = bool(val)
            elif key in ('tier', 'hardness', 'blast') and number(val, None) is not None:
                stats[utf8(key)] = int(number(val)) if key == 'tier' else number(val)
        if 'tier' in overrides:
            stats['required'] = stats['tier'] >= 0
    return stats


def harvest_hint(info, held):
    """Minimum useful tool, drop eligibility and optional checkmark for the title."""
    tool = info.get('tool')
    if tool not in TOOLS and tool != 'shears':
        return None, True, None
    tier = max(0, int(info.get('tier', 0)))
    materials = ('wooden', 'stone', 'iron', 'diamond', 'netherite')
    item = tool if tool == 'shears' else materials[min(tier, 4)] + '_' + tool
    matches = (held[0] == tool and held[1] >= tier) or (tool == 'sword' and held[0] == 'shears')
    required = info.get('required', tool == 'pickaxe' or tier > 0)
    return MC + item, matches or not required, True if matches else (False if required else None)


def harvest(info, held, prefs, tr):
    if not prefs['harvestable'] or (prefs['harvestable.oresOnly'] and not info.get('ore')):
        return []
    tool = info.get('tool')
    if not tool:
        return []
    if held[0] != tool and not (tool == 'sword' and held[0]=='shears'):
        if not prefs['harvestable.showCorrectTool']:
            return []
        return [tr('generic.tooltype') + ': ' + tr(tool)]
    level = info.get('tier', 0)
    ok = held[1] >= level or level == 0
    rows = []
    if prefs['harvestable.showHarvestable']:
        rows.append(tr('generic.harvestable') + ': ' + tr('yes' if ok else 'no'))
    # In 2.6.275 the level is also shown when only showHarvestable is off.
    if (not ok or not prefs['harvestable.showHarvestable']) and prefs['harvestable.showCorrectTier']:
        rows.append(tr('generic.showtier') + ': %d' % level)
    return rows

# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Vanilla targets with additional information. Never assume a mod's block is a vanilla container."""
from WawlaScripts.common.values import MC, leaf

BOXES = {'chest': 27, 'trapped_chest': 27, 'barrel': 27, 'dispenser': 9,
         'dropper': 9, 'hopper': 5, 'shulker_box': 27}
HIVES = ('bee_nest', 'beehive')
NOTES = ('noteblock', 'note_block')
FIRES = ('campfire', 'soul_campfire')
STATIONS = FIRES + ('brewing_stand', 'lectern', 'chiseled_bookshelf', 'enchanting_table')
CAULDRONS = ('cauldron', 'lava_cauldron', 'water_cauldron', 'powder_snow_cauldron')
COMMANDS = ('command_block', 'chain_command_block', 'repeating_command_block')
VEHICLES = {'chest_minecart': 27, 'hopper_minecart': 5, 'chest_boat': 27, 'chest_raft': 27}
CONTAINER_STATIONS = FIRES + ('brewing_stand', 'chiseled_bookshelf', 'lectern')
ENTITY_OPTIONS = ('effects', 'owner', 'timers', 'drops', 'painting', 'falling', 'vehicles')
HAS_STATES = HIVES + FIRES + CAULDRONS + ('hopper', 'chiseled_bookshelf')
FAST = FIRES + ('brewing_stand', 'hopper')


def capacity(key):
    return 27 if key.endswith('_shulker_box') else BOXES.get(key, 0)


def extra_key(name):
    if name.startswith(MC):
        key = leaf(name)
        if capacity(key):
            return 'storage'
        if key in HIVES:
            return 'bees'
        if key in NOTES:
            return 'note'
        if key in STATIONS:
            return 'workstations'
        if key in CAULDRONS:
            return 'fluidstorage'
        if key in COMMANDS:
            return 'commands'
        if key == 'sign' or key.endswith('_sign'):
            return 'waxed'
        if key == 'tnt':
            return 'tnt'
        if 'comparator' in key or key == 'calibrated_sculk_sensor':
            return 'redstone'
    return ''

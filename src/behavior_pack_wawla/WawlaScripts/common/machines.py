# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Explicit block IDs shared by the picker and server. Never match by suffix alone."""
COLLECTOR = 'yzcen:neutron_collector'
COMPRESSOR = 'yzcen:neutronium_compressor'
TABLE = 'yzcen:extreme_crafting_table'
AVARITIA = frozenset((COLLECTOR, COMPRESSOR, TABLE))
LIT = {'js:dm_furnace_lit': 'js:dm_furnace', 'js:rm_furnace_lit': 'js:rm_furnace'}
FURNACES = frozenset(LIT.keys() + LIT.values())
PROJECTE = FURNACES | frozenset((
    'js:collector_mk1', 'js:collector_mk2', 'js:collector_mk3',
    'js:relay_mk1', 'js:relay_mk2', 'js:relay_mk3',
    'js:condenser_mk1', 'js:condenser_mk2',
    'js:dm_pedestal', 'js:alchemical_chest', 'js:interdiction_torch',
))
MACHINES = AVARITIA | PROJECTE


def enabled(key, prefs):
    if key in AVARITIA:
        return prefs['avaritia']
    return key in PROJECTE and prefs['projecte'] and (key not in FURNACES or prefs['furnace'])


def refresh(key):
    # Script frames at 30 Hz. Red matter furnaces finish in just 3 game ticks.
    if key in FURNACES:
        return 2
    if key in (TABLE, 'js:alchemical_chest'):
        return 12
    if key in (COMPRESSOR, 'js:dm_pedestal', 'js:interdiction_torch'):
        return 4
    return 8

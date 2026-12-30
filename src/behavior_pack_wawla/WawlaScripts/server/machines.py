# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Optional live machine adapters. Only called after the normal server ray and permission checks."""
import math
import mod.server.extraServerApi as api

from WawlaScripts.common.machines import AVARITIA, COLLECTOR, TABLE, PROJECTE, LIT
from WawlaScripts.common.values import include_item, number, utf8
from WawlaScripts.server.projecte import project_snapshot

_warned = set()


def machine_snapshot(key, dim, pos):
    """No foreign package imports on startup and no machines created by a look request."""
    try:
        if key in AVARITIA:
            system = 'extreme_crafting_tableServerSystem' if key == TABLE else 'AvaritiaMachineServerSystem'
            host = api.GetSystem('Avaritia', system)
            if host:
                return avaritia_snapshot(host, key, dim, pos)
        elif key in PROJECTE:
            host = api.GetSystem('ProjectE_112', 'AlchemyServer')
            if host:
                return project_snapshot(host, LIT.get(key, key)[3:], (dim,) + tuple(pos))
    except (ImportError, AttributeError, LookupError, TypeError, ValueError, ArithmeticError,
            RuntimeError, SystemError) as error:
        # The two optional packs can be upgraded or unloaded independently.
        # Log only the interface failure, never the foreign state or player identifiers.
        if key not in _warned:
            _warned.add(key)
            print('[Wawla] 机器信息暂不可用 %s (%s)' % (key, type(error).__name__))


def avaritia_snapshot(host, key, dim, pos):
    # State() and MirrorRead() would initialize an empty block entity. Prefer
    # the actual running job, falling back to a read of its persisted mirror.
    state = host._state.get((dim, tuple(pos)))
    if state is None:
        data = host.BlockEntityData(dim, pos)
        if data is None:
            return None
        state = data[host.CONTAINER_KEY]
    if not isinstance(state, dict):
        state = {}
    if key == TABLE:
        # A crafting table is instantaneous. Report occupancy and the cached
        # result, never the grid contents, cursor or another player's inventory.
        slots = state.get(host.SLOTS_KEY) or {}
        used = sum(1 for i in xrange(1, host.CELLS + 1)
                   if slots.get(host.CELL_KEY % i) and
                   host.CountOf(host.SlotItem(state, host.CELL_KEY % i)) > 0)
        result = {'mode': 'table', 'used': used, 'cells': host.CELLS}
        include_item(result, 'output', host.SlotItem(state, host.OUTPUT_SLOT))
        return result

    # Some saved containers carry only slots.job. Merge into a private copy.
    active = host.JobOf(state).copy()
    active.update(state)
    work = {}
    output = include_item(work, 'output', host.SlotItem(state, host.OUTPUT_SLOT))
    if key == COLLECTOR:
        limit = host.COLLECTOR_ITEM_CAP
        work.update(mode='collect', limit=limit, target=preview(host.NEUTRON_PILE_ITEM))
        if output and (output['id'] != host.NEUTRON_PILE_ITEM or output['count'] >= limit):
            work['status'] = 'full' if output['count'] >= limit else 'blocked'
            return work
        progress = number(host.Value(active, host.PROGRESS_KEY, 0.0))
        ratio = min(1., max(0., float(progress) / host.COLLECTOR_THRESHOLD))
        work.update(done=min(999, int(ratio * 1000. + .5)) if ratio < 1. else 1000, total=1000,
                    remaining=max(0, int(math.ceil((1.-ratio)*host.NEUTRON_TICKS_PER_ITEM - 1.e-6))))
        return work

    return compressor(host, state, active, work, output)


def compressor(host, state, active, work, output):
    work['mode'] = 'compress'
    item = include_item(work, 'input', host.SlotItem(state, host.INPUT_SLOT))
    ingredient = utf8(host.Value(active, host.INGREDIENT_KEY, ''))
    product = utf8(host.Value(active, host.PRODUCT_KEY, ''))
    done = max(0, host.Number(active, host.PROGRESS_KEY))
    total = host.Number(active, host.TARGET_KEY)
    recipe = host.RecipeFor(item['id']) if item else None
    if not product or total <= done:
        if not recipe:
            if output and output['count'] >= host.COMPRESS_STACK:
                work['status'] = 'full'
            else:
                work['status'] = 'invalid' if item else 'empty'
            return work
        product, total = recipe
        done, ingredient = 0, item['id']
    work.update(done=done, total=total, target=preview(product))
    if ingredient:
        work['ingredient'] = preview(ingredient)
    if output and (output['id'] != product or output['count'] >= host.COMPRESS_STACK):
        work['status'] = 'blocked' if output['id'] != product else 'full'
    elif not item:
        work['status'] = 'refill'
    elif not recipe or recipe[0] != product:
        work['status'] = 'mismatch'
    return work


def preview(key):
    return {'id': key, 'count': 1, 'aux': 0}

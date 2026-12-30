# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
from WawlaScripts.common.blocks import CROPS, SIGNALS, block_stats, java_key
from WawlaScripts.common.rules import FURNACES, FRAMES, SKULLS
from WawlaScripts.common.machines import enabled, refresh
from WawlaScripts.common.inspection import extra_key, ENTITY_OPTIONS, FAST
from WawlaScripts.common.values import MC, leaf
from WawlaScripts.config import QUERY


class Session(object):
    """Each target change starts a new sequence interval. Late or reordered replies
    must never add someone else's information to the currently displayed object.
    """
    def __init__(self, host, cards, sequence=0):
        self.host = host
        self.cards = cards
        self.p = cards.p
        self.seq = sequence
        self.last_send = -100
        self.clear()

    def clear(self):
        self.target = self.data = self.options = None
        self.begin = self.seq + 1
        self.applied = 0
        self.received = None
        self.due = 0

    def accept(self, msg, tick):
        if not isinstance(msg, dict):
            return False
        seq = msg.get('seq', 0)
        data = msg.get('target')
        if (not self.target or type(seq) not in (int, long) or not self.begin <= seq <= self.seq
                or seq <= self.applied or not isinstance(data, dict) or data.get('id') != self.target.name):
            return False
        self.applied, self.received = seq, tick
        self.data = data
        return True

    def select(self, target, tick, sneak, revision):
        gear = target.entity and self.p['equipment'] and (
            sneak or target.name == MC+'armor_stand' or not self.p['equipment.requireSneak'])
        debug = self.p['advanced'] and self.p['debugEntities' if target.entity else 'debugTiles']
        options = (gear, debug, sneak, revision)
        if not self.target or target.key != self.target.key:
            self.clear()
            self.data = {'id': target.name, 'aux': target.aux}
            if not target.entity and target.name.startswith(MC) and java_key(leaf(target.name)):
                self.data['stats'] = block_stats(target.name, {}, (), self.cards.rules)
        elif self.options != options:
            self.begin = self.seq + 1
            self.due = 0
            if not gear:
                self.data.pop('gear', None)
            if not debug or not sneak:
                self.data.pop('nbt', None)
            if not enabled(target.name, self.p):
                self.data.pop('machine', None)
            self.data.pop('public', None)
            if self.data.get('store'):
                limit = self.p['expanded' if sneak else 'preview']
                self.data['store']['items'] = self.data['store'].get('items', [])[:limit]
            if not self.p['storage' if not target.entity else 'vehicles']:
                self.data.pop('store', None)
            if target.entity:
                for key in ENTITY_OPTIONS:
                    if not self.p[key]:
                        self.data.pop(key, None)
        elif self.received is not None and tick - self.received > max(45, self.interval() * 2 + 2):
            # Stop showing a timer, equipment or other data the server no longer
            # confirms, even if the client keeps the same camera hit.
            self.data = {'id': target.name, 'aux': target.aux}
            self.received = None
            self.begin = self.seq + 1
            self.due = 0
        self.options = options
        self.target = target
        if tick >= self.due and tick - self.last_send >= 2:
            self.seq += 1
            self.last_send = tick
            self.due = tick + self.interval()
            self.host.NotifyToServer(QUERY, self.request(gear, debug, sneak))

    def request(self, gear, debug, sneak):
        target = self.target
        msg = target.request()
        states = self.p['showstates'] or (target.name == MC+'hopper' and self.p['redstone'])
        msg.update(seq=self.seq, gear=int(gear), debug=int(debug), states=int(states))
        if not target.entity and enabled(target.name, self.p):
            msg['machine'] = 1
        if not target.name.startswith(MC) and any(self.p[k] for k in (
                'storage','customprogress','fluidstorage','energystorage')):
            msg['universal'] = 1
        if target.entity:
            for key in ENTITY_OPTIONS:
                if self.p[key]:
                    msg[key] = 1
        elif self.p.get(extra_key(target.name)):
            msg['extra'] = 1
        if msg.get('extra') or msg.get('vehicles') or msg.get('universal'):
            limit = self.p['expanded' if sneak else 'preview']
            if msg.get('universal') and not self.p['storage']:
                limit = 0
            if limit != (54 if sneak else 9):
                msg['itemLimit'] = limit
        return msg

    def interval(self):
        name = leaf(self.target.name)
        if self.target.entity and name == 'tnt':
            return 3
        if not self.target.entity and enabled(self.target.name, self.p):
            return refresh(self.target.name)
        if self.received is None:
            return 7
        if self.target.entity or name in FURNACES or name in FRAMES or name in SIGNALS or self.data.get('public'):
            return 8
        if self.p.get(extra_key(self.target.name)):
            return 8 if name in FAST else (30 if name == 'enchanting_table' else 15)
        if self.p['showstates'] or name in CROPS or name in SKULLS or name == 'jukebox':
            return 15
        return 60

    def card(self, held, sneak, progress, tick, sneak_key):
        elapsed = 0 if self.received is None else max(0, (tick - self.received) * 2 // 3)
        if self.target.entity:
            return self.cards.entity(self.data, held, sneak, elapsed, sneak_key)
        return self.cards.block(self.data, held, progress, elapsed, sneak, self.target)

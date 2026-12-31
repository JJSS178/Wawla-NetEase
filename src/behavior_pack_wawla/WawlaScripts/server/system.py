# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
import math
import mod.server.extraServerApi as api

from WawlaScripts.config import MOD, CLIENT, QUERY, REPLY, INSPECT_RANGE as RANGE
from WawlaScripts.common.rules import Rules, LIQUIDS, FURNACES
from WawlaScripts.common.inspection import extra_key, CONTAINER_STATIONS, ENTITY_OPTIONS
from WawlaScripts.common.machines import MACHINES
from WawlaScripts.common.values import MC, utf8, leaf
from WawlaScripts.server.blocks import BlockReader
from WawlaScripts.server.entities import EntityReader
from WawlaScripts.server.machines import machine_snapshot
from WawlaScripts.server.providers import Providers

Base = api.GetServerSystemCls()
FLUID_BLOCKS = frozenset(MC + name for name in LIQUIDS)


def position(raw):
    if not isinstance(raw, (list, tuple)) or len(raw) != 3:
        return None
    if any(type(x) not in (int, long) or abs(x) > 30000000 for x in raw):
        return None
    return tuple(raw)


def aim(block, hit):
    center = tuple(x + .5 for x in block)
    if not isinstance(hit, (tuple, list)) or len(hit) != 3:
        return center
    if not all(type(v) in (int, long, float) and abs(v - mid) <= .505 for v, mid in zip(hit, center)):
        return center
    return tuple(.99 * v + .01 * mid for v, mid in zip(hit, center))


def close_to(a, b):
    return bool(a and b and sum((x-y)**2 for x, y in zip(a, b)) <= RANGE * RANGE)


def closer(hit, eye, distance):
    at = hit.get('hitPos')
    return not at or sum((x-y)**2 for x, y in zip(at, eye)) < (distance-.03)**2


class Request(object):
    def __init__(self, msg, creative, sneaking):
        self.states = msg.get('states') is True or msg.get('states') == 1
        self.debug = creative and msg.get('debug') == 1
        self.sneak = bool(sneaking)
        limit = msg.get('itemLimit')
        self.item_limit = limit if type(limit) in (int, long) and 0 <= limit <= 54 else None
        self.gear = msg.get('gear') == 1
        self.machine = msg.get('machine') == 1
        self.extra = msg.get('extra') == 1
        self.universal = msg.get('universal') == 1
        self.containers = False
        self.operator = False
        self.features = frozenset(k for k in ENTITY_OPTIONS if msg.get(k) == 1)
        self.player = utf8(msg.get('__id__'))


class Inspector(Base):
    def __init__(self, namespace, system_name):
        Base.__init__(self, namespace, system_name)
        self.level = api.GetLevelId()
        self.cf = api.GetEngineCompFactory()
        self.enums = api.GetMinecraftEnum()
        self.game = self.cf.CreateGame(self.level)
        self.blocks = BlockReader(self.cf, self.level, Rules(api.GetModConfigJson('modconfigs/wawla.json')))
        self.entities = EntityReader(self.cf, self.enums, self.level)
        self.providers = Providers()
        self.frame = 0
        self.last = {}
        self.ListenForEvent(MOD, CLIENT, QUERY, self, self.query)
        for event, callback in (('OnScriptTickServer', self.tick), ('DelServerPlayerEvent', self.leave),
                                ('ServerChatEvent', self.chat)):
            self.ListenForEvent(api.GetEngineNamespace(), api.GetEngineSystemName(), event, self, callback)

    def tick(self, _=None):
        self.frame += 1

    def RegisterWawlaProvider(self, identifier, callback, entity=False):
        """A server mod registers its own read-only data source. Pass None to detach."""
        return self.providers.register(identifier, callback, entity)

    RegisterJadeProvider = RegisterWawlaProvider

    def leave(self, args):
        self.last.pop(args['id'], None)

    def chat(self, args):
        if utf8(args.get('message')).strip().lower() in ('.wawla', '.jade'):
            args['cancel'] = True
            self.NotifyToClient(args['playerId'], REPLY, {'settings': True})

    def query(self, msg):
        if not isinstance(msg, dict):
            return
        pid = utf8(msg.get('__id__'))
        seq = msg.get('seq')
        if not pid or type(seq) not in (int, long) or not 0 < seq < 2147483648:
            return
        if self.frame - self.last.get(pid, -10) < 2 or pid not in api.GetPlayerList():
            return
        self.last[pid] = self.frame
        dim = self.cf.CreateDimension(pid).GetEntityDimensionId()
        eye = self.cf.CreatePos(pid).GetPos()
        if dim is None or not eye:
            return
        creative = ('pos' in msg or msg.get('debug') == 1) and (
            self.game.GetPlayerGameType(pid) == self.enums.GameType.Creative)
        need_sneak = any(msg.get(k) == 1 for k in ('debug', 'extra', 'vehicles', 'universal'))
        options = Request(msg, creative, need_sneak and self.cf.CreatePlayer(pid).isSneaking())
        if 'pos' in msg:
            out = self.block(msg, dim, eye, options)
            if out is not None and creative:
                out['creative'] = True
        else:
            out = self.entity(msg, dim, pid, eye, options)
        if out and options.universal:
            self.add_public_view(out, dim, msg, options)
        if out:
            self.NotifyToClient(pid, REPLY, {'seq': seq, 'target': out})

    def add_public_view(self, out, dim, msg, options):
        entity = 'pos' not in msg
        name = out['id']
        if (entity, name) not in self.providers.entries:
            return
        abilities = self.cf.CreatePlayer(options.player).GetPlayerAbilities() or {}
        if not abilities.get('opencontainers'):
            return
        address = utf8(msg['entity']) if entity else position(msg['pos'])
        public = self.providers.read(name, address, dim, options)
        if public:
            out['public'] = public

    def block(self, msg, dim, eye, options):
        pos = position(msg.get('pos'))
        if pos is None or not close_to(eye, aim(pos, None)):
            return None
        block = self.blocks.info.GetBlockNew(pos, dim)
        if not block or block.get('name') in (None, '', 'minecraft:air'):
            return None
        end = aim(pos, msg.get('hit'))
        delta = tuple(x - y for x, y in zip(end, eye))
        distance = math.sqrt(sum(x*x for x in delta))
        if distance > .01:
            unit = tuple(x / distance for x in delta)
            hits = api.getEntitiesOrBlockFromRay(dim, eye, unit, int(distance)+1, True,
                                                 self.enums.RayFilterType.OnlyBlocks)
            # Bedrock camera selection can pass through water. A solid in
            # front of the target must still prevent a container query.
            seen = False
            for hit in hits or ():
                if tuple(hit.get('pos', ())) == pos:
                    seen = True
                    break
                if hit.get('identifier') not in FLUID_BLOCKS:
                    break
            if not seen and (block['name'] not in FLUID_BLOCKS or any(
                    hit.get('identifier') not in FLUID_BLOCKS and closer(hit, eye, distance) for hit in hits or ())):
                return None
        name = utf8(block['name'])
        key = leaf(name)
        feature = extra_key(name) if options.extra else ''
        machine = options.machine and name in MACHINES
        if (machine or key in FURNACES or feature in ('storage', 'commands')
                or (feature and key in CONTAINER_STATIONS)):
            abilities = self.cf.CreatePlayer(options.player).GetPlayerAbilities() or {}
            options.containers = bool(abilities.get('opencontainers'))
            if feature == 'commands' and abilities.get('op'):
                options.operator = self.game.GetPlayerGameType(options.player) == self.enums.GameType.Creative
        result = self.blocks.read(dim, pos, block, options)
        if machine and options.containers:
            work = machine_snapshot(result['id'], dim, pos)
            if work:
                result['machine'] = work
        return result

    def entity(self, msg, dim, pid, eye, options):
        eid = utf8(msg.get('entity'))
        digits = eid[1:] if eid.startswith('-') else eid
        if eid == pid or len(digits) > 19 or not digits.isdigit() or not -(1 << 63) <= long(eid) < 1 << 63:
            return None
        if not self.game.IsEntityAlive(eid) or self.cf.CreateDimension(eid).GetEntityDimensionId() != dim:
            return None
        if not close_to(eye, self.cf.CreatePos(eid).GetPos()):
            return None
        if not self.game.CanSee(pid, eid, RANGE, True, 180.0, 180.0):
            return None
        return self.entities.read(eid, options)

    def Destroy(self):
        self.last.clear()
        self.providers.entries.clear()

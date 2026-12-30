# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Use the engine pick first. Only inspect extra cells for the optional liquid mode."""
import math
import mod.client.extraClientApi as api

from WawlaScripts.common.rules import LIQUIDS, ORBS
from WawlaScripts.common.values import MC, leaf, utf8
from WawlaScripts.config import INSPECT_RANGE

PICKUPS = frozenset(MC + k for k in ORBS) | frozenset((MC+'item',))
SPECIAL = PICKUPS | frozenset((MC+'tnt', MC+'falling_block'))
BOSSES = frozenset((MC+'ender_dragon', MC+'wither', MC+'elder_guardian'))
FACES = ('下', '上', '北', '南', '西', '东')


def fluid_visible(name, aux, prefs):
    return prefs['liquid'] and (not prefs['sourceonly'] or aux == 0)


def ray_cells(origin, direction, reach):
    cell = [int(math.floor(x)) for x in origin]
    step = [1 if v > 0 else -1 for v in direction]
    stride = [abs(1.0 / v) if abs(v) > 1.e-7 else 1.e10 for v in direction]
    edge = [(cell[i] + int(v > 0) - origin[i]) / v if abs(v) > 1.e-7 else 1.e10
            for i, v in enumerate(direction)]
    for _ in xrange(24):
        axis = edge.index(min(edge))
        distance = edge[axis]
        if distance >= reach:
            break
        cell[axis] += step[axis]
        edge[axis] += stride[axis]
        yield tuple(cell), distance


def intersect(eye, direction, foot, radius, reach):
    lo, hi = 0., reach
    for axis in xrange(3):
        center = foot[axis] + (radius if axis == 1 else 0.)
        d, delta = direction[axis], center - eye[axis]
        if abs(d) < 1.e-6:
            if abs(delta) > radius:
                return None
            continue
        start, end = (delta-radius)/d, (delta+radius)/d
        lo, hi = max(lo, min(start, end)), min(hi, max(start, end))
        if lo >= hi:
            return None
    return lo


class Focus(object):
    def __init__(self, target, name, aux=0, hit=None, face=None):
        self.entity = isinstance(target, basestring)
        self.address = target
        self.name = name
        self.hit = hit
        self.face = face
        self.aux = aux
        self.key = (target, name, aux)

    def request(self):
        if self.entity:
            return {'entity': self.address}
        msg = {'pos': self.address}
        if self.hit:
            msg['hit'] = self.hit
        return msg


class Picking(object):
    def __init__(self, factory, level, player):
        self.cf, self.player = factory, player
        self.game = factory.CreateGame(level)
        self.camera = factory.CreateCamera(level)
        self.blocks = factory.CreateBlockInfo(level)
        self.location = factory.CreatePos(player)
        self.rot = factory.CreateRot(player)
        self.reach = factory.CreatePlayer(player)
        self.special = {}
        self.mining = None
        self.chosen = None
        self.until = 0
        for eid, entry in (api.GetEngineActor() or {}).items():
            self.track(eid, entry.get('identifier'))

    def track(self, eid, name):
        if name in SPECIAL:
            self.special[eid] = utf8(name)

    def tap(self, tick):
        self.chosen = self.camera.GetChosen()
        self.until = tick + 20

    def block(self, pos, point, face=None):
        sample = self.blocks.GetBlock(pos)
        if sample and sample[0] and sample[0] not in ('minecraft:air', 'minecraft:unknown'):
            return Focus(pos, utf8(sample[0]), sample[1], point, face)

    def entity(self, eid):
        if eid and eid != self.player and self.game.HasEntity(eid):
            name = utf8(self.cf.CreateEngineType(eid).GetEngineTypeStr())
            if name:
                return Focus(eid, name)

    def direct(self, pick):
        kind = pick.get('type')
        if kind == 'Entity':
            return self.entity(pick.get('entityId'))
        if kind == 'Block':
            pos = tuple(int(pick[k]) for k in ('x', 'y', 'z'))
            point = tuple(pick.get('hitPos' + k, pos[i]+.5) for i, k in enumerate('XYZ'))
            return self.block(pos, point, pick.get('face'))

    def liquid(self, origin, direction, distance, prefs):
        for pos, travel in ray_cells(origin, direction, distance):
            sample = self.blocks.GetBlock(pos)
            if sample and leaf(utf8(sample[0])) in LIQUIDS and fluid_visible(sample[0], sample[1], prefs):
                point = tuple(a+travel*b for a,b in zip(origin, direction))
                return Focus(pos, utf8(sample[0]), sample[1], point)

    def small_target(self, origin, direction, distance, prefs):
        # Experience orbs and lit TNT may have no pickable collision box.
        # Bound candidates to the local selection, even on a busy server.
        if not self.special:
            return None
        ids = self.special
        if len(ids) > 16:
            low = tuple(int(math.floor(x))-8 for x in origin)
            high = tuple(x+16 for x in low)
            ids = [e for e in (self.game.GetEntitiesInSquareArea(None, low, high) or ()) if e in ids][:48]
        best = None
        for eid in ids:
            name = self.special[eid]
            if (name == MC+'item' and not prefs['drops']) or (name == MC+'falling_block' and not prefs['falling']):
                continue
            pos = self.cf.CreatePos(eid).GetFootPos()
            if not pos:
                continue
            hit = intersect(origin, direction, pos, .5 if name in (MC+'tnt', MC+'falling_block') else .19, distance)
            if hit is not None and hit < distance:
                best, distance = Focus(eid, name), hit
        return best

    def beam_target(self):
        # The over-the-shoulder camera can see a wall next to the actual hit.
        # Stay inside the normal inspection range. The server still checks LoS.
        provider = getattr(api.GetSystem('js_ddj', 'Sleep'), 'GetWawlaHit', None)
        eid = provider() if provider else None
        if not eid or eid == self.player or not self.game.HasEntity(eid):
            return
        eye = self.location.GetPos()
        pos = self.cf.CreatePos(eid).GetPos()
        if eye and pos and sum((a-b)**2 for a,b in zip(eye,pos)) <= INSPECT_RANGE**2:
            return self.entity(eid)

    def mining_hit(self, current):
        """A loose pickup or a missing pick during a hand change can briefly mask a block."""
        pos = getattr(self, 'mining', None)
        if pos is None or (current and current.name not in PICKUPS):
            return None
        origin, rotation = self.location.GetPos(), self.rot.GetRot()
        if not origin or not rotation:
            return None
        direction = api.GetDirFromRot(rotation)
        foot = (pos[0]+.5, pos[1], pos[2]+.5)
        reach = min(INSPECT_RANGE, self.reach.GetPickRange() or 5.)
        travel = intersect(origin, direction, foot, .5, reach)
        if travel is not None:
            return self.block(pos, tuple(a+travel*b for a,b in zip(origin,direction)))

    def pick(self, tick, prefs):
        if prefs['showents']:
            struck = self.beam_target()
            if struck:
                return struck
        if self.chosen and tick < self.until:
            target = self.direct(self.chosen)
            if target and (target.entity or leaf(target.name) not in LIQUIDS or
                           fluid_visible(target.name, target.aux, prefs)):
                return target
        current = self.direct(self.camera.PickFacing() or {})
        if current and leaf(current.name) in LIQUIDS and not fluid_visible(current.name, current.aux, prefs):
            current = None
        # A loose item passing through the crosshair must not interrupt the block being mined.
        if current and current.address == getattr(self, 'mining', None):
            return current
        if getattr(self, 'mining', None) is not None:
            hit = self.mining_hit(current)
            if hit:
                return hit
        if not (self.special and prefs['showents'] or prefs['liquid']):
            return current
        origin, rotation = self.location.GetPos(), self.rot.GetRot()
        if not origin or not rotation:
            return current
        direction = api.GetDirFromRot(rotation)
        distance = min(7., self.reach.GetPickRange() or 5.)
        if current and current.entity:
            at = self.cf.CreatePos(current.address).GetPos()
            if at:
                distance = min(distance, math.sqrt(sum((x-y)**2 for x, y in zip(origin, at))))
        elif current and current.hit:
            distance = min(distance, math.sqrt(sum((x-y)**2 for x, y in zip(origin, current.hit))))
        if prefs['showents']:
            extra = self.small_target(origin, direction, distance, prefs)
            if extra:
                if not prefs['liquid']:
                    return extra
                current = extra
                at = self.cf.CreatePos(extra.address).GetPos()
                if at:
                    distance = min(distance, math.sqrt(sum((x-y)**2 for x, y in zip(origin, at))))
        if prefs['liquid']:
            return self.liquid(origin, direction, distance, prefs) or current
        return current

    def location_lines(self, target, prefs, ctrl=False):
        if not (prefs['position'] or prefs['distance'] or prefs['face']):
            return []
        point = target.address
        if target.entity:
            if not (prefs['position'] or prefs['distance']):
                return []
            point = self.cf.CreatePos(point).GetPos()
        if not point:
            return []
        parts = []
        relative = prefs['position'] and prefs['relative'] and ctrl
        eye = self.location.GetPos() if relative or prefs['distance'] else None
        if prefs['position']:
            coords = tuple(int(math.floor(n)) for n in point)
            if relative and eye:
                delta = tuple(n-int(math.floor(origin)) for n,origin in zip(coords,eye))
                parts.append('§7相对 XYZ §f%d %d %d' % delta)
            else:
                parts.append('§7XYZ §f%d %d %d' % coords)
        if prefs['face'] and not target.entity and target.face in range(6):
            parts.append('§7朝向 §f'+FACES[target.face])
        if prefs['distance']:
            hit = target.hit or (point if target.entity else tuple(a+.5 for a in point))
            if eye:
                length = math.sqrt(sum((a-b)**2 for a,b in zip(eye,hit)))
                parts.append('§7距离 §f%.1f 格' % length)
        return ['  '.join(parts)] if parts else []


class Digging(object):
    def __init__(self):
        self.stop()

    def start(self, player, args, frame):
        if args.get('cancel') or not args.get('pos') or not args.get('blockName'):
            self.stop()
            return
        pos = tuple(int(n) for n in args['pos'])
        block = utf8(args['blockName'])
        aux = args.get('auxValue', 0)
        key = block + (':%d' % aux if aux else '')
        # The client can announce the same block again during a tool change.
        if self.pos == pos and self.key == key and frame - self.since < self.frames:
            return self.retime(player, frame)
        self.pos, self.block, self.key = pos, block, key
        self.since, self.frames = frame, 0.
        if not self.retime(player, frame):
            self.stop()
            return
        return True

    def retime(self, player, frame):
        duration = player.GetPlayerDestroyTotalTime(self.key)
        if not duration or duration <= 0:
            return False
        frames = duration * 30.
        # Preserve the fraction already mined. Only the remaining work uses
        # the new speed, and switching after completion cannot extend the timer.
        elapsed = frame - self.since
        if self.frames and elapsed >= self.frames:
            return True
        if self.frames and frames != self.frames:
            self.since = frame - elapsed * frames / self.frames
        self.frames = frames
        return True

    def stop(self, _=None):
        self.pos = None

    def percent(self, target, now):
        if self.pos is None:
            return 0
        if (target is None or target.address != self.pos or target.name != self.block or
                now - self.since >= self.frames + 4):
            self.stop()
            return 0
        return min(99, max(1, int((now-self.since) * 100 / self.frames)))

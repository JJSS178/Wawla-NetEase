# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Small opt-in adapter for mods exposing their own public storage/work data."""
from WawlaScripts.common.values import MC, clean, number, plain, utf8
from WawlaScripts.server.storage import restricted, summarize

MAX_VALUE = (1 << 63)-1


def gauge(raw, default, unit):
    if not isinstance(raw, dict):
        return None
    value = number(raw.get('value'), None)
    maximum = number(raw.get('max'), None)
    if value is None or maximum is None or not 0 < maximum <= MAX_VALUE or value < 0:
        return None
    if int(maximum) != maximum or int(value) != value:
        return None
    # Encode large counters as decimal text for NetEase's integer bridge.
    return {'value':str(long(min(value, maximum))), 'max':str(long(maximum)),
            'label':plain(clean(raw.get('label'),24)) or default,
            'unit':plain(clean(raw.get('unit'),8)) or unit}


def public_view(raw, sneak, limit=None):
    if not isinstance(raw,dict):
        return None
    state = restricted(raw)
    if state:
        return {'store':{'state': state}}
    out = {}
    if limit != 0 and isinstance(raw.get('items'), (tuple,list)):
        slots = int(number(raw.get('slots'), len(raw['items'])))
        if 0 < slots <= 256:
            out['store'] = summarize([{'Items':raw['items']}], slots, sneak, limit)
    for key, label, unit in (('progress','加工',''), ('energy','储能','FE'), ('fluid','液体','mB')):
        meter = gauge(raw.get(key),label,unit)
        if meter:
            out[key] = meter
    return out or None


class Providers(object):
    def __init__(self):
        self.entries = {}
        self.reported = set()

    def register(self, identifier, callback, entity):
        name = utf8(identifier)
        # Only an explicitly registered non-vanilla identifier can be inspected.
        if (not name or name.startswith(MC) or name.count(':') != 1 or not all(name.split(':')) or
                len(name)>128 or (callback is not None and not callable(callback))):
            return False
        key = (bool(entity), name)
        if callback is None:
            self.entries.pop(key, None)
        else:
            self.entries[key] = callback
        self.reported.discard(key)
        return True

    def read(self, name, address, dim, options):
        entity = isinstance(address,basestring)
        key = (entity, name)
        callback = self.entries.get(key)
        if not callback:
            return None
        try:
            fields = callback(options.player, dim, address, options.sneak)
            return public_view(fields, options.sneak, options.item_limit)
        except (AttributeError, LookupError, TypeError, ValueError, ArithmeticError, RuntimeError, SystemError) as err:
            if key not in self.reported:
                self.reported.add(key)
                print('[Wawla] 扩展信息暂不可用 %s (%s)' % (name, type(err).__name__))

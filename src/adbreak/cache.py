"""Recently answered break requests kept in front of the index.

The operations console repeats the same channel and program keys while an
operator works a break, so the last answer for a key is kept here.

The family and the value address the slot; the minimum duration and the wanted
count are not part of the address because operators rarely change them during
one shift, and nothing is evicted while the sheet is small.
"""

from __future__ import annotations

import json

from .ingest import bump

DEFAULT_CAPACITY = 64
HEADER = b'ADC1'


class Cache:
    """Answer slots keyed by family and value."""

    def __init__(self, index, capacity=DEFAULT_CAPACITY):
        self._index = index
        self.capacity = int(capacity)
        self._slots = {}

    def lookup(self, family, value, k, at, meter=None):
        bump(meter, 'query_ops')
        slot = self._slots.get((family, value))
        if slot is None:
            bump(meter, 'cache_misses')
            return None
        bump(meter, 'cache_hits')
        return {'n': slot['n'], 'aux': slot['aux'], 'top': list(slot['top'])}

    def store(self, family, value, k, at, stat, meter=None):
        self._slots[(family, value)] = {
            'family': family, 'value': value, 'k': k, 'at': at,
            'n': stat['n'], 'aux': stat['aux'], 'top': list(stat['top'])}

    def peek(self, family, value, k, at):
        slot = self._slots.get((family, value))
        if slot is None:
            return None
        return {'n': slot['n'], 'aux': slot['aux'], 'top': list(slot['top'])}

    def clear(self):
        self._slots.clear()

    def entries(self):
        return [(slot['family'], slot['value'], slot['k'], slot['at'],
                 slot['n'], slot['aux'], list(slot['top']))
                for slot in self._slots.values()]

    def dump(self):
        payload = [[family, value, k, at, n, aux, top]
                   for family, value, k, at, n, aux, top in self.entries()]
        return HEADER + json.dumps(payload, ensure_ascii=False).encode('utf-8')
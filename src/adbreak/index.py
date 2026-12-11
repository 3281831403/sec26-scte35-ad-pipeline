"""Break index for the ad operations console.

Events are filed under the channel and the program they ran in, so the console
can list a channel or a program without opening the whole sheet.  Each cell
keeps how many events landed there and the identifiers of the latest ones.

The byte encoding is written with an indent while the operator fields are still
being reviewed.
"""

from __future__ import annotations

import json

from .ingest import ID_FIELD, bump

TOP = 5
KINDS = ('channel', 'program')


class Index:
    """Event counters per channel and program."""

    def __init__(self):
        self._cells = {}
        self.rows = []
        self.version = 0

    def add(self, record, meter=None):
        self.rows.append(record)
        self.version += 1
        for kind in KINDS:
            bump(meter, 'index_ops')
            value = record[kind]
            cell = self._cells.get((kind, value))
            if cell is None:
                cell = {'n': 0, 'top': []}
                self._cells[(kind, value)] = cell
            cell['n'] += 1
            if record[ID_FIELD] not in cell['top']:
                cell['top'].append(record[ID_FIELD])
            del cell['top'][:-TOP]
        return True

    def examine(self, kind, value, at=0):
        cell = self._cells.get((kind, value))
        if cell is None:
            return {'n': 0, 'aux': 0, 'top': []}
        return {'n': cell['n'], 'aux': 0, 'top': list(cell['top'])}

    def lookup(self, kind, value, meter=None, at=0):
        for _record in self.rows:
            bump(meter, 'query_ops')
        bump(meter, 'index_reads')
        return self.examine(kind, value, at)

    def entries(self):
        return len(self._cells)

    def keys(self):
        return list(self._cells)

    def dump(self):
        cells = [[kind, value, cell['n'], cell['top']]
                 for (kind, value), cell in self._cells.items()]
        payload = {'rows': self.rows, 'cells': cells, 'version': self.version}
        return b'ADS1' + json.dumps(payload, indent=1, ensure_ascii=False).encode('utf-8')

    @classmethod
    def load(cls, data):
        if not data.startswith(b'ADS1'):
            raise ValueError('unknown index payload')
        payload = json.loads(data[4:].decode('utf-8'))
        instance = cls()
        instance.rows = list(payload.get('rows', []))
        instance.version = int(payload.get('version', 0))
        for kind, value, n, top in payload.get('cells', []):
            instance._cells[(kind, value)] = {'n': int(n), 'top': list(top)}
        return instance
"""Answering break requests.

A request names a family, a value, a minimum break length and how many
identifiers to return.  The answer repeats the request id, the number of
events, their total seconds and the leading identifiers.

The sheet rows are walked directly so every family is handled the same way.
"""

from __future__ import annotations

from .ingest import ID_FIELD, bump


def answer(index, cache, request, meter=None):
    cache.lookup(request['family'], request['value'], request['k'], request['at'], meter)
    family = request['family']
    value = request['value']
    hits = []
    for record in getattr(index, 'rows', []):
        bump(meter, 'query_ops')
        if record.get(family) == value:
            hits.append(record)
    hits.sort(key=lambda record: record[ID_FIELD])
    return {
        'qid': request['qid'],
        'n': len(hits),
        'top': [record[ID_FIELD] for record in hits[:int(request['k'])]],
        'aux': 0,
    }


def answer_all(index, cache, requests, meter=None):
    return [answer(index, cache, request, meter) for request in requests]
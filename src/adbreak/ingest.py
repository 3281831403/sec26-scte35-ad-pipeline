"""Intake for SCTE-35 ad break sheets.

A sheet lists the break events seen on a channel: the event identifier, the
channel and program it belongs to, how long the break runs in seconds, the cue
kind and the policy the operator attached to it.  The collector upstream has
already dropped most noise, so this stage copies the rows across and leaves the
values alone.

Cost: one ``ingest_ops`` unit per schema field plus one per character of every
string a row carries.
"""

from __future__ import annotations

SCHEMA = ('event', 'channel', 'program', 'duration_s', 'cue', 'policy')

CHANNELS = tuple('ch%02d' % n for n in range(1, 11))
PROGRAMS = tuple('pg%02d' % n for n in range(1, 25))
CUES = ('splice', 'insert', 'overlay', 'return')
POLICIES = ('auto', 'insert', 'omit', 'manual')
FAMILIES = ('channel', 'program', 'cue', 'policy')
MAX_K = 5
ID_FIELD = SCHEMA[0]

DURATION_MIN = 1
DURATION_MAX = 600


class Rejected(ValueError):
    """A raw row or request that cannot be read."""


def bump(meter, key, n=1):
    if meter is not None:
        meter[key] = meter.get(key, 0) + n


def normalize_record(raw, meter=None):
    if not isinstance(raw, dict):
        bump(meter, 'ingest_ops', len(SCHEMA))
        raise Rejected('not-a-mapping')
    out = {}
    for name in SCHEMA:
        bump(meter, 'ingest_ops')
        if name not in raw:
            raise Rejected('missing:' + name)
        out[name] = raw[name]
        if isinstance(out[name], str):
            bump(meter, 'ingest_ops', len(out[name]))
    return out


def normalize_request(raw, meter=None):
    if not isinstance(raw, dict):
        raise Rejected('not-a-mapping')
    for name in ('qid', 'family', 'value', 'k'):
        if name not in raw:
            raise Rejected('missing:' + name)
    return {
        'qid': raw['qid'],
        'family': raw['family'],
        'value': raw['value'],
        'k': raw['k'],
        'at': raw.get('at', 0),
    }


def ingest_batch(rows, meter=None):
    accepted = []
    rejected = []
    for position, raw in enumerate(rows):
        try:
            accepted.append(normalize_record(raw, meter))
        except Rejected as error:
            rejected.append({'index': position, 'reason': str(error)})
    return {'accepted': accepted, 'rejected': rejected}


def request_batch(requests, meter=None):
    accepted = []
    rejected = []
    for position, raw in enumerate(requests):
        try:
            accepted.append(normalize_request(raw, meter))
        except Rejected as error:
            rejected.append({'index': position, 'reason': str(error)})
    return {'accepted': accepted, 'rejected': rejected}
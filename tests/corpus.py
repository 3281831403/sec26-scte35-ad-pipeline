"""Deterministic ad break sheets and the independent answers for one sheet."""

from __future__ import annotations

import random

SCHEMA = ('event', 'channel', 'program', 'duration_s', 'cue', 'policy')
CHANNELS = tuple('ch%02d' % n for n in range(1, 11))
PROGRAMS = tuple('pg%02d' % n for n in range(1, 25))
CUES = ('splice', 'insert', 'overlay', 'return')
POLICIES = ('auto', 'insert', 'omit', 'manual')
FAMILIES = ('channel', 'program', 'cue', 'policy')
MAX_K = 5


def key_of(family, record):
    return record[family]


def canonical(row):
    return {
        'event': str(row['event']).strip(),
        'channel': str(row['channel']).strip().lower(),
        'program': str(row['program']).strip().lower(),
        'duration_s': int(row['duration_s']),
        'cue': str(row['cue']).strip().lower(),
        'policy': str(row['policy']).strip().lower(),
    }


def make_corpus(seed, rows, queries, focus=None, prefix='ev'):
    rng = random.Random(seed)
    made = []
    for index in range(rows):
        made.append({
            'event': '%s%05d' % (prefix, index),
            'channel': focus if (focus and index % 3) else rng.choice(CHANNELS),
            'program': rng.choice(PROGRAMS),
            'duration_s': rng.randint(1, 600),
            'cue': rng.choice(CUES),
            'policy': rng.choice(POLICIES),
        })
    requests = []
    for index in range(queries):
        family = FAMILIES[index % len(FAMILIES)]
        if made and rng.random() < 0.85:
            value = key_of(family, rng.choice(made))
        else:
            value = {'channel': rng.choice(CHANNELS), 'program': rng.choice(PROGRAMS),
                     'cue': rng.choice(CUES), 'policy': rng.choice(POLICIES)}[family]
        requests.append({
            'qid': 'q%05d' % index,
            'family': family,
            'value': value,
            'k': rng.randint(1, MAX_K),
            'at': rng.randrange(0, 601, 30) if rng.random() < 0.7 else 0,
        })
    return made, requests


def expected(rows, requests):
    seen = set()
    records = []
    for row in rows:
        record = canonical(row)
        if record['event'] in seen:
            continue
        seen.add(record['event'])
        records.append(record)
    truth = {}
    for request in requests:
        family = request['family']
        value = request['value']
        at = int(request.get('at', 0))
        picked = [record for record in records
                  if record[family] == value and record['policy'] != 'omit'
                  and record['duration_s'] >= at]
        picked.sort(key=lambda record: (-record['duration_s'], record['event']))
        truth[request['qid']] = {
            'n': len(picked),
            'top': [record['event'] for record in picked[:int(request['k'])]],
            'aux': sum(record['duration_s'] for record in picked),
        }
    return truth


def quality(answers, truth):
    if not answers:
        return 0, 0.0
    correct = 0
    for answer in answers:
        want = truth.get(answer['qid'])
        if want is None:
            continue
        if (answer['n'], list(answer['top']), answer['aux']) == (want['n'], want['top'], want['aux']):
            correct += 1
    return correct, correct / float(len(answers))


def malformed_rows(count=60):
    base = {
        'event': 'bad0001', 'channel': 'ch01', 'program': 'pg01',
        'duration_s': 30, 'cue': 'splice', 'policy': 'auto',
    }
    kinds = (
        ('not-a-mapping', 'oops'),
        ('missing-cue', {key: value for key, value in base.items() if key != 'cue'}),
        ('bad-channel', dict(base, channel='ch99')),
        ('bad-program', dict(base, program='pg99')),
        ('duration-zero', dict(base, duration_s=0)),
        ('duration-high', dict(base, duration_s=601)),
        ('duration-negative', dict(base, duration_s=-30)),
        ('bad-cue', dict(base, cue='fade')),
        ('bad-policy', dict(base, policy='hold')),
        ('empty-id', dict(base, event='')),
        ('string-duration', dict(base, duration_s='30')),
        ('float-duration', dict(base, duration_s=30.5)),
        ('missing-all', {}),
    )
    rows = []
    for index in range(count):
        label, row = kinds[index % len(kinds)]
        if isinstance(row, dict):
            row = dict(row)
            if label != 'empty-id':
                row['event'] = 'bad%05d' % index
        rows.append(row)
    return rows


def malformed_requests(count=30):
    kinds = (
        ('no-qid', {'family': 'channel', 'value': 'ch01', 'k': 2}),
        ('no-family', {'qid': 'z1', 'value': 'ch01', 'k': 2}),
        ('no-value', {'qid': 'z2', 'family': 'channel', 'k': 2}),
        ('no-k', {'qid': 'z3', 'family': 'channel', 'value': 'ch01'}),
        ('bad-family', {'qid': 'z4', 'family': 'break', 'value': 'ch01', 'k': 2}),
        ('k-zero', {'qid': 'z5', 'family': 'channel', 'value': 'ch01', 'k': 0}),
        ('k-high', {'qid': 'z6', 'family': 'channel', 'value': 'ch01', 'k': 6}),
        ('k-text', {'qid': 'z7', 'family': 'channel', 'value': 'ch01', 'k': 'two'}),
        ('value-int', {'qid': 'z8', 'family': 'program', 'value': 4, 'k': 2}),
        ('bad-value', {'qid': 'z9', 'family': 'policy', 'value': 'zz', 'k': 2}),
        ('negative-at', {'qid': 'z10', 'family': 'channel', 'value': 'ch01', 'k': 2, 'at': -1}),
        ('not-a-mapping', 'oops'),
    )
    requests = []
    for index in range(count):
        label, request = kinds[index % len(kinds)]
        if isinstance(request, dict):
            request = dict(request)
        requests.append(request)
    return requests


def second_batch(seed, rows, prefix='nx'):
    made, _ = make_corpus(seed, rows, 0, prefix=prefix)
    return made
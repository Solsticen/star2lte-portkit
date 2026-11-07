"""ABX v0 event-preserving reader/writer for a specific missing donor package.

Wire constants: AOSP frameworks/libs/modules-utils BinaryXmlSerializer.java.
No other job, value type or opaque payload is changed.
"""
from pathlib import Path
import hashlib, json, struct

R = Path('outputs/debug-20261006/phonefarm-consistency')

def read_events(data):
    assert data[:4] == b'ABX\0'
    offset = 4
    pool = []
    def take(n):
        nonlocal offset
        value = data[offset:offset+n]
        assert len(value) == n
        offset += n
        return value
    def utf():
        head = take(2)
        return head + take(int.from_bytes(head, 'big'))
    def intern():
        index = int.from_bytes(take(2), 'big')
        if index == 65535:
            value = utf()[2:]
            if len(pool) < 65535:
                pool.append(value)
            return value
        return pool[index]
    events = []
    while offset < len(data):
        token = take(1)[0]
        event, kind = token & 15, token >> 4
        if event in (2, 3):
            assert kind == 3
            events.append((token, intern(), None))
        elif event == 15:
            name = intern()
            if kind == 3: value = intern()
            elif kind in (2, 4, 5): value = utf()
            elif kind in (6, 7, 10): value = take(4)
            elif kind in (8, 9, 11): value = take(8)
            elif kind in (1, 12, 13): value = b''
            else: raise ValueError(('Unsupported ABX attribute type', kind))
            events.append((token, name, value))
        elif event in (0, 1):
            assert kind == 1
            events.append((token, None, None))
        elif event in (4, 5, 6, 7, 8, 9, 10):
            assert kind in (1, 2)
            events.append((token, None, utf() if kind == 2 else b''))
        else: raise ValueError(('Unsupported event', event))
    assert events[-1][0] == 0x11
    return events

def write_events(events):
    out = bytearray(b'ABX\0')
    pool = {}
    def intern(value):
        if value in pool: out.extend(struct.pack('>H', pool[value]))
        else:
            out.extend(b'\xff\xff' + struct.pack('>H', len(value)) + value)
            if len(pool) < 65535: pool[value] = len(pool)
    for token, name, value in events:
        event, kind = token & 15, token >> 4
        out.append(token)
        if event in (2, 3): intern(name)
        elif event == 15:
            intern(name)
            if kind == 3: intern(value)
            else: out.extend(value)
        elif event not in (0, 1): out.extend(value)
    result = bytes(out)
    assert read_events(result) == events
    return result

def attribute_text(event):
    token, name, value = event
    kind = token >> 4
    if kind == 3: return value.decode('utf-8')
    if kind == 2: return value[2:].decode('utf-8')
    if kind in (6, 7): return str(int.from_bytes(value, 'big', signed=True))
    if kind in (8, 9): return str(int.from_bytes(value, 'big', signed=True))
    if kind in (12, 13): return str(kind == 12)
    return '<opaque>'

if __name__ == '__main__':
    source = R/'jobs_1000-before.xml'
    original = source.read_bytes()
    events = read_events(original)
    remove = set()
    removed = []
    for i, event in enumerate(events):
        if event[0] & 15 != 2 or event[1] != b'job': continue
        attributes = {}
        j = i + 1
        while events[j][0] & 15 == 15:
            attributes[events[j][1].decode()] = attribute_text(events[j])
            j += 1
        if attributes.get('package') != 'com.samsung.android.svcagent': continue
        assert attributes.get('sourcePackageName') == 'com.samsung.android.svcagent'
        assert attributes.get('uid') == '1000' and attributes.get('sourceUserId') == '0'
        depth = 1
        while depth:
            token = events[j][0] & 15
            if token == 2: depth += 1
            if token == 3: depth -= 1
            j += 1
        remove.update(range(i, j))
        removed.append(attributes)
    assert removed, 'No matching orphan job; do not write a candidate'
    remaining = [event for i, event in enumerate(events) if i not in remove]
    candidate = write_events(remaining)
    (R/'jobs_1000-without-missing-svcagent.abx').write_bytes(candidate)
    report = {'before_sha256': hashlib.sha256(original).hexdigest(),
              'after_sha256': hashlib.sha256(candidate).hexdigest(),
              'removed_jobs': removed, 'preserved_events': len(remaining),
              'validation': 'All retained typed events and opaque values byte-identical after roundtrip',
              'status': 'REVIEW_ONLY_NOT_INSTALLED'}
    (R/'orphan-jobs-review.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))

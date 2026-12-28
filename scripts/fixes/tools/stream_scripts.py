"""CVE-2026-113949: the stream scripts that WebCore carries as text no longer read their own results through a page's objects

The scripts took their results apart through Array.prototype[Symbol.iterator] and wrote into objects that inherit from
Object.prototype. A page can replace both and so get hold of internal objects. Every script keeps its length."""
import re

EMPTY = '{ __proto__: null }'

# what the scripts return can still be taken apart, but only with an iterator of its own
THREE_RESULTS = '''const r = { __proto__: null };
let i = 0;
r.@@iterator = () => ({ __proto__: null, next: () => ({ __proto__: null, done: ++i > 3, value: i < 2 ? t : i < 4 ? s[i - 2] : @undefined }) });
return r;'''
TWO_RESULTS = '''const r = { __proto__: null };
let i = 0;
r.@@iterator = () => ({ __proto__: null, next: () => ({ __proto__: null, done: ++i > 2, value: i < 2 ? branch1 : i < 3 ? branch2 : @undefined }) });
return r;'''

INITIALIZE = 'const [readable, writable] = @initializeTransformStream(', 'const s = @initializeTransformStream('
TRANSFORM = [
    ('const [transform, readable, writable] = @createTransformStream(', 'const s = @createTransformStream('),
    ('Transform", transform);', 'Transform", s[0]);'),
    ('"readable", readable);', '"readable", s[1]);'),
    ('"writable", writable);', '"writable", s[2]);'),
]

# the text that tells a script from the others, and what changes in it; the short names at the end of a list make room
SCRIPTS = {
    'return [internalTransformStream, readable, writable];': [
        ('let transformerDict = { };', f'let transformerDict = {EMPTY};'),
        INITIALIZE,
        ('return [internalTransformStream, readable, writable];', THREE_RESULTS),
        ('internalTransformStream', 't'),
        ('startPromiseCapability', 'p'),
    ],
    'return [stream, readable, writable];': [
        INITIALIZE,
        ('return [stream, readable, writable];', 'return [stream, s[0], s[1]];'),
    ],
    'teeState.cancelPromiseCapability = @newPromiseCapability(@Promise);': [
        ('const teeState = {\n', 'const teeState = {\n__proto__: null,\n'),
        ('return [branch1, branch2];', TWO_RESULTS),
        ('branch1Source', 'a'),
        ('branch2Source', 'b'),
        ('teeState', 't'),
        ('pullFunction', 'p'),
    ],
    'const underlyingSinkDict = { };': [
        ('const underlyingSinkDict = { };', f'const underlyingSinkDict = {EMPTY};'),
        ('highWaterMark', 'h'),
    ],
    '"CompressionStreamTransform", transform);': TRANSFORM,
    '"DecompressionStreamTransform", transform);': TRANSFORM,
    '"textDecoderStreamTransform", transform);': TRANSFORM,
    '"textEncoderStreamTransform", transform);': TRANSFORM,
}


def scripts(data):
    """(offset, text) of every script in the file; each starts with a function in brackets and ends with })"""
    for start in re.finditer(rb'\((?:async )?function \(', data):
        limit = start.start() + 20000
        zero, end = data.find(b'\0', start.start(), limit), data.find(b'})\n', start.start(), limit)
        if end > 0 and (zero < 0 or end < zero):
            yield start.start(), data[start.start():end + 3].decode('latin1')


def changed(script, changes):
    result = script
    for old, new in changes:
        assert old in result, f'a script lacks {old}'
        result = result.replace(old, new)

    room = len(script) - len(result)
    assert room >= 0, f'a script is {-room} letters too long'
    last_line = result.rindex('\n', 0, result.rindex('})\n'))
    return result[:last_line] + ' ' * room + result[last_line:]


def fix(data):
    done = dict.fromkeys(SCRIPTS, 0)
    for offset, script in list(scripts(bytes(data))):
        for mark, changes in SCRIPTS.items():
            if mark in script:
                data[offset:offset + len(script)] = changed(script, changes).encode('latin1')
                done[mark] += 1

    assert len(set(done.values())) == 1 and all(done.values()), 'a script is missing'

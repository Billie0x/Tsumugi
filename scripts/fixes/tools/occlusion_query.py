"""WebKit bug 314398: a WebGL occlusion query is always forgotten when it is deleted

ContextMtl keeps a pointer to the active query. When a query never got a place for its result, because memory ran out, two early
exits skipped the clean-up, and the pointer stayed behind after the query was freed:
    ContextMtl::onOcclusionQueryDestroy   ldr w8, [x2, #0x10]; cbz w8, end; mov x19, x2; mov x20, x0; ldr x8, [x0, #n]; cmp x8, x2
    QueryMtl::onDestroy                   ldr w8, [x0, #0x10]; cbz w8, next; ldr x0, [x1, #n]; mov x2, x19; bl onOcclusionQueryDestroy
Without the two branches the clean-up always runs. What it calls copes with an empty list."""
from instructions import call_distance, code_segments, is_call, remove

SAVE_REGISTERS, SIGN_RETURN = 0xA9BE4FF4, 0xD503237F


def is_exit(word):
    return word & 0xFF00001F == 0x34000008


def query_destroyed(code):
    """(place of the branch, address of the function)"""
    words = code.words
    for index in range(6, len(words) - 8):
        if words[index] != 0xB9401048 or not is_exit(words[index + 1]):
            continue
        if list(words[index + 2:index + 4]) != [0xAA0203F3, 0xAA0003F4]:
            continue
        if words[index + 4] & 0xFFC003FF != 0xF9400008 or words[index + 5] != 0xEB02011F:
            continue

        start = next(place for place in range(index - 1, index - 6, -1) if words[place] == SAVE_REGISTERS)
        start -= words[start - 1] == SIGN_RETURN
        yield code.offset + 4 * (index + 1), code.address + 4 * start


def query_deleted(code):
    """(place of the branch, address of the function it calls)"""
    words = code.words
    for index in range(4, len(words) - 8):
        if words[index] != 0xB9401008 or words[index + 1] != 0x34000088:
            continue
        if words[index + 2] & 0xFFC003FF == 0xF9400020 and words[index + 3] == 0xAA1303E2 and is_call(words[index + 4]):
            yield code.offset + 4 * (index + 1), code.address + 4 * (index + 4 + call_distance(words[index + 4]))


def fix(data):
    segments = list(code_segments(data))
    destroyed = [place for code in segments for place in query_destroyed(code)]
    assert len(destroyed) == 1, 'onOcclusionQueryDestroy is not there exactly once'

    offset, function = destroyed[0]
    deleted = [place for code in segments for place, called in query_deleted(code) if called == function]
    assert len(deleted) == 1, 'onDestroy is not there exactly once'

    remove(data, offset)
    remove(data, deleted[0])

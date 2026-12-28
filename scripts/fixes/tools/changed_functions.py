"""tells which functions of a source file came out differently after an edit"""
import re, struct
from object_file import ADDEND, CALL, EMPTY_KINDS, UNNAMED

# constants and tables that have no name of their own, so what counts is what they hold
NAMELESS = ('l_', 'lC', 'LOS_LOG', '_OBJC_SELECTOR_REFERENCES_', '_OBJC_CLASSLIST_')
LOG_POSITION = re.compile(rb'^(?:original|fixed)(/\S+) \d+: ')


def meaning(file, name, seen=()):
    """the code of a function, or the content of a constant, with every address replaced by what it leads to"""
    section, start, end = file.body(name)
    if section.flags & 0xFF in EMPTY_KINDS:
        return 'empty', end - start

    body = bytearray(file.bytes_between(section, start, end))
    references = []
    for offset, relocation in file.references(name):
        if relocation.kind == ADDEND:
            references.append((offset, relocation.kind, relocation.symbol))
            continue

        target = file.symbols[relocation.symbol].name
        if target.startswith(('lJTI', 'ltmp')):
            target = target[:4]
        elif target.startswith(NAMELESS) and target in file.defined and target not in seen:
            target = meaning(file, target, seen + (target,))
            if target[0] != 'empty':
                target = LOG_POSITION.sub(rb'\1: ', target[0]), target[1]
        else:
            target = re.sub(r'\$_\d+', '$_', target)
        references.append((offset, relocation.kind, target))

    forget_line_numbers(body, references)
    return bytes(body), tuple(references)


def forget_line_numbers(body, references):
    """a failed check reports its line, which is a constant that is set right before the call"""
    for offset, kind, target in references:
        if kind != CALL or not isinstance(target, str) or 'WTFCrashWithInfo' not in target:
            continue
        for place in range(max(0, offset - 40), offset, 4):
            word, = struct.unpack_from('<I', body, place)
            if word & 0x7F800000 in (0x52800000, 0x72800000):
                struct.pack_into('<I', body, place, word & ~(0xFFFF << 5))


def changed_functions(before, after):
    old = set(before.functions())
    unnamed = {meaning(before, name) for name in old if UNNAMED.search(name)}

    for name in after.functions():
        if UNNAMED.search(name):
            if meaning(after, name) not in unnamed:
                yield name
        elif name in old and meaning(before, name) != meaning(after, name):
            yield name

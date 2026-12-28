"""usage: check_pointers.py LIBRARY WORK WEBRTC   compares how our code signs and checks pointers on A12 and newer with Apple's libraries

A signed pointer carries a number that stands for its type or its method. A wrong one stops the process, so every kind of
signature in our code and data should be one that Apple's WebCore, WebKit, ANGLE or WebRTC uses too. For a method, its place
in the table of the class has to match as well. WEBRTC is the converted arm64e file.

The run stops at a difference that functions/checked-pointers.txt doesn't have."""
import collections, struct, sys
from add_functions import FunctionAdder, read_list
from converted_library import ConvertedLibrary
from find_functions import short
from object_file import SIGNED

KEYS = 'IA', 'IB', 'DA', 'DB'
SIGN_OR_CHECK = {0xDAC10000 | index << 10: KEYS[index % 4] for index in range(8)}
CALL_OR_JUMP = {0xD73F0800: 'IA', 0xD73F0C00: 'IB', 0xD71F0800: 'IA', 0xD71F0C00: 'IB'}
WITHOUT_REGISTERS = 0xFFFFFC00
COPY_REGISTER = 0xAA0003E0

Use = collections.namedtuple('Use', 'key number by_address place')


def words_of(data):
    return struct.unpack(f'<{len(data) // 4}I', data[:len(data) // 4 * 4])


def table_place(words, call):
    """where in the table of a class the address of this call was read from"""
    register = words[call] >> 5 & 31
    for word in reversed(words[max(0, call - 12):call]):
        if word & 31 != register:
            continue
        if word & 0xFFE00C00 == 0xF8400C00:
            return word >> 12 & 0x1FF
        if word & 0xFFC00000 == 0xF9400000:
            return (word >> 10 & 0xFFF) * 8
        return None


def uses_in_code(words):
    """every instruction that signs, checks or calls a pointer with a number"""
    for index, word in enumerate(words):
        by_address = word & 0xFFE00000 == 0xF2E00000
        if not by_address and word & 0xFFE00000 not in (0x52800000, 0xD2800000):
            continue

        register, number = word & 31, word >> 5 & 0xFFFF
        for later in range(index + 1, min(index + 10, len(words))):
            if words[later] & 0xFFE0FFFF == COPY_REGISTER | register:
                break

            key = SIGN_OR_CHECK.get(words[later] & WITHOUT_REGISTERS)
            if key and words[later] >> 5 & 31 == register:
                yield Use(key, number, by_address, None)
                break

            key = CALL_OR_JUMP.get(words[later] & WITHOUT_REGISTERS)
            if key and words[later] & 31 == register:
                yield Use(key, number, by_address, table_place(words, later))
                break


def use_in_data(pointer):
    return Use(KEYS[pointer >> 49 & 3], pointer >> 32 & 0xFFFF, bool(pointer >> 48 & 1), None)


class AppleUses:
    def __init__(self, libraries):
        self.in_code, self.in_data = set(), set()
        self.places = collections.defaultdict(set)
        for library in libraries:
            self.read(library)

    def read(self, library):
        for segment in library.segments:
            content = library.read(segment.address, segment.file_size)
            if segment.name == '__TEXT':
                self.read_code(words_of(content))
            elif segment.name.startswith(('__DATA', '__AUTH')):
                pointers = struct.unpack(f'<{len(content) // 8}Q', content[:len(content) // 8 * 8])
                self.in_data.update(use_in_data(pointer) for pointer in pointers if pointer >> 63)

    def read_code(self, words):
        for use in uses_in_code(words):
            self.in_code.add(use._replace(place=None))
            if use.by_address and use.place is not None:
                self.places[use.number].add(use.place)


def check(adder, apple):
    """(what is different, in which piece of ours)"""
    for piece in adder.pieces.values():
        for use in uses_in_code(words_of(piece.data)) if piece.is_code else ():
            known = apple.places.get(use.number)
            if use._replace(place=None) not in apple.in_code:
                yield f'code {use.key} {use.number:#x}', piece
            elif use.by_address and use.place is not None and known and use.place not in known:
                yield f'place {use.number:#x} {use.place:#x}', piece

        for reference in piece.references:
            if reference[1] == SIGNED:
                use = use_in_data(struct.unpack_from('<Q', piece.data, reference[0])[0])
                if use not in apple.in_data:
                    yield f'data {use.key} {use.number:#x}', piece


if __name__ == '__main__':
    library, work, webrtc = sys.argv[1:]
    libraries = {}
    for name in 'WebCore', 'WebKit', 'ANGLE':
        libraries[name] = ConvertedLibrary(f'{work}/converted/16/Tsumugi{name}.arm64e.dylib', f'{work}/names/16/{name}-arm64e.txt')

    apple = AppleUses([*libraries.values(), ConvertedLibrary(webrtc)])
    adder = FunctionAdder(library, 'arm64e', libraries[library], f'{work}/objects')
    adder.collect()

    counted = collections.Counter(use.place is not None for piece in adder.pieces.values() if piece.is_code for use in uses_in_code(words_of(piece.data)))
    print(f'{library}: {sum(counted.values())} signed uses in our code, {counted[True]} of them through a table')

    checked = {' '.join(line[:3]) for line in read_list('checked-pointers.txt')}
    different = [(kind, piece) for kind, piece in check(adder, apple) if kind not in checked]
    for kind, piece in different:
        print(f'  {kind}  {short(piece.name)}  [{piece.path}]')
    if different:
        raise SystemExit(f'{len(different)} signatures that Apple\'s libraries don\'t have')

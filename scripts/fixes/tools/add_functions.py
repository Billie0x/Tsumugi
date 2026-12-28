"""usage: add_functions.py LIBRARY CHIP NAMES OBJECTS IN OUT   puts our compiled functions into one of Apple's converted libraries

functions/LIBRARY-CHIP.txt says what to take. Every line has a word, a symbol and the source file the symbol comes from:
    replace   our version of an Apple function; Apple's first instruction becomes a jump to it
    own       our copy of something that Apple's file has in another form, such as a helper that takes other arguments
    helper    something our code needs and Apple's file has no separate copy of
Whatever else our code refers to is looked up by name, in Apple's file first and then in the same object file.

The new code goes into the section __tsumugi_fixes, which the converter leaves empty at the end of __TEXT, because newer chips
run code from one segment only. Pointers and constants go into a segment of their own before __LINKEDIT. A name that is missing
or that Apple's file uses twice stops the run."""
import fnmatch, os, struct, sys
from converted_library import ConvertedLibrary, FIXUPS, SEGMENT, align
from object_file import (ABSOLUTE, ADDEND, CALL, ObjectFile, PAGE, PAGE_OFFSET, SIGNED, SLOT_PAGE,
                         SLOT_PAGE_OFFSET, SUBTRACT, UNNAMED)

LISTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'functions')
SEGMENT_NAME = b'__TSUMUGI_FIX_D'
FILE_PAGE = 0x4000

# our source calls Apple's own version of a function it replaces by this prefix
ORIGINAL = '__TsumugiOriginal'

SIGN_RETURN, SAVE_FRAME, SET_FRAME, LOAD_FRAME = 0xD503237F, 0xA9BE7BFD, 0x910003FD, 0xA8C27BFD
RETURN, SIGNED_RETURN = 0xD65F03C0, 0xD65F0FFF
JUMP, JUMP_AND_LINK = 0x14000000, 0x94000000

# Apple's libraries call the final version of these directly
FINAL_NAMES = {
    '_memcpy': '__platform_memmove',
    '_memmove': '__platform_memmove',
    '_memcmp': '__platform_memcmp',
    '_memset': '__platform_memset',
    '_strlen': '__platform_strlen',
    '_bzero': '__platform_bzero',
    '_memchr': '__platform_memchr',
}


def read_list(name):
    path = f'{LISTS}/{name}'
    if not os.path.exists(path):
        return []

    lines = (line.split('#')[0].split() for line in open(path))
    return [line for line in lines if line]


def moved_arguments():
    """symbol -> [(register, the register that has its value, whether an address is wanted)]"""
    moves = {}
    for symbol, *changes in read_list('moved-arguments.txt'):
        pairs = (change.split('=') for change in changes)
        moves[symbol] = [(int(to[1:]), int(source.lstrip('&x')), source[0] == '&') for to, source in pairs]

    return moves


def with_distance(word, distance):
    """a jump or call that leads DISTANCE bytes further"""
    assert abs(distance) < 1 << 27, 'too far away'
    return word & 0xFC000000 | distance >> 2 & 0x3FFFFFF


def with_page(word, address, target):
    pages = (target >> 12) - (address >> 12)
    assert -1 << 20 <= pages < 1 << 20, 'too far away'
    return word & 0x9F00001F | (pages & 3) << 29 | (pages >> 2 & 0x7FFFF) << 5


def with_page_offset(word, target):
    offset, shift = target & 0xFFF, 0
    if word & 0x3B000000 == 0x39000000:
        shift = 4 if word >> 26 & 1 and word >> 23 & 1 else word >> 30
    assert offset % (1 << shift) == 0, 'not aligned'
    return word & ~(0xFFF << 10) | offset >> shift << 10


class Piece:
    """a function or a piece of data that goes into the library, and what it refers to"""

    def __init__(self, name, path, section, data, alignment, distance):
        self.name = name
        self.path = path
        self.is_code = section.name == '__text' if section else True
        self.in_text = section.segment == '__TEXT' if section else True
        self.data = bytearray(data)
        self.alignment = alignment
        self.distance = distance
        self.references = []
        self.address = None

    @property
    def needs_pointers(self):
        return any(kind in (ABSOLUTE, SIGNED) for _, kind, *_ in self.references)


class FunctionAdder:
    def __init__(self, name, chip, library, objects):
        self.library = library
        self.objects = objects
        self.chip = chip
        self.loaded = {}

        self.moved = moved_arguments()
        self.allowed_data = [line[0] for line in read_list('new-data.txt')]
        self.import_models = {line[0]: line[1] for line in read_list('new-imports.txt')}
        self.selectors = library.selectors()

        self.pieces, self.parents, self.current = {}, {}, None
        self.slots, self.stubs = {}, {}
        self.import_numbers = {(entry.name, entry.addend): number for number, entry in enumerate(library.imports)}
        self.imported = {entry.name: entry for entry in reversed(library.imports)}
        self.new_imports = []
        self.missing, self.unexpected_data = {}, []

        lines = read_list(f'{name}-{chip}.txt')
        self.replaced = [symbol for word, symbol, _ in lines if word == 'replace']
        self.sources = {symbol: source for _, symbol, source in lines}

    def object(self, source):
        if source not in self.loaded:
            self.loaded[source] = ObjectFile(f'{self.objects}/{self.chip}/{source}.o')
            self.loaded[source].source = source
        return self.loaded[source]

    def collect(self):
        """takes every function on the list with everything it needs"""
        for symbol in self.replaced:
            if not self.library.only_name(symbol):
                raise SystemExit(f"Apple's file has no function, or more than one, called {symbol}")
            self.take(self.object(self.sources[symbol]), symbol)

    def is_local(self, symbol):
        return symbol.startswith(('l', 'L', '__unnamed')) or bool(UNNAMED.search(symbol))

    def path_here(self):
        names, key = [], self.current
        while key and len(names) < 5:
            names.append(self.pieces[key].name)
            key = self.parents[key]
        return '  <  '.join(names)

    def take(self, file, symbol):
        key = (file.source, symbol) if self.is_local(symbol) else symbol
        if key in self.pieces:
            return key

        section, start, end = file.body(symbol)
        self.check_section(section, symbol)
        alignment = max(4 if section.name == '__text' else 1, section.alignment)
        piece = Piece(symbol, file.source, section, file.bytes_between(section, start, end), alignment, (start - section.address) % alignment)
        self.pieces[key], self.parents[key] = piece, self.current
        self.note_new_data(section, symbol, key)

        before, self.current = self.current, key
        self.read_references(file, symbol, piece)
        self.current = before
        return key

    def check_section(self, section, symbol):
        if section.name == '__objc_classrefs':
            return
        if section.name in ('__thread_vars', '__mod_init_func') or section.name.startswith('__objc'):
            raise SystemExit(f'cannot move {section.name} data: {symbol}')

    def note_new_data(self, section, symbol, key):
        """writable data would be a second copy of something Apple's file shares, unless new-data.txt says it is ours"""
        if section.segment == '__TEXT' or section.name in ('__const', '__cfstring', '__objc_classrefs'):
            return
        if not any(fnmatch.fnmatchcase(symbol, pattern) for pattern in self.allowed_data):
            self.unexpected_data.append(f'{section.name} {symbol}  <  {self.pieces[self.parents[key]].name if self.parents[key] else ""}')

    def read_references(self, file, symbol, piece):
        addend, subtracted = 0, None
        for offset, relocation in file.references(symbol):
            if relocation.kind == ADDEND:
                addend = (relocation.symbol ^ 0x800000) - 0x800000
                continue
            if not relocation.named:
                raise SystemExit(f'a reference without a name in {symbol}')

            target = file.symbols[relocation.symbol]
            if relocation.kind == SUBTRACT:
                subtracted = target
            elif relocation.kind == ABSOLUTE and subtracted:
                places = self.target(file, target), self.target(file, subtracted)
                piece.references.append((offset, SUBTRACT, *places, relocation.length))
                subtracted = None
            else:
                piece.references.append((offset, relocation.kind, self.target(file, target), addend, relocation.length))
                addend = 0

    def target(self, file, symbol):
        """where a name leads: ('piece', key), ('apple', address) or ('import', name)"""
        name, here = symbol.name, symbol.name in file.defined
        if name == '___dso_handle':
            return 'apple', self.library.base
        if name.startswith(ORIGINAL):
            return 'piece', self.take_original(name)
        if self.sources.get(name) and name in self.replaced:
            return 'piece', self.take(self.object(self.sources[name]), name)
        if here and file.section_of(name).name == '__objc_selrefs':
            return 'apple', self.selector(file, name)

        if here and self.is_local(name):
            if name.startswith('ltmp'):
                name = self.real_name(file, name)
            return 'piece', self.take(file, name)
        if name in self.sources:
            return 'piece', self.take(self.object(self.sources[name]), name)
        if self.library.only_name(name):
            return 'apple', self.library.names[name]
        if here:
            return 'piece', self.take(file, name)

        final = FINAL_NAMES.get(name)
        if final in self.imported:
            return 'import', final
        if name in self.imported or self.import_models.get(name) in self.imported:
            return 'import', name
        return self.find_missing(name)

    def find_missing(self, name):
        self.missing.setdefault(name, self.path_here())
        return 'import', name

    def selector(self, file, name):
        _, reference = next(file.references(name))
        target = file.symbols[reference.symbol]
        section = file.sections[target.section - 1]
        offset = section.offset + target.address - section.address
        method = file.data[offset:file.data.index(b'\0', offset)].decode()
        if method not in self.selectors:
            self.missing.setdefault(f'method {method}', self.path_here())
        return self.selectors.get(method, 0)

    def real_name(self, file, temporary):
        place = file.defined[temporary]
        for name, symbol in file.defined.items():
            if (symbol.section, symbol.address) == (place.section, place.address) and not name.startswith('ltmp'):
                return name
        raise SystemExit(f'data without a name: {temporary} in {file.path}')

    def take_original(self, name):
        """an entrance to Apple's version of a replaced function: its first instruction, then a jump to its second"""
        symbol = name[len(ORIGINAL):]
        if name in self.pieces:
            return name
        if not self.library.only_name(symbol) or symbol in self.moved:
            raise SystemExit(f"Apple's version of {symbol} can't be entered")

        address, body = self.library.body(symbol)
        first, = struct.unpack_from('<I', body)
        makes_room = first & 0xFF0003FF == 0xD10003FF or first & 0xFFC003E0 in (0xA98003E0, 0x6D8003E0)
        if not makes_room and first != SIGN_RETURN:
            raise SystemExit(f'the first instruction of {symbol} only works in its own place')

        piece = Piece(name, None, None, struct.pack('<2I', first, JUMP), 4, 0)
        piece.references.append((4, CALL, ('apple', address + 4), 0, 2))
        self.pieces[name], self.parents[name] = piece, self.current
        return name

    def slot(self, target, signed=False):
        """a pointer in our own segment; Apple's code does the same for names that are far away"""
        self.slots.setdefault((target, signed), None)
        return target, signed

    def lay_out(self):
        """gives every piece an address"""
        library = self.library
        for piece in self.pieces.values():
            for _, kind, target, *_ in piece.references:
                if kind == CALL and target[0] == 'import':
                    self.stubs.setdefault(target, None)
                    self.slot(target, library.signed_pointers)
                if kind in (SLOT_PAGE, SLOT_PAGE_OFFSET):
                    self.slot(target)

        room = next((section for section in library.sections() if section.name == '__tsumugi_fixes'), None)
        if not room:
            raise SystemExit('this file has no room for our code; convert it again with code_room in libraries.json')
        if any(library.read(room.address, room.size)):
            raise SystemExit('the room for our code is not empty')

        self.code_start, self.data_start = room.address, library.segments[-1].address
        constant = [piece for piece in self.pieces.values() if piece.is_code or piece.in_text and not piece.needs_pointers]
        kept = {id(piece) for piece in constant}
        writable = [piece for piece in self.pieces.values() if id(piece) not in kept]

        end = 0
        for piece in constant:
            end = align(end, piece.alignment)
            end += (piece.distance - end) % piece.alignment
            piece.address = self.code_start + end
            end += len(piece.data)
        end = align(end, 16)
        for target in self.stubs:
            self.stubs[target] = self.code_start + end
            end += 16 if library.signed_pointers else 12
        if end > room.size:
            raise SystemExit(f'our code needs {end:#x} bytes and the room is {room.size:#x}; raise code_room in libraries.json')
        self.code = bytearray(end)

        end = 0
        for key in self.slots:
            self.slots[key] = self.data_start + end
            end += 8
        for piece in writable:
            end = align(end, max(piece.alignment, 8))
            piece.address = self.data_start + end
            end += len(piece.data)
        self.content = bytearray(align(max(end, 8), FILE_PAGE))

    def address(self, target):
        kind, place = target
        assert kind != 'import', f'{place} has no address'
        return self.pieces[place].address if kind == 'piece' else place

    def import_number(self, name, addend):
        key = name, addend
        if key not in self.import_numbers:
            model = self.imported[name if name in self.imported else self.import_models[name]]
            self.import_numbers[key] = len(self.library.imports) + len(self.new_imports)
            self.new_imports.append(model._replace(name=name, addend=addend))
        return self.import_numbers[key]

    def pointer(self, target, addend=0, signature=None):
        """a pointer the way dyld reads it from the file; SIGNATURE is (discriminator, uses the address, key)"""
        signed = self.library.signed_pointers
        if target[0] == 'import':
            value = self.import_number(target[1], addend) | 1 << (62 if signed else 63)
        else:
            value = self.address(target) + addend - self.library.base
            assert not signed or value < 1 << 32, 'too far away'

        if signature:
            discriminator, uses_address, key = signature
            value |= discriminator << 32 | uses_address << 48 | key << 49 | 1 << 63
        return value

    def fill(self):
        """writes the code and the data with their final addresses"""
        pointers = {}
        for (target, signed), address in self.slots.items():
            pointers[address] = self.pointer(target, 0, (0, 1, 0) if signed else None)
        for target, address in self.stubs.items():
            self.write_stub(address, self.slots[target, self.library.signed_pointers])
        for piece in self.pieces.values():
            self.connect(piece, pointers)
            self.place(piece)

        self.link_pointers(pointers)

    def write_stub(self, address, slot):
        if self.library.signed_pointers:
            words = with_page(0x90000011, address, slot), with_page_offset(0x91000231, slot), 0xF9400230, 0xD71F0A11
        else:
            words = with_page(0x90000010, address, slot), with_page_offset(0xF9400210, slot), 0xD61F0200
        struct.pack_into(f'<{len(words)}I', self.code, address - self.code_start, *words)

    def connect(self, piece, pointers):
        for offset, kind, target, addend, length in piece.references:
            address = piece.address + offset
            if kind == SUBTRACT:
                layout = '<i' if length == 2 else '<q'
                distance = struct.unpack_from(layout, piece.data, offset)[0] + self.address(target) - self.address(addend)
                struct.pack_into(layout, piece.data, offset, distance)
                continue
            if kind == ABSOLUTE:
                assert length == 3, 'a short pointer'
                pointers[address] = self.pointer(target, struct.unpack_from('<q', piece.data, offset)[0])
                continue
            if kind == SIGNED:
                value, = struct.unpack_from('<Q', piece.data, offset)
                distance = (value & 0xFFFFFFFF) - ((value >> 31 & 1) << 32)
                pointers[address] = self.pointer(target, distance, (value >> 32 & 0xFFFF, value >> 48 & 1, value >> 49 & 3))
                continue

            word, = struct.unpack_from('<I', piece.data, offset)
            if kind == CALL:
                word = with_distance(word, (self.stubs[target] if target[0] == 'import' else self.address(target) + addend) - address)
            elif kind == PAGE:
                word = with_page(word, address, self.address(target) + addend)
            elif kind == PAGE_OFFSET:
                word = with_page_offset(word, self.address(target) + addend)
            elif kind == SLOT_PAGE:
                word = with_page(word, address, self.slots[target, False])
            elif kind == SLOT_PAGE_OFFSET:
                word = with_page_offset(word, self.slots[target, False])
            else:
                raise SystemExit(f'unknown kind of reference {kind} in {piece.name}')
            struct.pack_into('<I', piece.data, offset, word)

    def place(self, piece):
        inside = self.code_start <= piece.address < self.code_start + len(self.code)
        content, start = (self.code, self.code_start) if inside else (self.content, self.data_start)
        content[piece.address - start:piece.address - start + len(piece.data)] = piece.data

    def link_pointers(self, pointers):
        """dyld walks from one pointer to the next, so each one says how far the next is"""
        stride, limit = (8, 2048) if self.library.signed_pointers else (4, 4096)
        places = sorted(pointers)
        self.first_pointers = [0xFFFF] * (len(self.content) // FILE_PAGE)
        for place, following in zip(places, places[1:] + [None]):
            page, offset = divmod(place - self.data_start, FILE_PAGE)
            if self.first_pointers[page] == 0xFFFF:
                self.first_pointers[page] = offset

            steps = 0
            if following and (following - self.data_start) // FILE_PAGE == page:
                steps, rest = divmod(following - place, stride)
                assert not rest and steps < limit, 'the next pointer is too far away'
            struct.pack_into('<Q', self.content, place - self.data_start, pointers[place] | steps << 51)

    def entrance(self, symbol, address):
        """the instructions that lead from Apple's function to ours"""
        target, moves = self.pieces[symbol].address, self.moved.get(symbol, ())
        signed = self.library.signed_pointers
        values = [(to, source) for to, source, by_address in moves if not by_address]
        addresses = [(to, source) for to, source, by_address in moves if by_address]
        if not addresses:
            words = [0xAA0003E0 | source << 16 | to for to, source in values]
            return words + [with_distance(JUMP, target - address - 4 * len(words))]

        # what an address leads to needs a place, so this is a call that returns here
        assert not values and len(addresses) < 3
        words = [SIGN_RETURN] * signed + [SAVE_FRAME, SET_FRAME]
        words += [0xF90003E0 | 2 + index << 10 | source for index, (_, source) in enumerate(addresses)]
        words += [0x910003E0 | 16 + 8 * index << 10 | to for index, (to, _) in enumerate(addresses)]
        words.append(with_distance(JUMP_AND_LINK, target - address - 4 * len(words)))
        return words + [LOAD_FRAME, SIGNED_RETURN if signed else RETURN]

    def result(self):
        """the whole file with our code, our segment and new tables"""
        library = self.library
        linkedit = library.segments[-1]
        data = bytearray(library.data[:linkedit.offset])
        for symbol in self.replaced:
            address = library.names[symbol]
            words = self.entrance(symbol, address)
            assert not any(address + 4 * index in library.names_at for index in range(1, len(words))), f'{symbol} is too short'
            struct.pack_into(f'<{len(words)}I', data, library.offset(address), *words)

        code = library.offset(self.code_start)
        data[code:code + len(self.code)] = self.code
        content_offset = len(data)
        data += self.content

        tables = bytearray(library.data[linkedit.offset:linkedit.offset + linkedit.file_size])
        tables += bytes(-len(tables) % 8)
        fixups_offset, fixups = len(data) + len(tables), self.fixups()
        tables += fixups
        tables += bytes(-len(tables) % FILE_PAGE)
        commands = self.commands(content_offset, len(tables), fixups_offset, len(fixups))
        data += tables

        struct.pack_into('<II', data, 16, len(commands), sum(map(len, commands)))
        commands = b''.join(commands)
        assert 32 + len(commands) <= self.first_section_offset(), 'no room for the load commands'
        data[32:32 + len(commands)] = commands
        return bytes(data)

    def fixups(self):
        library = self.library
        layout = 12 if library.signed_pointers else 6
        own = struct.pack('<IHHQIH', 22 + 2 * len(self.first_pointers), FILE_PAGE, layout, self.data_start - library.base, 0, len(self.first_pointers))
        own += struct.pack(f'<{len(self.first_pointers)}H', *self.first_pointers)

        entries = library.pointer_starts[:-1] + [own, library.pointer_starts[-1]]
        starts = bytearray(struct.pack('<I', len(entries)) + bytes(4 * len(entries)))
        for index, entry in enumerate(entries):
            if entry is not None:
                starts += bytes(-len(starts) % 8)
                struct.pack_into('<I', starts, 4 + 4 * index, len(starts))
                starts += entry
        starts += bytes(-len(starts) % 4)

        names, places, imports = bytearray(), {}, b''
        for entry in library.imports + self.new_imports:
            if entry.name not in places:
                places[entry.name] = len(names)
                names += entry.name.encode('latin1') + b'\0'
            imports += struct.pack('<Ii', entry.library | entry.weak << 8 | places[entry.name] << 9, entry.addend)

        first = 32 + len(starts)
        count = len(library.imports) + len(self.new_imports)
        header = struct.pack('<7I', 0, 32, first, first + len(imports), count, 2, 0) + bytes(4)
        return header + bytes(starts) + imports + bytes(names)

    def commands(self, content_offset, tables_size, fixups_offset, fixups_size):
        library, size = self.library, len(self.content)
        linkedit = library.segments[-1]
        moved = content_offset + size - linkedit.offset
        commands = []
        for index, (command, content) in enumerate(library.commands):
            content = bytearray(content)
            if index == linkedit.command:
                commands.append(self.segment_command(content_offset))
                struct.pack_into('<4Q', content, 24, self.data_start + size, align(tables_size, FILE_PAGE), content_offset + size, tables_size)
            if command == FIXUPS:
                struct.pack_into('<II', content, 8, fixups_offset, fixups_size)
            if command in (0x80000033, 0x26, 0x29):
                struct.pack_into('<I', content, 8, struct.unpack_from('<I', content, 8)[0] + moved)
            if command == 0x2:
                symbols, count, names, names_size = struct.unpack_from('<4I', content, 8)
                struct.pack_into('<4I', content, 8, symbols + moved, count, names + moved, names_size)
            if command == 0xB:
                assert not any(content[8:]), 'a table this tool does not move'
            commands.append(bytes(content))

        return commands

    def segment_command(self, offset):
        size, readable_and_writable = len(self.content), 3
        segment = struct.pack('<II16sQQQQiiII', SEGMENT, 152, SEGMENT_NAME, self.data_start, size, offset, size, readable_and_writable, readable_and_writable, 1, 0)
        return segment + struct.pack('<16s16sQQIIIIIIII', b'__data', SEGMENT_NAME, self.data_start, size, offset, 3, 0, 0, 0, 0, 0, 0)

    def first_section_offset(self):
        text = self.library.commands[self.library.segments[0].command][1]
        return min(struct.unpack_from('<I', text, 72 + 80 * index + 48)[0] for index in range(struct.unpack_from('<I', text, 64)[0]))

    def problems(self):
        yield from (f'missing: {name}  <  {path}' for name, path in self.missing.items())
        yield from (f'writable data: {text}' for text in self.unexpected_data)


if __name__ == '__main__':
    name, chip, names, objects, source, destination = sys.argv[1:]
    adder = FunctionAdder(name, chip, ConvertedLibrary(source, f'{names}/{name}-{chip}.txt'), objects)
    adder.collect()
    problems = list(adder.problems())
    if problems:
        raise SystemExit('\n'.join(problems))

    adder.lay_out()
    adder.fill()
    with open(destination, 'wb') as out:
        out.write(adder.result())
    print(f'{name} {chip}: {len(adder.replaced)} functions replaced, {len(adder.code)} bytes of code, {len(adder.new_imports)} new imports')

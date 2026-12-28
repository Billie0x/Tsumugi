"""reads one of Apple's libraries after scripts/converter has made a file of it, for one chip type"""
import bisect, struct, subprocess
from collections import namedtuple

SEGMENT, SIGNATURE, FIXUPS = 0x19, 0x1D, 0x80000034
ARM64E = 2

Segment = namedtuple('Segment', 'name command address size offset file_size')
Section = namedtuple('Section', 'name address size')
Import = namedtuple('Import', 'name addend library weak')


def align(value, size):
    return (value + size - 1) // size * size


def text(data, offset):
    return data[offset:data.index(b'\0', offset)].decode('latin1')


def without_signature(data):
    """drops the code signature, which is at the very end of the file"""
    count, size = struct.unpack_from('<II', data, 16)
    commands, signature, linkedit, offset = [], None, None, 32
    for _ in range(count):
        command, length = struct.unpack_from('<II', data, offset)
        if command == SIGNATURE:
            signature = struct.unpack_from('<II', data, offset + 8)
        else:
            if command == SEGMENT and data[offset + 8:offset + 18] == b'__LINKEDIT':
                linkedit = sum(map(len, commands))
            commands.append(bytes(data[offset:offset + length]))
        offset += length

    if not signature:
        return bytearray(data)

    assert align(sum(signature), 16) >= len(data), 'the signature is not at the end'
    header = bytearray(b''.join(commands))
    start = struct.unpack_from('<Q', header, linkedit + 40)[0]
    struct.pack_into('<Q', header, linkedit + 48, signature[0] - start)

    data = bytearray(data[:signature[0]])
    data[32:32 + size] = header + bytes(size - len(header))
    struct.pack_into('<II', data, 16, len(commands), len(header))
    return data


def exported_names(path):
    listed = subprocess.run(['xcrun', 'dyld_info', '-exports', path], capture_output=True, text=True, check=True).stdout
    return {line.split()[1] for line in listed.split('\n') if line.lstrip().startswith('0x')}


class ConvertedLibrary:
    def __init__(self, path, names=None):
        self.path = path
        self.data = without_signature(open(path, 'rb').read())
        self.signed_pointers = struct.unpack_from('<I', self.data, 8)[0] & 0xFF == ARM64E
        self.commands, self.segments = [], []

        offset = 32
        for index in range(struct.unpack_from('<I', self.data, 16)[0]):
            command, size = struct.unpack_from('<II', self.data, offset)
            self.commands.append((command, bytes(self.data[offset:offset + size])))
            if command == SEGMENT:
                self.segments.append(Segment(text(self.data, offset + 8), index, *struct.unpack_from('<4Q', self.data, offset + 24)))
            if command == FIXUPS:
                self.read_fixups(*struct.unpack_from('<II', self.data, offset + 8))
            offset += size

        self.base = self.segments[0].address
        if names:
            self.read_names(names)

    def read_fixups(self, offset, size):
        table = bytes(self.data[offset:offset + size])
        _, starts, imports, names, count, kind, _ = struct.unpack_from('<7I', table)
        assert kind == 2, 'another kind of import table than the converter writes'

        self.imports = []
        for index in range(count):
            word, addend = struct.unpack_from('<Ii', table, imports + 8 * index)
            self.imports.append(Import(text(table, names + (word >> 9)), addend, word & 0xFF, word >> 8 & 1))

        self.pointer_starts = []
        for index in range(struct.unpack_from('<I', table, starts)[0]):
            place = struct.unpack_from('<I', table, starts + 4 + 4 * index)[0]
            length = struct.unpack_from('<I', table, starts + place)[0] if place else 0
            self.pointer_starts.append(table[starts + place:starts + place + length] if place else None)

    def read_names(self, path):
        """every name Apple's cache has for this library, from apple_names.py"""
        places = {}
        for line in open(path):
            address, name = line.rstrip('\n').split(' ', 1)
            places.setdefault(name, set()).add(int(address, 16))

        self.ambiguous = {name for name, addresses in places.items() if len(addresses) > 1}
        self.names = {name: max(addresses) for name, addresses in places.items()}
        self.names_at = {}
        for name, address in self.names.items():
            self.names_at.setdefault(address, []).append(name)
        self.addresses = sorted(self.names_at)

    def sections(self):
        for command, content in self.commands:
            if command != SEGMENT:
                continue
            for index in range(struct.unpack_from('<I', content, 64)[0]):
                entry = 72 + 80 * index
                yield Section(text(content[entry:entry + 16] + b'\0', 0), *struct.unpack_from('<QQ', content, entry + 32))

    def offset(self, address):
        for segment in self.segments:
            if segment.address <= address < segment.address + segment.file_size:
                return address - segment.address + segment.offset

    def read(self, address, size):
        offset = self.offset(address)
        return bytes(self.data[offset:offset + size])

    def only_name(self, name):
        """whether exactly one thing in the library has this name"""
        return name in self.names and name not in self.ambiguous

    def body(self, name):
        """(address, bytes) of a function"""
        address = self.names[name]
        end = self.addresses[bisect.bisect_right(self.addresses, address)]
        return address, self.read(address, min(end - address, 0x8000))

    def calls(self, name):
        """the addresses of named functions that a function calls or jumps to"""
        address, body = self.body(name)
        targets = set()
        for index, (word,) in enumerate(struct.iter_unpack('<I', body[:len(body) // 4 * 4])):
            if word & 0x7C000000 != 0x14000000:
                continue
            distance = word & 0x3FFFFFF
            target = address + 4 * (index + distance - ((distance >> 25) << 26))
            if target in self.names_at:
                targets.add(target)

        return targets

    def selectors(self):
        """method name -> the address where Apple's file keeps it"""
        places = {}
        for section in self.sections():
            if section.name != '__objc_selrefs':
                continue
            for index, (pointer,) in enumerate(struct.iter_unpack('<Q', self.read(section.address, section.size))):
                assert not pointer >> 63, 'a method name from another library'
                name = self.read(self.base + (pointer & (0xFFFFFFFFFF if self.signed_pointers else 0xFFFFFFFFF)), 300)
                places.setdefault(name[:name.index(b'\0')].decode(), section.address + 8 * index)

        return places

"""reads the .o files that clang writes for iOS"""
import bisect, re, struct
from collections import namedtuple

SEGMENT, SYMBOLS = 0x19, 0x2
EMPTY_KINDS = (0x1, 0xC)
WEAK = 0x80

# clang numbers the functions without a name, so an edit can give an unchanged one another symbol
UNNAMED = re.compile(r'\$_\d|Ul[A-Za-z0-9_]*E\d*_|UlvE|E\d*NKUl')

# what a relocation can say
ABSOLUTE, SUBTRACT, CALL, PAGE, PAGE_OFFSET, SLOT_PAGE, SLOT_PAGE_OFFSET, ADDEND, SIGNED = 0, 1, 2, 3, 4, 5, 6, 10, 11

Section = namedtuple('Section', 'name segment address size offset alignment flags relocations')
Symbol = namedtuple('Symbol', 'name section address external undefined description')
Relocation = namedtuple('Relocation', 'address kind symbol named length')


def text(data, offset):
    return data[offset:data.index(b'\0', offset)].decode('latin1')


def relocations(data, offset, count):
    for index in range(count):
        address, information = struct.unpack_from('<iI', data, offset + 8 * index)
        yield Relocation(address, information >> 28, information & 0xFFFFFF, bool(information >> 27 & 1), information >> 25 & 3)


class ObjectFile:
    def __init__(self, path):
        self.path = path
        self.data = open(path, 'rb').read()
        self.sections = []
        self.symbols = []

        offset = 32
        for _ in range(struct.unpack_from('<I', self.data, 16)[0]):
            command, size = struct.unpack_from('<II', self.data, offset)
            if command == SEGMENT:
                self.read_sections(offset)
            if command == SYMBOLS:
                self.read_symbols(*struct.unpack_from('<3I', self.data, offset + 8))
            offset += size

        self.defined = {symbol.name: symbol for symbol in self.symbols if symbol.section and not symbol.undefined}
        self.starts = self.find_starts()

    def read_sections(self, command):
        for index in range(struct.unpack_from('<I', self.data, command + 64)[0]):
            entry = command + 72 + 80 * index
            address, size, offset, alignment, first, count, flags = struct.unpack_from('<QQIIIII', self.data, entry + 32)
            self.sections.append(Section(text(self.data[entry:entry + 16] + b'\0', 0), text(self.data[entry + 16:entry + 32] + b'\0', 0),
                                         address, size, offset, 1 << alignment, flags, list(relocations(self.data, first, count))))

    def read_symbols(self, table, count, names):
        for index in range(count):
            name, kind, section, description, address = struct.unpack_from('<IBBHQ', self.data, table + 16 * index)
            debugging = kind & 0xE0
            self.symbols.append(Symbol(text(self.data, names + name), 0 if debugging else section, address,
                                       bool(kind & 1), kind & 0xE == 0, description))

    def find_starts(self):
        """section number -> the addresses at which something with a name begins"""
        starts = {}
        for symbol in self.defined.values():
            if not symbol.name.startswith(('ltmp', 'L')) or symbol.name.startswith('LOS_LOG'):
                starts.setdefault(symbol.section, set()).add(symbol.address)

        return {section: sorted(addresses) for section, addresses in starts.items()}

    def section_of(self, name):
        return self.sections[self.defined[name].section - 1]

    def is_function(self, name):
        return name in self.defined and self.section_of(name).name == '__text'

    def functions(self):
        return [name for name in self.defined if self.is_function(name) and not name.startswith(('ltmp', 'L', 'l_'))]

    def body(self, name):
        """(section, first address, address after the end) of a function or a piece of data"""
        symbol = self.defined[name]
        section = self.sections[symbol.section - 1]
        starts = self.starts[symbol.section]
        following = bisect.bisect_right(starts, symbol.address)
        return section, symbol.address, starts[following] if following < len(starts) else section.address + section.size

    def bytes_between(self, section, start, end):
        if section.flags & 0xFF in EMPTY_KINDS:
            return bytes(end - start)

        return self.data[section.offset + start - section.address:section.offset + end - section.address]

    def references(self, name):
        """(offset inside NAME, relocation) for everything it refers to"""
        section, start, end = self.body(name)
        for relocation in section.relocations:
            if start <= section.address + relocation.address < end:
                yield section.address + relocation.address - start, relocation

    def users(self):
        """symbol -> {a function or piece of data of this file that refers to it: whether it calls it}"""
        users = {}
        for number, section in enumerate(self.sections, 1):
            starts = self.starts.get(number, [])
            names = {}
            for symbol in self.defined.values():
                if symbol.section == number and not symbol.name.startswith('ltmp'):
                    names.setdefault(symbol.address, symbol.name)

            for relocation in section.relocations:
                index = bisect.bisect_right(starts, section.address + relocation.address) - 1
                if relocation.kind == ADDEND or not relocation.named or index < 0 or starts[index] not in names:
                    continue
                here = users.setdefault(self.symbols[relocation.symbol].name, {})
                user = names[starts[index]]
                here[user] = here.get(user, False) or relocation.kind == CALL

        return users

    def calls(self, name):
        """the symbols that a function calls or jumps to"""
        return [self.symbols[relocation.symbol] for _, relocation in self.references(name) if relocation.kind == CALL]

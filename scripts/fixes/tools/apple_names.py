"""usage: apple_names.py CHIP CONVERTED NAMES LIBRARY...   finds out where the functions of Apple's libraries are

Apple's cache for CHIP (Inputs/WebKit-CHIP) has the names of private functions in a file of its own. The converter moves whole
sections of a library, so every address is moved by the same distance. CONVERTED is the folder with the converted libraries, and
NAMES/LIBRARY-CHIP.txt gets one "address name" line for each name."""
import glob, os, re, struct, subprocess, sys
from converted_library import ConvertedLibrary, SEGMENT, text

PROJECT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')
CACHE_START = 0x180000000
PAGE = 0x1000


class Cache:
    def __init__(self, chip):
        path = f'{PROJECT}/Inputs/WebKit-{chip}/dyld_shared_cache_{chip}'
        self.mappings = []
        for name in sorted(glob.glob(path + '*')):
            if not name.endswith(('.symbols', '.a2s')):
                self.read_mappings(open(name, 'rb'))

        self.symbols = open(path + '.symbols', 'rb')
        self.symbols.seek(0x48)
        self.start, = struct.unpack('<Q', self.symbols.read(8))
        self.symbols.seek(self.start)
        self.table, _, strings, strings_size, entries, count = struct.unpack('<6I', self.symbols.read(24))
        self.symbols.seek(self.start + strings)
        self.strings = self.symbols.read(strings_size)
        self.symbols.seek(self.start + entries)
        self.libraries = {place: (first, number) for place, first, number in struct.iter_unpack('<QII', self.symbols.read(16 * count))}

    def read_mappings(self, file):
        header = file.read(0x20)
        if header[:4] != b'dyld':
            return

        table, count = struct.unpack_from('<II', header, 16)
        file.seek(table)
        for address, size, offset, _ in struct.iter_unpack('<4Q', file.read(32 * count)):
            self.mappings.append((address, size, offset, file))

    def read(self, address, size):
        for start, length, offset, file in self.mappings:
            if start <= address < start + length:
                file.seek(address - start + offset)
                return file.read(size)

    def private_names(self, base):
        """(name, address) of everything the library at BASE has a name for"""
        near = [place for place in self.libraries if 0 <= place - (base - CACHE_START) < 0x10000]
        first, count = self.libraries[min(near)]
        self.symbols.seek(self.start + self.table + 16 * first)
        for name, _, _, _, address in struct.iter_unpack('<IBBHQ', self.symbols.read(16 * count)):
            if address:
                yield text(self.strings, name), address

    def sections(self, base):
        """(segment, section) -> (address, size) as Apple built the library; the converted file starts up to some pages before it"""
        for distance in range(0, 0x10000, PAGE):
            header = self.read(base + distance, 0x4000)
            if header and header[:4] == b'\xcf\xfa\xed\xfe':
                return dict(sections(header))
        raise SystemExit('no library at this place in the cache')


def sections(data):
    offset = 32
    for _ in range(struct.unpack_from('<I', data, 16)[0]):
        command, size = struct.unpack_from('<II', data, offset)
        if command == SEGMENT:
            for index in range(struct.unpack_from('<I', data, offset + 64)[0]):
                entry = offset + 72 + 80 * index
                yield (data[entry + 16:entry + 32].rstrip(b'\0'), data[entry:entry + 16].rstrip(b'\0')), struct.unpack_from('<QQ', data, entry + 32)
        offset += size


def moved_segments(before, after):
    """[first address, end, distance] for each of Apple's segments"""
    segments = {}
    for (segment, section), (address, size) in before.items():
        entry = segments.setdefault(segment, [address, address + size, None])
        entry[:2] = min(entry[0], address), max(entry[1], address + size)
        if (segment, section) in after:
            distance = after[segment, section][0] - address
            # sections that the converter wrote anew say nothing about the rest
            if distance % PAGE == 0:
                entry[2] = distance

    if b'__AUTH_CONST' in segments and segments[b'__AUTH_CONST'][2] is None:
        segments[b'__AUTH_CONST'][2] = segments[b'__DATA_CONST'][2]
    return [(start, end, distance or 0) for start, end, distance in segments.values()]


def exported_names(path, base):
    listing = subprocess.run(['xcrun', 'dyld_info', '-exports', path], capture_output=True, text=True, check=True).stdout
    for offset, name in re.findall(r'^\s+0x([0-9A-F]+)\s+(\S+)', listing, re.M):
        yield name, base + int(offset, 16)


if __name__ == '__main__':
    chip, converted, folder, *libraries = sys.argv[1:]
    cache = Cache(chip)
    os.makedirs(folder, exist_ok=True)

    for name in libraries:
        path = f'{converted}/Tsumugi{name}.{chip}.dylib'
        library = ConvertedLibrary(path)
        moves = moved_segments(cache.sections(library.base), dict(sections(bytes(library.data))))

        found = set(exported_names(path, library.base))
        for symbol, address in cache.private_names(library.base):
            distance = next((distance for start, end, distance in moves if start <= address < end), 0)
            found.add((symbol, address + distance))

        with open(f'{folder}/{name}-{chip}.txt', 'w') as out:
            for address, symbol in sorted((address, symbol) for symbol, address in found):
                out.write(f'{address:x} {symbol}\n')
        print(f'{name} {chip}: {len({symbol for symbol, _ in found})} names')

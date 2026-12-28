"""who calls a function in one of Apple's libraries"""
import array, bisect
from instructions import call_distance

JUMP_OR_CALL, JUMP_BITS = 0x14000000, 0x7C000000


class Callers:
    """who calls a function in Apple's library, and what else holds its address"""

    def __init__(self, library):
        self.library = library
        self.calls, self.held = {}, set()
        for segment in library.segments:
            if segment.name.startswith(('__DATA', '__AUTH')):
                for pointer in array.array('Q', library.read(segment.address, segment.file_size // 8 * 8)):
                    if pointer:
                        self.held |= {library.base + (pointer & 0xFFFFFFFF), pointer & 0xFFFFFFFFF}

        text = library.segments[0]
        self.read_code(text.address, array.array('I', library.read(text.address, text.file_size // 4 * 4)))

    def read_code(self, start, words):
        pages = {}
        for index, word in enumerate(words):
            address = start + 4 * index
            if word & 0x1F000000 == 0x10000000:
                distance = (word >> 29 & 3) | (word >> 3 & 0x1FFFFC)
                distance -= (distance >> 20) << 21
                if word >> 31:
                    pages[word & 31] = (address >> 12) + distance << 12, index
                else:
                    self.held.add(address + distance)
            elif word & 0xFFC00000 == 0x91000000 and word >> 5 & 31 in pages:
                page, place = pages[word >> 5 & 31]
                if index - place < 40:
                    self.held.add(page + (word >> 10 & 0xFFF))

            if word & JUMP_BITS == JUMP_OR_CALL:
                self.calls.setdefault(address + 4 * call_distance(word), []).append(address)

    def name_at(self, address):
        addresses = self.library.addresses
        return self.library.names_at[addresses[bisect.bisect_right(addresses, address) - 1]][0]

    def places(self, symbol):
        return self.calls.get(self.library.names[symbol], [])

    def names(self, symbol):
        return {self.name_at(address) for address in self.places(symbol)}

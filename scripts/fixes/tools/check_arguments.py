"""usage: uv run --with capstone check_arguments.py LIBRARY CHIP WORK   compares how Apple's functions and ours take their arguments

Apple's link step may leave out or move arguments of functions that are only used inside a library, or pass what a reference
leads to instead of the reference. For every function of Apple's that our code calls, and every one that we replace, this works
out which arguments each version uses, and what for: a register that only one side uses as an address is always reported, also
when the other side just hands it on to another library. It also compares what the callers on both sides put into the
registers. Our side is always the arm64 build, because the source is the same for both chips.

When they differ, our code needs its own copy of the function. The list functions/LIBRARY-CHIP.txt then gets a line with "own",
and find_functions.py and this script have to run again. If somebody in Apple's library still calls a replaced function that
differs, the run stops. functions/checked-arguments.txt has the ones that were read by hand and are fine."""
import array, bisect, itertools, os, struct, sys
from capstone.arm64 import ARM64_OP_IMM, ARM64_OP_REG
from add_functions import FunctionAdder, LISTS, ORIGINAL, moved_arguments, read_list
from argument_use import ARGUMENTS, ArgumentReader, disassembler, registers
from callers import Callers
from converted_library import ConvertedLibrary, exported_names
from find_functions import Objects, short
from instructions import call_distance, is_call
from object_file import CALL

JUMP_OR_CALL, JUMP_BITS = 0x14000000, 0x7C000000
MESSAGE = '_objc_msgSend$'
RUN_AGAIN = 3

# how many callers of a function are looked at, and how many bytes before each call
SITES, BEFORE_CALL = 16, 120
CALLS_AND_ENDS = 'bl', 'blr', 'blraa', 'blrab', 'blraaz', 'b', 'br', 'braa', 'ret', 'retab', 'brk'

# Document is this much smaller in Apple's arm64e version (17.7.2), for everything from the given offset on
DOCUMENT_FROM, DOCUMENT_STEP = 0x200, 16


class AppleCode:
    """the functions of Apple's converted library, by address"""

    def __init__(self, library):
        self.library = library

    def fetch(self, address):
        library = self.library
        names = library.names_at.get(address, [])
        if names and names[0].startswith(MESSAGE) or library.offset(address) is None:
            return None

        following = bisect.bisect_right(library.addresses, address)
        end = library.addresses[following] if following < len(library.addresses) else address + 4
        size = min(end - address, 0x10000 if names else 0x3000) // 4 * 4
        code, calls = bytearray(library.read(address, size)), {}

        for offset in range(0, size, 4):
            word, = struct.unpack_from('<I', code, offset)
            if word & JUMP_BITS != JUMP_OR_CALL:
                continue
            target = address + offset + 4 * call_distance(word)
            if not is_call(word) and address <= target < address + size:
                continue

            moved = None if is_call(word) or target in library.names_at else self.moved_instruction(target)
            if moved and moved[1] == address + offset + 4:
                struct.pack_into('<I', code, offset, moved[0])
            else:
                calls[offset] = target
        return bytes(code), calls

    def moved_instruction(self, address):
        """the converter moves some address loads out of the way: (first instruction there, where it jumps back to)"""
        if self.library.offset(address) is None:
            return None
        words = array.array('I', self.library.read(address, 20))
        for index, word in enumerate(words):
            if word & 0xFC000000 == JUMP_OR_CALL:
                return words[0], address + 4 * (index + call_distance(word))


class OwnCode:
    """our compiled functions, by symbol and source file"""

    def __init__(self, objects):
        self.objects = objects

    def source_of(self, symbol):
        sources = self.objects.shared.get(symbol) or self.objects.private.get(symbol)
        return sources[0] if sources else None

    def file(self, source):
        tree, path = source.split('/', 1)
        return self.objects.load('arm64', source) if tree in self.objects.versions(path) else None

    def fetch(self, key):
        symbol, source = key
        if symbol.startswith(MESSAGE):
            return None

        file = self.file(source) if source else None
        if not file or symbol not in file.defined:
            source = self.source_of(symbol)
            file = self.file(source) if source else None
        if not file or not file.is_function(symbol):
            return None

        section, start, end = file.body(symbol)
        calls = {}
        for offset, relocation in file.references(symbol):
            if relocation.kind != CALL:
                continue
            target = file.symbols[relocation.symbol].name
            elsewhere = self.source_of(target)
            if target in file.defined and (target.startswith(('l', 'L')) or not elsewhere):
                calls[offset] = target, source
            else:
                calls[offset] = (target, elsewhere) if elsewhere else None
        return file.bytes_between(section, start, end), calls


class CallCollector(FunctionAdder):
    """notes which of Apple's functions our code calls, and from which file"""

    def __init__(self, *arguments):
        super().__init__(*arguments)
        self.called, self.in_apple = {}, set()

    def target(self, file, symbol):
        found = super().target(file, symbol)
        if symbol.name.startswith(ORIGINAL) or found[0] == 'apple' and symbol.name in self.library.names:
            self.in_apple.add(symbol.name.removeprefix(ORIGINAL))
        return found

    def read_references(self, file, symbol, piece):
        super().read_references(file, symbol, piece)
        for _, relocation in file.references(symbol):
            if relocation.kind == CALL:
                self.called.setdefault(file.symbols[relocation.symbol].name.removeprefix(ORIGINAL), file.source)

    def apple_calls(self):
        return {symbol: source for symbol, source in self.called.items()
                if symbol in self.in_apple and symbol not in self.replaced and not symbol.startswith(MESSAGE)}


class ArgumentCheck:
    def __init__(self, library, chip, work):
        self.name, self.chip = library, chip
        converted = f'{work}/converted/16/Tsumugi{library}.{chip}.dylib'
        self.library = ConvertedLibrary(converted, f'{work}/names/16/{library}-{chip}.txt')
        self.objects = Objects(library, work)

        self.apple = ArgumentReader(AppleCode(self.library).fetch)
        self.own_code = OwnCode(self.objects)
        self.ours = ArgumentReader(self.own_code.fetch)
        self.moved = moved_arguments()

        self.collector = CallCollector(library, chip, self.library, f'{work}/objects')
        self.collector.collect()
        self.called = self.collector.apple_calls()
        self.replaced = {symbol: self.collector.sources[symbol] for symbol in self.collector.replaced}

        # Other libraries call exported functions, so the link step had to leave them alone.
        self.settled = exported_names(converted) | {line[0] for line in read_list('checked-arguments.txt')}

        self.callers = Callers(self.library)
        self.different, self.unknown = {}, {}

    def run(self):
        for symbol, source in self.replaced.items():
            self.compare_replaced(symbol, source)
        for symbol, source in self.called.items():
            self.compare_called(symbol, source)
        self.compare_callers()
        self.compare_results()

        for symbol, reason in self.unknown.items():
            print(f'can\'t be compared, {reason}: {short(symbol)}\n    {symbol}')
        print(f'{self.name} {self.chip}: {len(self.replaced)} replaced and {len(self.called)} called functions, '
              f'{len(self.different)} differences, {len(self.unknown)} not comparable')
        self.add_own_copies()

    def uses(self, symbol, source):
        apple, ours = self.apple.use(self.library.names[symbol]), self.ours.use((symbol, source))
        if apple and ours:
            return apple, ours
        self.unknown[symbol] = 'no code of ours' if apple else "no code of Apple's"

    def compare_called(self, symbol, source):
        if symbol in self.settled:
            return
        found = self.uses(symbol, source)
        if found:
            self.note(symbol, 'called', list(self.differences(*found)))

    def compare_replaced(self, symbol, source):
        if symbol in self.settled:
            return
        unedited = f'original/{source.split("/", 1)[1]}'
        found = self.uses(symbol, unedited)
        if not found:
            return

        apple, ours = found
        if symbol in self.moved:
            apple = put_back(apple, self.moved[symbol])
        found = list(self.differences(apple, ours))

        edited = self.ours.use((symbol, source))
        if edited:
            more = edited.read - ours.read
            if more - ours.possible:
                found.append(f'the fix uses more: {listed(more - ours.possible)}')
            if more & apple.possible - apple.read:
                found.append(f"the fix reads {listed(more)}, unclear in Apple's version")
        self.note(symbol, 'replaced', found)

    def note(self, symbol, kind, differences):
        if differences:
            self.different[symbol] = kind
            print(f'{kind}: {short(symbol)}\n    ' + '\n    '.join(differences) + f'\n    {symbol}')

    def compare_callers(self):
        """what Apple's code puts into the registers before it calls a function, against what our code does"""
        sites = {}
        for piece in self.collector.pieces.values():
            for offset, kind, target, *_ in piece.references if piece.is_code else ():
                if kind == CALL and target[0] == 'apple':
                    sites.setdefault(target[1], []).append(bytes(piece.data[max(0, offset - BEFORE_CALL):offset]))

        for symbol in self.called:
            self.compare_kinds(symbol, 'called', sites.get(self.library.names[symbol], []))
        for symbol in self.replaced:
            self.compare_kinds(symbol, 'replaced', self.sites_in_source(symbol))

    def sites_in_source(self, symbol):
        for source in self.objects.mentions.get(symbol, ())[:SITES]:
            file = self.objects.load('arm64', source)
            for user, calls in file.users().get(symbol, {}).items():
                if not calls or not file.is_function(user):
                    continue
                section, start, _ = file.body(user)
                for offset, relocation in file.references(user):
                    if relocation.kind == CALL and file.symbols[relocation.symbol].name == symbol:
                        yield file.bytes_between(section, start + max(0, offset - BEFORE_CALL), start + offset)

    def compare_kinds(self, symbol, kind, ours):
        if symbol in self.settled or symbol in self.moved:
            return
        address = self.library.names[symbol]
        theirs = [self.library.read(place - BEFORE_CALL, BEFORE_CALL) for place in self.callers.places(symbol)[:SITES]]
        theirs, ours = ([argument_kinds(code) for code in itertools.islice(side, SITES)] for side in (theirs, ours))
        if not theirs or not ours:
            return

        found = []
        for register in ARGUMENTS[:8]:
            apple, own = ({side.get(register) for side in sides} - {'zero'} for sides in (theirs, ours))
            for one, other, text in (apple, own, "Apple's callers put a number into {}, ours an address"), (own, apple, "our callers put a number into {}, Apple's an address"):
                if one and other and one <= {'number', 'constant'} and other <= {'address', 'whole'} and ('number' in one or 'address' in other):
                    found.append(text.format(register))
        self.note(symbol, kind, found)

    def differences(self, apple, ours):
        for text, registers_ in (
            ('only ours uses', ours.read - apple.read - apple.handed_on),
            ('only Apple uses', apple.read - ours.read - ours.handed_on),
            ("an address in ours, a value in Apple's", (ours.pointers & apple.read) - apple.pointers),
            ("an address in Apple's, a value in ours", (apple.pointers & ours.read) - ours.pointers),
            ("an address in ours, only handed on in Apple's", (ours.pointers & apple.handed_on) - apple.pointers - apple.read),
            ("an address in Apple's, only handed on in ours", (apple.pointers & ours.handed_on) - ours.pointers - ours.read),
        ):
            if registers_:
                yield f'{text}: {listed(registers_)}'
        if apple.stack != ours.stack:
            yield f"on the stack: {sorted(apple.stack)} in Apple's, {sorted(ours.stack)} in ours"

        for register in ARGUMENTS[:9]:
            theirs, mine = ({place[1:] for place in use.places if place[0] == register} for use in (apple, ours))
            if theirs and mine and self.is_another_thing(theirs, mine):
                yield f"{register} leads to {places(theirs - mine)} in Apple's, {places(mine - theirs)} in ours"

    def is_another_thing(self, theirs, mine):
        """the same register with something else in it: hardly any place in common, or a pointer where the other has a small number"""
        if self.chip == 'arm64e':
            step = lambda offset: offset + DOCUMENT_STEP if offset >= DOCUMENT_FROM else offset
            theirs = theirs | {(tuple(map(step, way)), step(distance), size) for way, distance, size in theirs}

        words = [{(way, distance // 8) for way, distance, _ in side} for side in (theirs, mine)]
        if len(words[0] & words[1]) < min(map(len, words)) / 2:
            return True

        followed = [0 in {way[0] for way, _, _ in side if way} for side in (theirs, mine)]
        small = [is_small_at_start(side) for side in (theirs, mine)]
        return followed[1] and small[0] and not followed[0] or followed[0] and small[1] and not followed[1]

    def compare_results(self):
        """a result that our code reads although nobody in Apple's library does may not be there"""
        readers = {}
        for symbol, source in self.replaced.items():
            code = self.own_code.fetch((symbol, source))
            for offset, target in (code[1] if code else {}).items():
                if target and target[0] in self.called and reads_result(code[0], offset + 4):
                    readers.setdefault(target[0], symbol)

        for symbol, reader in readers.items():
            calls = self.callers.places(symbol)[:400]
            if not calls or symbol in self.settled or symbol.startswith('_objc'):
                continue
            if not any(reads_result(self.library.read(address + 4, 64), 0) for address in calls):
                self.note(symbol, 'called', [f"nobody in Apple's library reads its result ({len(calls)} calls), {short(reader)} does"])

    def is_unused(self, symbol, seen=()):
        """whether a function is replaced, or only replaced functions lead to it"""
        if symbol in self.replaced:
            return True
        if symbol in seen or symbol in self.settled or self.library.names[symbol] in self.callers.held:
            return False

        callers = self.callers.names(symbol) - {symbol}
        return bool(callers) and all(self.is_unused(caller, (*seen, symbol)) for caller in callers)

    def add_own_copies(self):
        if not self.different:
            return
        for symbol, kind in self.different.items():
            callers = self.callers.names(symbol) if kind == 'replaced' else ()
            left = [caller for caller in callers if not self.is_unused(caller)]
            if kind == 'replaced' and (left or not callers):
                raise SystemExit(f'Apple still calls {short(symbol)}: {", ".join(map(short, left)) or "through a pointer"}')

        path = f'{LISTS}/{self.name}-{self.chip}.txt'
        lines = [line for line in open(path) if line.split()[1] not in self.different]
        for symbol, kind in self.different.items():
            source = self.replaced[symbol] if kind == 'replaced' else self.objects.fixed(self.own_code.source_of(symbol))
            lines.append(f'own {symbol} {source}\n')
        with open(path, 'w') as out:
            out.writelines(lines)
        print(f'{len(self.different)} more functions of our own; run find_functions.py and this again')
        sys.exit(RUN_AGAIN)


def put_back(use, moves):
    """what Apple's version uses, in the registers that our version sees after moved-arguments.txt"""
    targets = {f'x{target}' for target, _, _ in moves}
    sources = {f'x{source}' for _, source, _ in moves}

    def moved(names):
        holds = {register: register in names for register in ARGUMENTS[:9]}
        for target, source, _ in moves:
            holds[f'x{target}'] = holds[f'x{source}']
        kept = {register for register, used in holds.items() if used and (register in targets or register not in sources)}
        return frozenset(kept | {register for register in names if register[0] == 'v'})

    found = set()
    for target, source, is_address in moves:
        for register, way, distance, size in use.places:
            if register == f'x{source}':
                found.add((f'x{target}', (0, *way) if is_address else way, distance, size))
        if is_address:
            found.add((f'x{target}', (), 0, 8))

    return use._replace(read=moved(use.read), pointers=moved(use.pointers), numbers=moved(use.numbers), possible=moved(use.possible),
                        handed_on=moved(use.handed_on), places=frozenset(found))


def argument_kinds(code):
    """what the instructions before a call put into x0 to x7: a number of 32 bits, a constant, an address or a whole register"""
    kinds = {}
    for instruction in reversed(list(disassembler.disasm(code, 0))):
        if instruction.id == 0 or instruction.mnemonic in CALLS_AND_ENDS:
            break
        written = set(registers(instruction)[1]) & set(ARGUMENTS[:8]) - kinds.keys()
        for register in written:
            kinds[register] = kind_of_value(instruction, register)
    return kinds


def kind_of_value(instruction, register):
    name, operands = instruction.mnemonic, instruction.operands
    halves = [operand for operand in operands if operand.type == ARM64_OP_REG and disassembler.reg_name(operand.reg) == f'w{register[1:]}']
    constant = name in ('mov', 'movz', 'movn') and operands[1].type == ARM64_OP_IMM
    if constant or instruction.op_str.endswith((', wzr', ', xzr')) and name == 'mov':
        return 'constant' if halves and constant and operands[1].imm else 'zero'
    if halves:
        return 'number'
    if name in ('adr', 'adrp') or name in ('add', 'sub') and operands[-1].type == ARM64_OP_IMM:
        return 'address'
    return 'whole'


def is_small_at_start(side):
    sizes = {size for way, distance, size in side if not way and distance == 0}
    return bool(sizes) and max(sizes) < 8


def reads_result(code, start):
    """whether x0 is used after a call"""
    for instruction in disassembler.disasm(code[start:start + 64], 0):
        if instruction.id == 0 or instruction.mnemonic in ('bl', 'blr', 'blraa', 'b', 'ret', 'brk'):
            return False
        read, written = registers(instruction)
        if 'x0' in read:
            return True
        if 'x0' in written:
            return False
    return False


def listed(names):
    return ' '.join(sorted(names))


def places(found):
    texts = ('->'.join(hex(offset) for offset in (*way, distance)) + f'/{size}' for way, distance, size in sorted(found)[:7])
    return ' '.join(texts) or 'nothing else'


if __name__ == '__main__':
    library, chip, work = sys.argv[1:]
    sys.setrecursionlimit(50000)
    ArgumentCheck(library, chip, os.path.abspath(work)).run()

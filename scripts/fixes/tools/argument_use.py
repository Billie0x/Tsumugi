"""works out what a function does with its arguments, by following its instructions along every path

A register can hold an argument, or a value that was read from memory behind one. Both are written as (argument, way, distance):
(x0, (), 0) is the argument itself, (x0, (), 16) is that plus 16, and (x0, (8,), 0) is what lies 8 bytes behind it.
The stack pointer is followed in the same way, as (sp, (), distance), so a value that is put on the stack isn't lost."""
import collections, functools, re
from collections import namedtuple
import capstone
from capstone.arm64 import ARM64_OP_IMM, ARM64_OP_MEM, ARM64_OP_REG

# read       arguments whose value matters
# pointers   the ones that are used as an address
# numbers    the ones that are used as a number of 32 bits, which an address never is
# possible   the ones that might be used by something that can't be followed
# length     number of instructions
# stack      offsets of the arguments that arrive on the stack
# handed_on  the ones that the function puts into a register for a call
# places     (argument, way, distance, size) of everything that is read or written behind an argument
Use = namedtuple('Use', 'read pointers numbers possible length stack handed_on places')
NOTHING = Use(*[frozenset()] * 4, 0, *[frozenset()] * 3)

ARGUMENTS = [f'x{number}' for number in range(9)] + [f'v{number}' for number in range(8)]
RESULTS = 'x0', 'x1', 'v0', 'v1', 'v2', 'v3'
LOST_IN_CALLS = [f'x{number}' for number in range(19)] + [f'v{number}' for number in (*range(8), *range(16, 32))]
NONE = frozenset()
UNTOUCHED = {register: frozenset([(register, (), 0)]) for register in ARGUMENTS}
STACK = 'sp'
AT_START = {**UNTOUCHED, STACK: frozenset([(STACK, (), 0)])}

MANY_PLACES = 6
LONGEST_WAY = 1

# what lies this close behind an address on the stack may belong to the same object
STACK_OBJECT = 64
DEEPEST_CALL = 400

COPIES = {'mov', 'fmov', 'add', 'sub', 'and', 'orr', 'sxtw', 'uxtw', 'ubfx', 'sbfx', 'lsl', 'lsr'}
COMPARISONS = {'cmp', 'cmn', 'tst', 'ccmp', 'ccmn', 'fcmp', 'fccmp', 'fcmpe'}
FIRST_IS_RESULT = set('asr lsl lsr ror ubfx ubfiz sbfx sbfiz sxtb sxth sxtw uxtb uxth uxtw ushr umov smov mvni adds subs ands movi'.split())
LOADS = 'ldr', 'ldp', 'ldur', 'ldar', 'ldapr'
STORES = 'str', 'stp', 'stur'
ONLY_LOW_BITS = 'tbz', 'tbnz', 'tst', 'and', 'ands', 'ubfx'
SIGNATURE_CHECKS = 'autd', 'xpacd'
PAIRS = 'ldp', 'stp', 'ldnp', 'stnp', 'ldpsw'
STATUS_FIRST = 'stx', 'stlx', 'cas', 'swp', 'ldadd', 'ldset', 'ldclr'
TABLE_LOADS = 'ldrsw', 'ldrh', 'ldrb', 'ldrsh', 'adr'
BLOCK_ENDS = 'b', 'ret', 'retab', 'br', 'braa', 'brk'
SIZES = {'x': 8, 'w': 4, 'q': 16, 'd': 8, 's': 4, 'h': 2, 'b': 1}

disassembler = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
disassembler.detail = True
disassembler.skipdata = True


@functools.lru_cache(None)
def part_name(number):
    return disassembler.reg_name(number) or ''


@functools.lru_cache(None)
def register_name(number):
    """x or v and the number, whatever part of the register an instruction names"""
    name = part_name(number)
    match = re.fullmatch(r'([wxbhsdqv])(\d+)', name)
    if match:
        return ('x' if match[1] in 'wx' else 'v') + match[2]
    return {'fp': 'x29', 'lr': 'x30'}.get(name, name)


def registers(instruction):
    """(registers it reads, registers it writes); capstone mixes some of them up"""
    named = [register_name(operand.reg) for operand in instruction.operands if operand.type == ARM64_OP_REG]
    if instruction.mnemonic in COMPARISONS:
        return named, ['nzcv']
    if instruction.mnemonic in FIRST_IS_RESULT or instruction.mnemonic == 'fmov' and len(named) == 1:
        return named[1:], named[:1]

    read, written = instruction.regs_access()
    return [register_name(number) for number in read], [register_name(number) for number in written]


def operand_size(operand):
    if operand.type != ARM64_OP_REG:
        return 8
    return SIZES.get((part_name(operand.reg) or 'x')[0], 8)


def bytes_touched(instruction):
    name, operands = instruction.mnemonic, instruction.operands
    if name.startswith(STATUS_FIRST):
        size = operand_size(operands[1])
    elif name.endswith('b'):
        size = 1
    elif name.endswith('h'):
        size = 2
    elif name.endswith('sw'):
        size = 4
    else:
        size = operand_size(operands[0])
    return size * 2 if name in PAIRS else size


def shifted(operand):
    return operand.imm << (operand.shift.value if operand.shift.type else 0)


def arguments_in(values):
    """the arguments themselves, without what lies behind them"""
    return {argument for argument, way, _ in values if not way and argument != STACK}


def stack_places(values):
    return [distance for argument, way, distance in values if argument == STACK and not way and distance is not None]


def simplify(values):
    """a register that may hold many different places behind an argument, as in a loop, counts as an unknown place from then on"""
    count = collections.Counter((argument, way) for argument, way, _ in values)
    unknown = {start for start, number in count.items() if number > MANY_PLACES} | {value[:2] for value in values if value[2] is None}
    return frozenset((*value[:2], None) if value[:2] in unknown else value for value in values) if unknown else values


def stack_arguments(instructions):
    frame_size, has_frame, offsets = 0, False, set()
    for index, instruction in enumerate(instructions):
        if instruction.id == 0:
            continue
        name, operands, words = instruction.mnemonic, instruction.operands, instruction.op_str

        if index < 16 and name == 'sub' and words.startswith('sp, sp, #'):
            frame_size += shifted(operands[2])
        if index < 16 and name == 'stp' and '[sp, #-' in words and words.endswith('!'):
            frame_size -= operands[2].mem.disp
        if name == 'add' and words.startswith('x29, sp') or words == 'x29, sp':
            has_frame = True

        if name.startswith('ld') and operands and operands[-1].type == ARM64_OP_MEM:
            memory = operands[-1].mem
            base = register_name(memory.base)
            places = [memory.disp]
            if name in ('ldp', 'ldnp'):
                places.append(memory.disp + bytes_touched(instruction) // 2)
            for place in places:
                if base == 'x29' and has_frame and place >= 16:
                    offsets.add(place - 16)
                if base == 'sp' and frame_size and place >= frame_size and not memory.index:
                    offsets.add(place - frame_size)

    return frozenset(offsets)


class FunctionWalk:
    """goes through a function block by block, and again through those that later paths reach with something new"""

    def __init__(self, reader, code, calls, depth):
        self.reader, self.calls, self.depth = reader, calls, depth
        self.instructions = list(disassembler.disasm(code, 0))
        self.touched, self.tables = {}, {}
        self.branch_targets = {self.target(instruction) for instruction in self.instructions if self.is_plain_branch(instruction)}

        # what the registers hold where a block starts, on all paths together, and the blocks that still have to be gone through
        self.held, self.waiting = {}, set()
        self.read, self.pointers, self.numbers, self.possible, self.handed_on, self.places = (set() for _ in range(6))

    def is_plain_branch(self, instruction):
        name = instruction.mnemonic
        return instruction.id != 0 and (name == 'b' and instruction.address not in self.calls or name.startswith(('b.', 'cb', 'tb')))

    @staticmethod
    def target(instruction):
        return int(instruction.operands[-1].imm) // 4

    def registers(self, instruction):
        if instruction.address not in self.touched:
            self.touched[instruction.address] = registers(instruction)
        return self.touched[instruction.address]

    def result(self):
        self.arrive(0, AT_START)
        while self.waiting:
            index = min(self.waiting)
            self.waiting.remove(index)
            holds = dict(self.held[index])

            while index is not None:
                index, holds = self.step(index, holds)
                if index is not None and (index in self.branch_targets or index >= len(self.instructions)):
                    self.arrive(index, holds)
                    index = None

        first, last = (self.read, self.pointers, self.numbers, self.possible), (self.handed_on, self.places)
        return Use(*map(frozenset, first), len(self.instructions), stack_arguments(self.instructions), *map(frozenset, last))

    def arrive(self, index, holds):
        """adds what the registers hold on this path to the other paths that lead to a block"""
        if not 0 <= index < len(self.instructions):
            return
        if index not in self.held:
            self.held[index] = dict(holds)
            self.waiting.add(index)
            return

        known = self.held[index]
        for register, values in holds.items():
            before = known.get(register, NONE)
            together = before if values <= before else simplify(before | values)
            if together != before:
                known[register] = together
                self.waiting.add(index)

    def step(self, index, holds):
        instruction = self.instructions[index]
        name = instruction.mnemonic
        if instruction.id == 0 or name == 'brk':
            return None, holds

        if name == 'bl' or name == 'b' and instruction.address in self.calls:
            self.follow_call(instruction, holds)
            return (None if name == 'b' else index + 1), self.after_call(holds)
        if name in ('ret', 'retaa', 'retab'):
            # the second register of a result only counts when something was put there
            changed = [register for register in RESULTS if register in ('x0', 'v0') or holds.get(register) != UNTOUCHED[register]]
            self.note_possible(holds, changed)
            return None, holds
        if name.startswith(('blr', 'br')):
            return self.follow_pointer(index, holds)

        self.move_values(instruction, holds)
        if name == 'b':
            return self.target(instruction), holds
        if name.startswith(('b.', 'cb', 'tb')):
            self.arrive(self.target(instruction), holds)
        return index + 1, holds

    def note_possible(self, holds, names):
        for register in names:
            self.possible |= arguments_in(holds.get(register, ()))

    @staticmethod
    def after_call(holds):
        return {register: values for register, values in holds.items() if register not in LOST_IN_CALLS}

    def follow_call(self, instruction, holds):
        callee = NOTHING
        if any(holds.get(register) for register in ARGUMENTS):
            key = self.calls.get(instruction.address)
            callee = self.reader.use(key, self.depth + 1) if key else None

        for register in ARGUMENTS:
            values = holds.get(register)
            if not values:
                continue
            named = arguments_in(values)
            self.follow_stack(register, values, callee, holds)

            # A register that was filled for this call counts. One that merely still holds an argument hardly does.
            filled = values != UNTOUCHED[register] or callee is not None and register in callee.handed_on
            if filled and (callee is None or register in callee.possible):
                self.handed_on |= named

            if callee is None:
                self.possible |= named
                continue
            if register in callee.read:
                self.read |= named
            if register in callee.pointers:
                self.pointers |= named
            if register in callee.numbers:
                self.numbers |= named
            if register in callee.possible:
                self.possible |= named
            self.add_places(register, values, callee)

    def follow_stack(self, register, values, callee, holds):
        """an address on the stack is handed to a function, which can read the arguments that were put there"""
        for start in stack_places(values):
            if callee is None or register in callee.possible:
                for name, stored in holds.items():
                    if name[0] == STACK and start <= name[1] < start + STACK_OBJECT:
                        self.possible |= arguments_in(stored)
                        self.handed_on |= arguments_in(stored)
            for argument, way, distance, _ in callee.places if callee else ():
                if argument == register:
                    stored = arguments_in(holds.get((STACK, start + (way[0] if way else distance)), ()))
                    self.read |= stored
                    if way:
                        self.pointers |= stored

    def add_places(self, register, values, callee):
        """what the called function reads behind its argument, seen from here"""
        for argument, way, distance, size in callee.places:
            if argument != register:
                continue
            for mine, start, offset in values:
                if offset is None or mine == STACK or len(start) + len(way) > LONGEST_WAY:
                    continue
                if way:
                    self.places.add((mine, start + (offset + way[0],) + way[1:], distance, size))
                else:
                    self.places.add((mine, start, offset + distance, size))

    def follow_pointer(self, index, holds):
        instruction = self.instructions[index]
        for register in self.registers(instruction)[0]:
            self.read |= arguments_in(holds.get(register, ()))

        if instruction.mnemonic.startswith('blr'):
            self.note_possible(holds, ARGUMENTS)
            return index + 1, self.after_call(holds)

        before = self.instructions[max(0, index - 8):index]
        if any(earlier.mnemonic in TABLE_LOADS for earlier in before):
            # A jump table leads to every block that no branch leads to and that the code before it can't run into.
            if index not in self.tables:
                self.tables[index] = [block for block in range(1, len(self.instructions))
                                      if block not in self.held and block not in self.branch_targets
                                      and self.instructions[block - 1].mnemonic in BLOCK_ENDS]
            for block in self.tables[index]:
                self.arrive(block, holds)
        else:
            self.note_possible(holds, ARGUMENTS)
        return None, holds

    def move_values(self, instruction, holds):
        """changes what the registers hold as an instruction does that isn't a call or a jump"""
        name, operands = instruction.mnemonic, instruction.operands
        if name.startswith(SIGNATURE_CHECKS):
            return

        copied = self.copied_registers(instruction)
        loaded = self.follow_memory(instruction, holds)
        self.note_reads(instruction, holds, copied)

        kept = holds.get(copied[1]) if copied else None
        if kept and name not in ('mov', 'fmov'):
            step = None
            if name in ('add', 'sub') and len(operands) == 3:
                step = shifted(operands[2]) * (1 if name == 'add' else -1)
            kept = frozenset((argument, way, None if distance is None or step is None else distance + step)
                             for argument, way, distance in kept)

        for register in self.registers(instruction)[1]:
            holds.pop(register, None)
        if kept:
            holds[copied[0]] = simplify(kept)
        for register, values in loaded:
            holds[register] = simplify(values)
            if not values:
                del holds[register]

    @staticmethod
    def copied_registers(instruction):
        """(to, from) if the result still depends on one register only"""
        operands = instruction.operands
        if instruction.mnemonic not in COPIES or len(operands) < 2:
            return None
        if operands[0].type != ARM64_OP_REG or operands[1].type != ARM64_OP_REG:
            return None
        if len(operands) > 2 and operands[2].type != ARM64_OP_IMM:
            return None
        return register_name(operands[0].reg), register_name(operands[1].reg)

    def follow_memory(self, instruction, holds):
        """notes the places a load or store touches; returns what its registers hold afterwards"""
        name, operands = instruction.mnemonic, instruction.operands
        memory = next((operand.mem for operand in operands if operand.type == ARM64_OP_MEM), None)
        if memory is None or not memory.base:
            return []

        base, loaded = register_name(memory.base), []
        moves_after = operands[-1].type == ARM64_OP_IMM and instruction.writeback
        offset = 0 if moves_after else memory.disp
        known = [value for value in holds.get(base, ()) if value[2] is not None]

        if instruction.writeback:
            step = operands[-1].imm if moves_after else offset
            moved = frozenset((argument, way, None if distance is None else distance + step) for argument, way, distance in holds.get(base, ()))
            if moved:
                loaded.append((base, moved))

        if memory.index or name.startswith('prf'):
            return loaded

        size = bytes_touched(instruction)
        for place in stack_places(known):
            loaded += self.use_stack(instruction, place + offset, holds)

        known = [value for value in known if value[0] != STACK]
        for argument, way, distance in known:
            self.places |= {(argument, way, distance + offset + part, min(size, 8)) for part in range(0, size, 8)}

        if name in LOADS:
            for number, operand in enumerate(operands[:2] if name == 'ldp' else operands[:1]):
                if not part_name(operand.reg).startswith('x'):
                    continue
                values = frozenset((argument, way + (distance + offset + 8 * number,), 0)
                                   for argument, way, distance in known if len(way) < LONGEST_WAY)
                if values:
                    loaded.append((register_name(operand.reg), values))
        return loaded

    @staticmethod
    def use_stack(instruction, place, holds):
        """a store or load on the stack moves values between the registers and (sp, distance)"""
        name, operands = instruction.mnemonic, instruction.operands
        registers_ = operands[:2] if name in PAIRS else operands[:1]
        for number, operand in enumerate(registers_):
            register, there = register_name(operand.reg), (STACK, place + number * operand_size(operand))
            if name in STORES:
                yield there, holds.get(register, frozenset())
            elif name in LOADS and holds.get(there):
                yield register, holds[there]

    def note_reads(self, instruction, holds, copied):
        name, operands = instruction.mnemonic, instruction.operands
        bases = {register_name(operand.mem.base) for operand in operands if operand.type == ARM64_OP_MEM}
        clears = name in ('eor', 'and', 'sub') and len(operands) == 3 and all(
            operand.type == ARM64_OP_REG and operand.reg == operands[1].reg for operand in operands[1:])

        halves = {register_name(operand.reg) for operand in operands if operand.type == ARM64_OP_REG
                  and part_name(operand.reg).startswith('w')} - bases
        if name in ONLY_LOW_BITS:
            halves = set()

        for register in self.registers(instruction)[0]:
            values = holds.get(register)
            if not values or clears:
                continue
            if register in halves:
                self.numbers |= arguments_in(values)
            if copied and name in ('mov', 'fmov') and register == copied[1]:
                continue
            self.read |= arguments_in(values)
            if register in bases:
                self.pointers |= arguments_in(values)


class ArgumentReader:
    """FETCH gives (bytes, {offset of a call: key of the called function or None}) for a key, or None if there is no code"""

    def __init__(self, fetch):
        self.fetch = fetch
        self.finished, self.running, self.unfinished = {}, {}, {}
        self.outermost = DEEPEST_CALL + 1

    def use(self, key, depth=0):
        """Functions that call each other in a circle are worked out together: the first is right after one pass, the others get a second."""
        if key in self.finished:
            return self.finished[key]
        if key in self.unfinished:
            use, outermost = self.unfinished[key]
            self.outermost = min(self.outermost, outermost)
            return use
        if key in self.running:
            self.outermost = min(self.outermost, self.running[key])
            return NOTHING
        if depth > DEEPEST_CALL:
            self.outermost = 0
            return NOTHING
        code = self.fetch(key)
        if code is None:
            self.finished[key] = None
            return None

        before, self.outermost = self.outermost, depth
        self.running[key] = depth
        use = FunctionWalk(self, *code, depth).result()
        del self.running[key]
        outermost = self.outermost
        self.outermost = min(before, outermost)
        if outermost < depth:
            self.unfinished[key] = use, outermost
            return use

        self.finished[key] = use
        self.finish_circle(depth)
        self.outermost = min(before, outermost)
        return use

    def finish_circle(self, depth):
        circle = [key for key, (_, outermost) in self.unfinished.items() if outermost >= depth]
        for key in circle:
            self.running[key] = -1
        for key in circle:
            del self.running[key]
            self.finished[key] = FunctionWalk(self, *self.fetch(key), depth + 1).result()
            del self.unfinished[key]

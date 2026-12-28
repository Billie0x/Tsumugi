"""finds instructions in the code of a library, so that a fix never depends on an address"""
import array, struct
from collections import namedtuple

SEGMENT, CAN_RUN = 0x19, 4
NOTHING = 0xD503201F

Code = namedtuple('Code', 'offset address words')


def code_segments(data):
    offset = 32
    for _ in range(struct.unpack_from('<I', data, 16)[0]):
        command, size = struct.unpack_from('<II', data, offset)
        if command == SEGMENT and struct.unpack_from('<i', data, offset + 60)[0] & CAN_RUN:
            address, _, start, length = struct.unpack_from('<4Q', data, offset + 24)
            yield Code(start, address, array.array('I', bytes(data[start:start + length // 4 * 4])))
        offset += size


def is_call(word):
    return word & 0xFC000000 == 0x94000000


def call_distance(word):
    """in instructions"""
    distance = word & 0x3FFFFFF
    return distance - ((distance >> 25) << 26)


def remove(data, offset):
    struct.pack_into('<I', data, offset, NOTHING)

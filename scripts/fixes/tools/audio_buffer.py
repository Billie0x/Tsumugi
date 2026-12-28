"""CVE-2026-43726: AudioBufferSourceNode::setBufferForBindings always locks the buffer

The function only kept a page from taking the audio data away while a sound was playing or about to play:
    if (state == 2 || state == 1) lock      ldar w9; cmp w9, #2; b.eq lock; ldar w8; cmp w8, #1; b.ne skip
Without the last branch it always does, as in Apple's version since iOS 26.5.2. The part that was skipped starts with a call that
passes false, which tells this place from others like it."""
from instructions import code_segments, is_call, remove

LOAD_STATE, COMPARE_2, COMPARE_1 = 0x88DFFC00, 0x7100081F, 0x7100041F
IF_EQUAL_SKIP_3, PASS_FALSE = 0x54000080, 0x52800001


def is_state_check(words, index):
    first, compare, branch, second, compare_again, skip = words[index:index + 6]
    if compare & 0xFFFFFC1F != COMPARE_2 or branch != IF_EQUAL_SKIP_3 or compare_again & 0xFFFFFC1F != COMPARE_1:
        return False
    if skip & 0xFF00001F != 0x54000001:
        return False

    same_place = first >> 5 & 31 == second >> 5 & 31
    return first & 0xFFFFFC00 == LOAD_STATE and second & 0xFFFFFC00 == LOAD_STATE and same_place


def places(data):
    for code in code_segments(data):
        words = code.words
        for index in range(2, len(words) - 40):
            if words[index + 2] != IF_EQUAL_SKIP_3 or not is_state_check(words, index):
                continue
            branch = index + 5
            skipped = words[branch + 1:min(branch + (words[branch] >> 5 & 0x7FFFF), index + 60)]
            if any(word == PASS_FALSE and is_call(following) for word, following in zip(skipped, skipped[1:])):
                yield code.offset + 4 * branch


def fix(data):
    found = list(places(data))
    assert len(found) == 1, 'the check in setBufferForBindings is not there exactly once'
    remove(data, found[0])

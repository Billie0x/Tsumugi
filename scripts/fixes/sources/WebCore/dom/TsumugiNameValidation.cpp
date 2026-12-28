#include "config.h"

#include <wtf/ASCIICType.h>
#include <wtf/text/LChar.h>

namespace WebCore {

// https://dom.spec.whatwg.org/#valid-element-local-name, without "=" because attribute names go through here too
template<typename CharacterType>
static inline bool isValidName(const CharacterType* characters, unsigned length)
{
    if (!length)
        return true;

    bool startsWithLetter = isASCIIAlpha(characters[0]);
    if (!startsWithLetter && characters[0] != ':' && characters[0] != '_' && isASCII(characters[0]))
        return false;

    for (unsigned i = 1; i < length; ++i) {
        auto character = characters[i];
        if (!isASCII(character) || isASCIIAlphanumeric(character) || character == '-' || character == '.' || character == ':' || character == '_')
            continue;

        if (!startsWithLetter || !character || isASCIIWhitespace(character) || character == '/' || character == '>' || character == '=')
            return false;
    }

    return true;
}

__attribute__((visibility("default"))) bool isValidUnusualName(const LChar*, unsigned) asm("__ZN7WebCoreL19isValidNameNonASCIIEPKhj");
__attribute__((visibility("default"))) bool isValidUnusualName(const UChar*, unsigned) asm("__ZN7WebCoreL19isValidNameNonASCIIEPKDsj");

bool isValidUnusualName(const LChar* characters, unsigned length)
{
    return isValidName(characters, length);
}

bool isValidUnusualName(const UChar* characters, unsigned length)
{
    return isValidName(characters, length);
}

}

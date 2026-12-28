// Newer SDKs raised the address limit to 8 TiB. iOS 14-17 on arm64 and Apple's own iOS 17 build use this one, and the engine's memory cage sizes follow from it.
#include_next <mach/arm/vm_param.h>
#undef MACH_VM_MAX_ADDRESS_RAW
#define MACH_VM_MAX_ADDRESS_RAW 0x0000000FC0000000ULL

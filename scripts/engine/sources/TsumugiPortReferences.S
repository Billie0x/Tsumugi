// Only iOS 14 and 15 need TsumugiOld's version. Later ones have a working mach_port_get_refs.
.text
.private_extern _TsumugiPortReferences
.globl _TsumugiPortReferences
.p2align 2
_TsumugiPortReferences:
    b _mach_port_get_refs

#pragma once

#include <mach-o/dyld_images.h>
#include <mach/mach.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern kern_return_t mach_vm_read_overwrite(vm_map_t task, uint64_t address, uint64_t size, uint64_t data, uint64_t *got);
extern kern_return_t mach_vm_region_recurse(vm_map_t map, uint64_t *address, uint64_t *size, natural_t *depth, vm_region_recurse_info_t info, mach_msg_type_number_t *count);

// usage: level PID...   as root: what the JavaScript engine of a running page process may do, read from its own memory
#include "level.h"

static mach_port_t task;

static int TsumugiRead(uint64_t address, void *to, uint64_t size) {
	uint64_t got = 0;
	return !mach_vm_read_overwrite(task, address, size, (uint64_t)to, &got) && got == size;
}

static uint64_t TsumugiEngine(void) {
	struct task_dyld_info info;
	mach_msg_type_number_t count = TASK_DYLD_INFO_COUNT;
	uint64_t head[2];

	if (task_info(task, TASK_DYLD_INFO, (task_info_t)&info, &count) || !TsumugiRead(info.all_image_info_addr, head, sizeof head)) return 0;

	for (uint32_t i = 0; i < head[0] >> 32; i++) {
		uint64_t image[3];
		char path[1024] = {0};
		if (!TsumugiRead(head[1] + i * 24, image, sizeof image)) continue;

		for (int k = 0; k < 1023 && TsumugiRead(image[1] + k, path + k, 1) && path[k]; k++);
		if (strstr(path, "TsumugiJavaScriptCore")) return image[0];
	}

	return 0;
}

static uint64_t TsumugiCodeMemory(void) {
	uint64_t address = 0, size = 0, total = 0;
	for (natural_t depth = 0;;) {
		struct vm_region_submap_info_64 info;
		mach_msg_type_number_t count = VM_REGION_SUBMAP_INFO_COUNT_64;

		if (mach_vm_region_recurse(task, &address, &size, &depth, (vm_region_recurse_info_t)&info, &count)) return total;
		if (info.is_submap) {
			depth++;
			continue;
		}

		if (info.user_tag == VM_MEMORY_JAVASCRIPT_JIT_EXECUTABLE_ALLOCATOR || (info.protection & 6) == 6) total += size;
		address += size;
	}
}

int main(int count, char **arguments) {
	uint64_t config = strtoull(arguments[1], NULL, 16);

	for (int i = 2; i < count; i++) {
		int pid = atoi(arguments[i]);
		kern_return_t failure = task_for_pid(mach_task_self(), pid, &task);
		if (failure) {
			printf("%d %s\n", pid, mach_error_string(failure));
			continue;
		}

		uint64_t engine = TsumugiEngine();
		uint8_t o[0x710] = {0};
		if (!engine || !TsumugiRead(engine + config, o, sizeof o)) {
			printf("%d engine not found\n", pid);
			continue;
		}

		int level = !o[0x241] ? 0 : o[0x6bd] ? 3
			: o[0x243]						 ? 2
											 : 1;
		printf("%d level=%d jit=%d baseline=%d dfg=%d ftl=%d regexp=%d wasm=%d bbq=%d omg=%d disabled=%d code=%lluK\n", pid, level, o[0x241], o[0x242], o[0x243], o[0x413], o[0x244], o[0x6bd], o[0x6ff], o[0x700], o[0x1da], TsumugiCodeMemory() / 1024);
	}
}

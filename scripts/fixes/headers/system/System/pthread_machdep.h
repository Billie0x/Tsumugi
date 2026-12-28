#pragma once

// Apple's own header isn't in the public SDK. These are the parts WebKit uses, with the two thread slots Tsumugi gives its WebKit (62 and 64 instead of 92 and 94), so Apple's copy in the same process keeps its own.

#include <pthread.h>
#include <stdint.h>

#define __PTK_FRAMEWORK_JAVASCRIPTCORE_KEY2 62
#define __PTK_FRAMEWORK_JAVASCRIPTCORE_KEY3 63	// only named, never used
#define __PTK_FRAMEWORK_JAVASCRIPTCORE_KEY4 64

#ifdef __cplusplus
extern "C" {
#endif

int pthread_key_init_np(int, void (*)(void *));

static inline __attribute__((always_inline)) void **TsumugiThreadSlots(void) {
	void **slots;
	__asm__("mrs %0, tpidrro_el0" : "=r"(slots));
	return (void **)((uintptr_t)slots & ~(uintptr_t)7);
}

static inline __attribute__((always_inline)) void *_pthread_getspecific_direct(unsigned long slot) {
	return ((void *volatile *)TsumugiThreadSlots())[slot];
}

static inline __attribute__((always_inline)) int _pthread_setspecific_direct(unsigned long slot, const void *value) {
	((void *volatile *)TsumugiThreadSlots())[slot] = (void *)value;
	return 0;
}

#ifdef __cplusplus
}
#endif

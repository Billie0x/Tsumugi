// WebKit's public source includes this file for the JIT cage of the A15 and newer, but Apple keeps its own version private. This one was written for Tsumugi from what Apple's compiled engine in iOS 17.7 does. None of Apple's source was used.

#pragma once

#include <stdint.h>
#include <sys/mman.h>

#if __has_include(<ptrauth.h>)
#include <ptrauth.h>
#endif

// The kernel puts memory mapped with this extra flag inside the cage.
#define MAP_EXECUTABLE_FOR_JIT MAP_JIT
#define MAP_EXECUTABLE_FOR_JIT_WITH_JIT_CAGE (MAP_JIT | 0x10000)

// Set by the kernel in the page every process shares, if the chip has a cage.
#define JSC_JIT_CAGE_VERSION() (*reinterpret_cast<const volatile uint8_t*>(0xFFFFFC10DULL))

// Inside the cage, key B stays in JIT code and key A leaves it for a listed operation.
#define JSC_JIT_CAGED_CALL(type, targetGPR, tagGPR) do { \
        if constexpr (type == CallSignatureType::JITCall) \
            m_assembler.blrab(targetGPR, tagGPR); \
        else \
            m_assembler.blraa(targetGPR, tagGPR); \
    } while (0)

#define JSC_JIT_CAGED_FAR_JUMP(type, targetGPR, tagGPR) do { \
        if constexpr (type == JumpSignatureType::JITJump) \
            m_assembler.brab(targetGPR, tagGPR); \
        else \
            m_assembler.braa(targetGPR, tagGPR); \
    } while (0)

#define JSC_JIT_CAGED_RET() m_assembler.retab()

// Only code inside the cage can sign pointers to code inside the cage.
#define JSC_JIT_CAGE(pointer, tag) jitCagePtr(pointer, tag)

#define JSC_JIT_CAGE_COMPILE_IMPL(jit) do { \
        jit.tagPtr(GPRInfo::argumentGPR1, GPRInfo::argumentGPR0); \
        jit.move(CCallHelpers::TrustedImmPtr(tagCFunction<OperationPtrTag>(jitCagePtrGateAfter)), GPRInfo::argumentGPR1); \
        jit.farJump(GPRInfo::argumentGPR1, OperationPtrTag); \
    } while (0)

// While this bit is set, key A signs for the cage. Nothing in between may call a function, because its return address would be signed with the wrong key.
#define TSUMUGI_JIT_CAGE_SIGNING(change) do { \
        uint64_t state; \
        asm volatile("mrs %0, S3_4_C15_C15_6\n" change " %0, %0, #0x8000\n" "msr S3_4_C15_C15_6, %0\n" "isb\n" : "=&r"(state) : : "memory"); \
        if (UNLIKELY(g_wtfConfig.isPermanentlyFrozen)) \
            __builtin_trap(); \
    } while (0)

#define JSC_JIT_CAGED_POINTER_REGISTRATION() do { \
        struct Entry { void* operation; void* validator; }; \
        size_t capacity = end - begin; \
        auto* entries = static_cast<Entry*>(fastMalloc(std::max<size_t>(capacity, 1) * sizeof(Entry))); \
        size_t count = 0; \
        TSUMUGI_JIT_CAGE_SIGNING("orr"); \
        for (const auto* current = begin; current != end; ++current) { \
            void* operation = ptrauth_strip(current->operation, ptrauth_key_asia); \
            if (!operation) \
                continue; \
            void* validator = ptrauth_strip(current->operationWithValidation, ptrauth_key_asia); \
            entries[count].operation = operation; \
            entries[count].validator = ptrauth_sign_unauthenticated(validator, ptrauth_key_asia, static_cast<uintptr_t>(OperationPtrTag)); \
            ++count; \
        } \
        TSUMUGI_JIT_CAGE_SIGNING("bic"); \
        for (size_t i = 0; i < count; ++i) \
            map.add(entries[i].operation, entries[i].validator); \
        fastFree(entries); \
    } while (0)

// Every operation gets a second entry point that only goes on if the caller is JIT code.
#define TSUMUGI_JIT_CAGE_CHECK_CALLER(caller) \
    "adrp x9, _g_config@PAGE\n" \
    "add x9, x9, _g_config@PAGEOFF\n" \
    "ldp x8, x9, [x9]\n" \
    "cmp " caller ", x8\n" \
    "ccmp " caller ", x9, #2, hs\n" \
    "b.lo 1f\n" \
    "brk #0xc471\n" \
    "1:\n"

#define TSUMUGI_JIT_CAGE_ENTRY(name) \
    ".section __TEXT,__text,regular,pure_instructions\n" \
    ".balign 4\n" \
    ".globl _" name "Validate\n" \
    ".private_extern _" name "Validate\n" \
    "_" name "Validate:\n"

#define TSUMUGI_JIT_CAGE_NAME_IMPL(name) #name
#define TSUMUGI_JIT_CAGE_NAME(name) TSUMUGI_JIT_CAGE_NAME_IMPL(name)

#define JSC_DECLARE_JIT_OPERATION_VALIDATION(functionName) \
    extern "C" __attribute__((visibility("hidden"))) void functionName##Validate()

#define JSC_DECLARE_JIT_OPERATION_PROBE_VALIDATION(functionName) JSC_DECLARE_JIT_OPERATION_VALIDATION(functionName)

#define JSC_DEFINE_JIT_OPERATION_VALIDATION(functionName) \
    asm( \
        TSUMUGI_JIT_CAGE_ENTRY(TSUMUGI_JIT_CAGE_NAME(functionName)) \
        TSUMUGI_JIT_CAGE_CHECK_CALLER("x30") \
        "b _" TSUMUGI_JIT_CAGE_NAME(functionName) "\n" \
    )

// A probe may be placed anywhere, so it has to keep every register and flag.
#define JSC_DEFINE_JIT_OPERATION_PROBE_VALIDATION(functionName) \
    asm( \
        TSUMUGI_JIT_CAGE_ENTRY(TSUMUGI_JIT_CAGE_NAME(functionName)) \
        "stp x8, x9, [sp, #-16]!\n" \
        "mrs x8, nzcv\n" \
        "stp x8, x9, [sp, #-16]!\n" \
        TSUMUGI_JIT_CAGE_CHECK_CALLER("x30") \
        "ldp x8, x9, [sp], #16\n" \
        "msr nzcv, x8\n" \
        "ldp x8, x9, [sp], #16\n" \
        "b _" TSUMUGI_JIT_CAGE_NAME(functionName) "\n" \
    )

// The interpreter's entry points are local labels, so LowLevelInterpreter.cpp defines these.
#define LLINT_DECLARE_ROUTINE_VALIDATE(name) \
    extern "C" __attribute__((visibility("hidden"))) void name##Validate()

#define LLINT_ROUTINE_VALIDATE(name) ptrauth_strip(reinterpret_cast<void*>(name##Validate), ptrauth_key_asia)

#define TSUMUGI_JIT_CAGE_LLINT_ENTRY(name) \
    ".section __TEXT,__jsc_int,regular,pure_instructions\n" \
    ".balign 4\n" \
    ".globl _" #name "Validate\n" \
    ".private_extern _" #name "Validate\n" \
    "_" #name "Validate:\n"

#define TSUMUGI_JIT_CAGE_LLINT_CHECKED(name) \
    asm( \
        TSUMUGI_JIT_CAGE_LLINT_ENTRY(name) \
        "mov x10, x30\n" \
        "xpaci x10\n" \
        TSUMUGI_JIT_CAGE_CHECK_CALLER("x10") \
        "b L" #name "\n" \
    )

#define TSUMUGI_JIT_CAGE_LLINT_JUMP(name) \
    asm( \
        TSUMUGI_JIT_CAGE_LLINT_ENTRY(name) \
        "b L" #name "\n" \
    )

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

_Static_assert(sizeof(uintptr_t) == 4, "get_comp_data_1 requires RV32 ILP32");

typedef uint32_t alias_word __attribute__((__may_alias__));
extern volatile alias_word comp_1;

static inline uint32_t load_word(uintptr_t address)
{
    return *(const volatile alias_word *)address;
}

static inline uint8_t load_byte(uintptr_t address)
{
    return *(const volatile unsigned char *)address;
}

/*
 * Capture the raw a0 left by each call. The original function does not
 * synthesize a return value, even after calls whose result may be unused
 * by their C callers.
 */
#define CALL_CLOBBERS                                                    \
    "ra", "a2", "a3", "a4", "a5", "a6", "a7",                            \
    "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"

#define DEFINE_CALL1(wrapper, target)                                    \
    static inline uintptr_t wrapper(uintptr_t arg0)                       \
    {                                                                    \
        register uintptr_t r0 __asm__("a0") = arg0;                       \
        __asm__ volatile ("call " #target                                \
                          : "+r"(r0)                                     \
                          :                                              \
                          : "a1", CALL_CLOBBERS);                        \
        return r0;                                                       \
    }

#define DEFINE_CALL2(wrapper, target)                                    \
    static inline uintptr_t wrapper(uintptr_t arg0, uintptr_t arg1)        \
    {                                                                    \
        register uintptr_t r0 __asm__("a0") = arg0;                       \
        register uintptr_t r1 __asm__("a1") = arg1;                       \
        __asm__ volatile ("call " #target                                \
                          : "+r"(r0), "+r"(r1)                           \
                          :                                              \
                          : CALL_CLOBBERS);                              \
        return r0;                                                       \
    }

DEFINE_CALL1(tailroom, bt_mesh_ext_buf_simple_tailroom)
DEFINE_CALL1(elem_size, get_comp_1_elem_size)
DEFINE_CALL2(add_u8, bt_mesh_ext_buf_simple_add_u8)
DEFINE_CALL2(add_model, get_model_item)

static inline uintptr_t add_models(uintptr_t buf, uintptr_t elem,
                                   unsigned count_offset,
                                   unsigned base_offset, uintptr_t result)
{
    for (uint32_t i = 0; i < load_byte(elem + count_offset); ++i) {
        uintptr_t base = load_word(elem + base_offset);
        result = add_model(buf, base + (i << 3));
    }
    return result;
}

uintptr_t get_comp_data_1(void *buf, uintptr_t check_tailroom)
{
    const uintptr_t buffer = (uintptr_t)buf;
    uintptr_t result = buffer;
    uintptr_t comp = comp_1;
    uint32_t index = 0;
    uint32_t offset = 0;

    if (load_word(comp) == 0)
        return result;

    do {
        uintptr_t elem = load_word(comp + 4u) + offset;

        if (check_tailroom != 0) {
            uintptr_t room = tailroom(buffer);
            result = elem_size(elem);
            if (room < result)
                return result;
        }

        result = add_u8(buffer, load_byte(elem));
        result = add_u8(buffer, load_byte(elem + 1u));
        result = add_models(buffer, elem, 0u, 4u, result);
        result = add_models(buffer, elem, 1u, 8u, result);

        comp = comp_1;
        ++index;
        offset += 12u;
    } while (index < load_word(comp));

    return result;
}

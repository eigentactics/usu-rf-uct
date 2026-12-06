/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

typedef uint16_t ke_halfword __attribute__((__may_alias__));
typedef uint32_t ke_word __attribute__((__may_alias__));

struct ke_osi_slots {
    uint32_t reserved[5];
    void (*enter)(void);
    void (*leave)(void);
};

_Static_assert(sizeof(uintptr_t) == 4, "r_ke_free requires ILP32");
_Static_assert(offsetof(struct ke_osi_slots, enter) == 20, "OSI enter offset");
_Static_assert(offsetof(struct ke_osi_slots, leave) == 24, "OSI leave offset");

extern const volatile struct ke_osi_slots *volatile r_osi_funcs_p;
extern unsigned char ke_env[];

extern void r_ble_log_internal_x2(uint32_t event, uintptr_t arg1, uint32_t arg2);
extern uint32_t r_ke_mem_is_in_heap(uint8_t heap, void *ptr);
extern void r_assert_param(uint32_t arg0, uintptr_t arg1,
                           const char *file, uint32_t line);
extern void r_assert_err(const char *condition, const char *file, uint32_t line);

/* The contents of .LC0 were not supplied. This string is used only on
   assertion paths, not when freeing a valid allocation. */
#ifndef KE_MEM_ASSERT_FILE
#define KE_MEM_ASSERT_FILE "ke_mem.c"
#endif

static uint16_t load16(uintptr_t addr)
{
    return *(const volatile ke_halfword *)addr;
}

static uint32_t load32(uintptr_t addr)
{
    return *(const volatile ke_word *)addr;
}

static void store16(uintptr_t addr, uint16_t value)
{
    *(volatile ke_halfword *)addr = value;
}

static void store32(uintptr_t addr, uint32_t value)
{
    *(volatile ke_word *)addr = value;
}

void r_ke_free(void *ptr)
{
    const uintptr_t payload = (uintptr_t)ptr;
    const uintptr_t block = payload - 4u;
    uintptr_t current;
    uintptr_t previous = 0;
    uint8_t heap = 0;

    if (ptr == NULL)
        r_assert_param(0, 0, KE_MEM_ASSERT_FILE, 411);

    uint16_t tag = load16(block);
    uint16_t logged_size = load16(block + 2u);
    r_ble_log_internal_x2(0x202a0235u, payload,
                          ((uint32_t)tag << 16) | logged_size);

    tag = load16(block);
    if (tag != 0x8338u)
        r_assert_param(tag, payload, KE_MEM_ASSERT_FILE, 420);

    store16(block, 0xf00fu);
    const volatile struct ke_osi_slots *osi = r_osi_funcs_p;
    const uint16_t size = load16(block + 2u);
    osi->enter();

    for (;;) {
        if (r_ke_mem_is_in_heap(heap, ptr) != 0) {
            current = load32((uintptr_t)ke_env + 24u + 4u * heap);
            if (current != 0)
                break;
            /* A matching heap with a null head is retried. */
        } else {
            ++heap;
            if (heap == 4) {
                r_assert_err(NULL, KE_MEM_ASSERT_FILE, 452);
                current = 0;
                break;
            }
        }
    }

    if (current >= payload)
        r_assert_err(NULL, KE_MEM_ASSERT_FILE, 453);

    for (;;) {
        if (current == 0) {
            store32(previous + 4u, block);
            store32(payload, 0);
            store32(payload + 4u, previous);
            store16(block + 2u, size);
            store16(block, 0xa55au);
            break;
        }

        if (load16(current) != 0xa55au)
            r_assert_err(NULL, KE_MEM_ASSERT_FILE, 461);

        const uint16_t current_size = load16(current + 2u);
        if (current + current_size == block) {
            const uint16_t merged_size = (uint16_t)(current_size + size);
            const uintptr_t next = load32(current + 4u);
            store16(current + 2u, merged_size);
            if (next == current + merged_size) {
                const uint16_t next_size = load16(next + 2u);
                store16(current + 2u, (uint16_t)(merged_size + next_size));
                const uintptr_t successor = load32(next + 4u);
                store32(current + 4u, successor);
                if (successor != 0)
                    store32(successor + 8u, current);
            }
            break;
        }

        if (block < current) {
            if (previous == 0)
                r_assert_err(NULL, KE_MEM_ASSERT_FILE, 488);

            store32(previous + 4u, block);
            store16(block, 0xa55au);
            store32(payload + 4u, previous);

            if (block + size == current) {
                store32(payload, load32(current + 4u));
                const uintptr_t successor = load32(current + 4u);
                if (successor != 0)
                    store32(successor + 8u, block);
                const uint16_t right_size = load16(current + 2u);
                store16(block + 2u, (uint16_t)(size + right_size));
            } else {
                store32(payload, current);
                store32(current + 8u, block);
                store16(block + 2u, size);
            }
            break;
        }

        previous = current;
        current = load32(current + 4u);
    }

    r_osi_funcs_p->leave();
}

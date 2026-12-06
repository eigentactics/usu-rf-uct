/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_slice_env[];
extern uint8_t sch_slice_params[];
extern void **r_plf_funcs_p;
extern int __clzsi2(uint32_t);

uint32_t r_sch_slice_compute(void);

extern uint32_t sch_slice_call_get(uint32_t a0, void *target);
extern uint32_t sch_slice_call_assert(uint32_t a0, const char *file,
                                      uint32_t line, void *target);

static uint32_t sch_slice_compute_body(uint32_t a0)
    __asm__("sch_slice_compute_body") __attribute__((used, noinline));

/*
 * The original returns the live value in a0: the incoming value if the
 * bitmap is empty, or the value left by the last platform call otherwise.
 * These ABI shims preserve it without assuming C prototypes for the hooks.
 */
__asm__(
    ".pushsection .text.r_sch_slice_compute,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl r_sch_slice_compute\n"
    ".type r_sch_slice_compute,@function\n"
    "r_sch_slice_compute:\n"
    "    tail sch_slice_compute_body\n"
    ".size r_sch_slice_compute, .-r_sch_slice_compute\n"
    ".type sch_slice_call_get,@function\n"
    "sch_slice_call_get:\n"
    "    jr a1\n"
    ".size sch_slice_call_get, .-sch_slice_call_get\n"
    ".type sch_slice_call_assert,@function\n"
    "sch_slice_call_assert:\n"
    "    jr a3\n"
    ".size sch_slice_call_assert, .-sch_slice_call_assert\n"
    ".popsection\n"
);

typedef uint16_t slice_u16 __attribute__((may_alias));
typedef uint32_t slice_u32 __attribute__((may_alias));

static inline uint16_t load16(const uint8_t *p)
{
    return *(const volatile slice_u16 *)p;
}

static inline uint32_t load32(const uint8_t *p)
{
    return *(const volatile slice_u32 *)p;
}

static inline void store16(uint8_t *p, uint16_t value)
{
    *(volatile slice_u16 *)p = value;
}

static inline void store32(uint8_t *p, uint32_t value)
{
    *(volatile slice_u32 *)p = value;
}

static inline void *platform_hook(unsigned index)
{
    void **table = *(void **volatile *)&r_plf_funcs_p;
    return ((void *volatile *)table)[index];
}

static uint32_t sch_slice_compute_body(uint32_t a0)
{
    uint16_t initial_limit = load16(sch_slice_env + 92);
    uint32_t pending = load32(sch_slice_env + 8);
    uint32_t min_slots = UINT16_MAX;

    store16(sch_slice_params + 4, initial_limit);
    store32(sch_slice_params, UINT32_MAX);

    while (pending != 0) {
        int leading = __clzsi2(pending);
        unsigned index = (unsigned)(31 - leading);

        a0 = sch_slice_call_get((uint32_t)leading, platform_hook(14));
        if (index >= ((const volatile uint8_t *)(uintptr_t)a0)[13])
            a0 = sch_slice_call_assert(0, "sch_slice.c", 182,
                                       platform_hook(2));

        const uint8_t *entry = sch_slice_env + 12 + 8 * index;
        uint32_t period = load32(entry);
        if (period != 0) {
            uint32_t slots = (uint16_t)(period - load16(entry + 4) / 625u);
            if (slots > 2)
                slots -= 2;
            if (slots < min_slots)
                min_slots = slots;
        }

        pending &= ~(UINT32_C(1) << index);
    }

    uint32_t limit = load16(sch_slice_params + 4);
    uint32_t duration = min_slots * 625u;
    uint32_t candidate = load32(sch_slice_env + 4);

    store16(sch_slice_params + 4,
            (uint16_t)(duration < limit ? duration : limit));

    if (candidate != UINT32_MAX) {
        uint32_t current = load32(sch_slice_params);
        if (current == UINT32_MAX ||
            ((current - candidate) & UINT32_C(0x0fffffff)) >
                UINT32_C(0x07fffffe))
            store32(sch_slice_params, candidate);
    }

    return a0;
}

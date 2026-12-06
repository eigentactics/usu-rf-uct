/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *pAKGuideGlob;
extern void **g_osi_funcs_p;
extern void *SC_TAG;
extern uint32_t sc_smartconfig_restart(uint32_t);

typedef void *(*guide_alloc_fn)(size_t, size_t);

/* Forward the register arguments and capture the callee's raw a0. */
__attribute__((naked, noinline))
static uint32_t guide_timestamp(uint32_t incoming_a0, void *tag, void *target)
{
    __asm__("jr a2");
}

__attribute__((naked, noinline))
static uint32_t guide_log(uint32_t level, void *tag, const char *format,
                          uint32_t timestamp, void *current_tag, void *target)
{
    __asm__("jr a5");
}

__attribute__((used, noinline))
static uint32_t kiss_init_guide_impl(uint32_t incoming_a0)
{
    void *guide = pAKGuideGlob;
    void **osi = g_osi_funcs_p;
    uint32_t result = incoming_a0;

    if (guide == NULL) {
        guide_alloc_fn allocate = (guide_alloc_fn)osi[368 / 4];
        guide = allocate(34, 1);
        pAKGuideGlob = guide;
        /* Retail leaves the allocator's result in a0 on this path. */
        result = (uint32_t)(uintptr_t)guide;
    } else {
        if (osi == NULL)
            return result;

        void *log_target = osi[332 / 4];
        if (log_target == NULL)
            return result;

        void *tag = SC_TAG;
        uint32_t timestamp = guide_timestamp(incoming_a0, tag, osi[340 / 4]);
        result = guide_log(1, tag, "E (%d) %s: pAKGuideGlob not null\n",
                           timestamp, SC_TAG, log_target);
        guide = pAKGuideGlob;
    }

    if (guide == NULL)
        return sc_smartconfig_restart(0);

    return result;
}

/* The original no-argument entry point can return a0 unchanged. */
__attribute__((naked))
uint32_t KISS_Init_guide_glob(void)
{
    __asm__("tail kiss_init_guide_impl");
}

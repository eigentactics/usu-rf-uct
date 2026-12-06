/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef void (*assert_cb_t)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*update_cb_t)(uint32_t);

static uint32_t llc_le_ping_set_impl(uint32_t link_id, uint32_t timeout)
    __asm__("llc_le_ping_set_impl") __attribute__((used, noinline));

static uint32_t llc_le_ping_set_impl(uint32_t link_id, uint32_t timeout)
{
    uintptr_t slot = (uintptr_t)llc_env + (link_id << 2);
    uintptr_t env = *(const volatile alias_u32 *)slot;

    if (env == 0) {
        ((assert_cb_t)r_plf_funcs_p[3])(link_id, timeout, "llc_le_ping.c", 640);
        return 12;
    }

    uint32_t latency = *(const volatile alias_u16 *)(env + 16u);
    uint32_t interval = *(const volatile alias_u16 *)(env + 14u);
    uint32_t period = (latency + 1u) * interval;
    uint32_t scaled = timeout << 4;
    uint32_t minimum = period << 1;

    if (scaled < minimum)
        return 18;

    uint32_t margin = period << 3;
    if (scaled < margin)
        margin = minimum * (scaled / minimum);

    margin >>= 4;
    if (margin == 0)
        margin = 1;

    if (margin == timeout)
        return 17;

    *(volatile alias_u16 *)(env + 62u) = (uint16_t)timeout;
    *(volatile alias_u16 *)(env + 64u) = (uint16_t)(timeout - margin);
    ((update_cb_t)r_ip_funcs_p[388])(link_id);
    return 0;
}

/* The retail entry point consumes a1 despite the one-argument declaration.
   Tail-call the helper before any compiler-generated code can change a1. */
__attribute__((naked))
uint32_t r_llc_le_ping_set(uint32_t link_id __attribute__((unused)))
{
    __asm__("tail llc_le_ping_set_impl");
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern void **r_ip_funcs_p;

typedef uint32_t cca_word_t __attribute__((__may_alias__));
typedef uint32_t (*cca_ip_call_t)(uint32_t);

static uint32_t __attribute__((used, noinline, section(".iram1.28")))
cca_sync_found_impl(uint32_t entry_a0)
{
    uintptr_t env = (uintptr_t)p_lld_cca;
    uint32_t index = *(volatile unsigned char *)(env + 8u);
    uintptr_t base = *(volatile cca_word_t *)(env + 40u);
    uintptr_t entry = base + 12u * index;
    volatile unsigned char *flags = (volatile unsigned char *)entry;

    if ((*flags & 0x10u) == 0)
        return entry_a0;

    void **table = *(void **volatile *)&r_ip_funcs_p;
    cca_ip_call_t read_sync =
        (cca_ip_call_t)((void *volatile *)table)[612u / 4u];
    uint32_t sync = read_sync(entry_a0);

    table = *(void **volatile *)&r_ip_funcs_p;
    *(volatile cca_word_t *)(entry + 4u) = sync;

    cca_ip_call_t notify =
        (cca_ip_call_t)((void *volatile *)table)[2424u / 4u];
    uint32_t result = notify(0u);

    *flags = (unsigned char)(*flags & 0xe7u);
    return result;
}

/* The no-call path returns the incoming a0 unchanged. */
__attribute__((naked, section(".iram1.28")))
uint32_t r_lld_cca_bb_sync_found_handle(void)
{
    __asm__ volatile("tail cca_sync_found_impl");
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llm_le_adv_flow_env[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));
typedef uint8_t *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);

uint32_t r_llm_send_adv_lost_event_to_host(void)
{
    /* The no-event path leaves the incoming a0 untouched. */
    register uint32_t entry_a0 __asm__("a0");
    __asm__ volatile ("" : "=r"(entry_a0) : : "memory");
    uint32_t result = entry_a0;

    volatile uint8_t *enabled = llm_le_adv_flow_env + 2;
    volatile u16_alias *remaining =
        (volatile u16_alias *)(llm_le_adv_flow_env + 0);
    volatile u32_alias *lost =
        (volatile u32_alias *)(llm_le_adv_flow_env + 4);
    volatile u32_alias *threshold =
        (volatile u32_alias *)(llm_le_adv_flow_env + 8);

    if (*enabled == 0 || *remaining == 0)
        return result;

    uint32_t count = *lost;
    if (count < *threshold)
        return result;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc(0x1104, 0, 0, 8);

    *(volatile uint8_t *)event = 0xf0;
    void **ip = *(void **volatile *)&r_ip_funcs_p;
    count = *lost;
    void *send = ((void *volatile *)ip)[35];
    *(volatile u32_alias *)(event + 4) = count;

    /* Pass the event in a0 and retain the send routine's raw a0 result. */
    register uintptr_t send_a0 __asm__("a0") = (uintptr_t)event;
    __asm__ volatile (
        "jalr ra, 0(%[send])"
        : "+r"(send_a0)
        : [send] "r"(send)
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    uint16_t slots = *remaining;
    *lost = 0;
    *remaining = (uint16_t)(slots - 1u);
    return (uint32_t)send_a0;
}

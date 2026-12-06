/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_sync_env[];
extern void **r_ip_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

static inline void **ip_table(void)
{
    return *(void **volatile *)&r_ip_funcs_p;
}

static inline void *ip_entry(void **table, unsigned byte_offset)
{
    return ((void *volatile *)table)[byte_offset / sizeof(void *)];
}

struct rv32_call_result {
    uint32_t a0;
    uint32_t a1;
};

static inline struct rv32_call_result
call_with_a0_a1(void *target, uint32_t arg0, uint32_t arg1)
{
    register uint32_t r0 __asm__("a0") = arg0;
    register uint32_t r1 __asm__("a1") = arg1;
    register void *fn __asm__("a5") = target;

    __asm__ volatile (
        "jalr ra, 0(%2)"
        : "+r"(r0), "+r"(r1), "+r"(fn)
        :
        : "ra", "a2", "a3", "a4", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    return (struct rv32_call_result){r0, r1};
}

uint32_t r_lld_sync_process_pkt_rx(uint32_t index)
{
    uintptr_t slot = (uintptr_t)lld_sync_env + (index << 2);
    uintptr_t env = *(const volatile alias_u32 *)slot;

    for (;;) {
        uint32_t pkt =
            ((uint32_t (*)(uint32_t))ip_entry(ip_table(), 676))(index);
        if (pkt == 0)
            return pkt;

        uint32_t len = *(const volatile alias_u16 *)(env + 82u);
        uint32_t flag = *(const volatile uint8_t *)(env + 99u);
        void **table = ip_table();

        if (len <= 1650u) {
            uint32_t check = (flag == 0);
            (void)call_with_a0_a1(ip_entry(table, 352), index, check);

            struct rv32_call_result result =
                call_with_a0_a1(ip_entry(ip_table(), 356), index, check);

            /* The final call receives both registers left by slot 356. */
            pkt = result.a0;
            flag = result.a1;
            table = ip_table();
        }

        (void)call_with_a0_a1(ip_entry(table, 680), pkt, flag);
    }
}

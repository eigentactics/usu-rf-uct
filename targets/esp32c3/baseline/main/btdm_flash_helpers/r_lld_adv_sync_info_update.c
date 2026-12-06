/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef void (*osi_slot_t)(void);

struct osi_table {
    osi_slot_t reserved[5];
    osi_slot_t enter;
    osi_slot_t leave;
};

_Static_assert(sizeof(uintptr_t) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct osi_table, enter) == 20, "wrong enter slot");
_Static_assert(offsetof(struct osi_table, leave) == 24, "wrong leave slot");

extern const struct osi_table *volatile r_osi_funcs_p;
extern unsigned char *volatile lld_adv_env[];
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_assert_err(const char *, const char *, int);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

struct call_regs {
    uint32_t a0, a1, a2;
};

/*
 * Call at the register ABI level: the final OSI callback receives the
 * preceding call's a0, and its own a0 is the result of this function.
 */
static inline struct call_regs call_rv32(osi_slot_t target,
                                         struct call_regs in)
{
    register uint32_t a0 __asm__("a0") = in.a0;
    register uint32_t a1 __asm__("a1") = in.a1;
    register uint32_t a2 __asm__("a2") = in.a2;

    __asm__ volatile (
        "jalr ra, 0(%[target])"
        : "+r"(a0), "+r"(a1), "+r"(a2)
        : [target] "r"(target)
        : "ra", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    return (struct call_regs){a0, a1, a2};
}

/* The supplied disassembly does not include .LC0's bytes. */
#ifndef LLD_ADV_ASSERT_FILE
#define LLD_ADV_ASSERT_FILE "lld_adv.c"
#endif

uint32_t r_lld_adv_sync_info_update(uint32_t index, uint32_t sid,
                                   uint32_t value)
{
    struct call_regs regs = call_rv32(
        r_osi_funcs_p->enter, (struct call_regs){index, sid, value});

    unsigned char *env = lld_adv_env[index];
    if (env != NULL) {
        regs.a0 = UINT32_C(0x400000f3);
        regs.a1 = (sid << 24) | value | (index << 16);
        regs = call_rv32((osi_slot_t)r_ble_log_internal_x1, regs);

        *(volatile unsigned char *)(env + 136) = (unsigned char)sid;
        *(volatile alias_u32 *)(env + 104) = value;
        *(volatile unsigned char *)(env + 148) = 1;
    } else {
        regs = call_rv32(
            (osi_slot_t)r_assert_err,
            (struct call_regs){0, (uintptr_t)LLD_ADV_ASSERT_FILE, 0xede});
    }

    return call_rv32(r_osi_funcs_p->leave, regs).a0;
}

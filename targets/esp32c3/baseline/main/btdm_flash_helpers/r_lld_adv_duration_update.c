/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct adv_env_layout {
    unsigned char reserved_0[4];
    uint32_t base_time;
    unsigned char reserved_8[80];
    uint32_t end_time;
    unsigned char reserved_92[24];
    uint16_t flags;
};

struct osi_table_layout {
    unsigned char reserved_0[20];
    uintptr_t enter;
    uintptr_t leave;
};

_Static_assert(sizeof(uintptr_t) == 4, "RV32 ILP32 required");
_Static_assert(offsetof(struct adv_env_layout, base_time) == 4, "layout");
_Static_assert(offsetof(struct adv_env_layout, end_time) == 88, "layout");
_Static_assert(offsetof(struct adv_env_layout, flags) == 116, "layout");
_Static_assert(offsetof(struct osi_table_layout, enter) == 20, "layout");
_Static_assert(offsetof(struct osi_table_layout, leave) == 24, "layout");

extern struct adv_env_layout *lld_adv_env[];
extern const struct osi_table_layout *r_osi_funcs_p;
/* .LC0 of lld_adv.o (the source file name), exported by the archive rewrite. */
extern const char lld_adv_assert_file[] __asm__("w59_lld_adv_LC0");

uint32_t r_lld_adv_duration_update(uint32_t activity_id, uint32_t duration)
{
    uint32_t end_time;

    /* Forward the incoming argument registers to the entry hook. */
    {
        register uint32_t arg0 __asm__("a0") = activity_id;
        register uint32_t arg1 __asm__("a1") = duration;
        register uintptr_t target __asm__("a5") = r_osi_funcs_p->enter;

        __asm__ volatile (
            "jalr ra, 0(%[target])"
            : "+r"(arg0), "+r"(arg1), [target] "+r"(target)
            :
            : "ra", "a2", "a3", "a4", "a6", "a7",
              "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
        );
    }

    struct adv_env_layout *env = lld_adv_env[activity_id];

    if (env == NULL) {
        /* Assert, then leave the critical section with the assert's a0. */
        register uint32_t a0 __asm__("a0") = 0;
        register const char *a1 __asm__("a1") = lld_adv_assert_file;
        register uint32_t a2 __asm__("a2") = 3719;
        __asm__ volatile (
            "call r_assert_err\n\t"
            "la a5, r_osi_funcs_p\n\t"
            "lw a5, 0(a5)\n\t"
            "lw a5, 24(a5)\n\t"
            "jalr ra, 0(a5)"
            : "+r"(a0), "+r"(a1), "+r"(a2)
            :
            : "ra", "a3", "a4", "a5", "a6", "a7",
              "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
        );
        return a0;
    }

    if ((env->flags & UINT16_C(8)) != 0) {
        end_time = (env->base_time + UINT32_C(4096)) & UINT32_C(0x0fffffff);
    } else if (duration != 0) {
        end_time = (env->base_time + (duration << 5)) & UINT32_C(0x0fffffff);
    } else {
        end_time = UINT32_MAX;
    }

    env->end_time = end_time;

    register uint32_t arg0 __asm__("a0") = UINT32_C(0x404000f1);
    register uint32_t arg1 __asm__("a1") = end_time;
    register uint32_t arg2 __asm__("a2") = (activity_id << 16) | duration;

    /* Reload the OSI table after logging, leaving the logger's argument
       registers untouched for the final hook. Return that hook's a0. */
    __asm__ volatile (
        "call r_ble_log_internal_x2\n\t"
        "la a5, r_osi_funcs_p\n\t"
        "lw a5, 0(a5)\n\t"
        "lw a5, 24(a5)\n\t"
        "jalr ra, 0(a5)"
        : "+r"(arg0), "+r"(arg1), "+r"(arg2)
        :
        : "ra", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    return arg0;
}

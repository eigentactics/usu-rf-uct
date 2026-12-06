/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef void (*osi_irq_fn)(void);

struct osi_irq_slots {
    uint32_t reserved[5];
    osi_irq_fn disable;
    osi_irq_fn restore;
};

_Static_assert(offsetof(struct osi_irq_slots, disable) == 20, "OSI disable slot");
_Static_assert(offsetof(struct osi_irq_slots, restore) == 24, "OSI restore slot");

extern const struct osi_irq_slots *volatile r_osi_funcs_p;
extern unsigned char *volatile lld_con_env[];

/* These are the values in a0, a1, and a2 at the RV32 call site. */
extern void r_lld_con_tx_len_update(uint32_t, uint32_t, uint32_t);
extern void r_ble_log_internal_x4(uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);

/*
 * The listing does not include the bytes of the local .LC0 string.
 * Bind this symbol to that string at link time, or define
 * LLD_CON_PARAM_UPDATE_ASSERT_FILE to its exact string literal.
 */
#ifndef LLD_CON_PARAM_UPDATE_ASSERT_FILE
extern const char r_lld_con_param_update_assert_file[] __asm__("w59_lld_con_LC0");
#define LLD_CON_PARAM_UPDATE_ASSERT_FILE r_lld_con_param_update_assert_file
#endif

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define ENV8(base, off)  (*(volatile unsigned char *)((base) + (off)))
#define ENV16(base, off) (*(volatile alias_u16 *)((base) + (off)))
#define ENV32(base, off) (*(volatile alias_u32 *)((base) + (off)))

uint32_t r_lld_con_param_update(uint32_t link_id, uint32_t arg1,
                                uint32_t arg2, uint32_t arg3,
                                uint32_t arg4, uint32_t arg5,
                                uint32_t arg6)
{
    uint32_t status = 12;

    r_osi_funcs_p->disable();
    unsigned char *env = lld_con_env[link_id];

    if (env != NULL) {
        uint32_t pending = ENV8(env, 70);

        if (pending != 0) {
            r_assert_param(pending, 0, LLD_CON_PARAM_UPDATE_ASSERT_FILE,
                           UINT32_C(0x1082));
        } else {
            ENV16(env, 64) = (uint16_t)(arg1 << 2);
            ENV16(env, 60) = (uint16_t)(arg2 << 2);
            ENV32(env, 56) = arg5 << 5;

            uint32_t old_interval = ENV32(env, 100);
            uint32_t new_interval = arg3 << 2;

            ENV8(env, 70) = 1;
            ENV16(env, 68) = (uint16_t)arg6;
            ENV32(env, 52) = new_interval;
            ENV16(env, 62) = (uint16_t)arg4;

            if (new_interval < old_interval) {
                uint32_t rate = ENV8(env, 148);
                if (rate > 1)
                    r_lld_con_tx_len_update(link_id, rate, new_interval);
            }
        }

        uint32_t event_counter = ENV16(env, 124);
        ENV16(env, 66) = 0;
        r_ble_log_internal_x4(UINT32_C(0x40a30119),
                              (arg3 << 16) | arg2,
                              (arg5 << 16) | arg4,
                              (event_counter << 16) | arg6,
                              (arg1 << 8) | link_id);
        status = 0;
    }

    r_osi_funcs_p->restore();
    return status;
}

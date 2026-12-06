/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly does not include the contents of .LC0. For the assertion
 * calls to match, the linker must bind this symbol to that original string.
 */
extern const char r_lld_con_llcp_tx_assert_file[] __asm__("w59_lld_con_LC0");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void (*osi_hook_t)(void);

struct osi_table_prefix {
    uint32_t reserved[5];
    osi_hook_t enter;
    osi_hook_t leave;
};

extern const volatile struct osi_table_prefix *volatile r_osi_funcs_p;
extern void *volatile lld_con_env[];

extern void r_assert_err(uint32_t condition, const char *file, uint32_t line);
extern void r_lld_con_tx_prog(uint32_t link_id);
extern uint32_t r_lld_read_clock(void);
extern void r_sch_arb_remove(void *event, uint32_t flag);
extern void r_lld_con_sched_hack(uint32_t link_id, uint32_t clock,
                                uint32_t flag);
extern void r_ble_log_internal_x3(uint32_t tag, uint32_t arg1,
                                  uint32_t arg2, uint32_t arg3);

#define FIELD8(p, off)  (*(volatile unsigned char *)((p) + (off)))
#define FIELD16(p, off) (*(volatile alias_u16 *)((p) + (off)))
#define FIELD32(p, off) (*(volatile alias_u32 *)((p) + (off)))

uint32_t r_lld_con_llcp_tx(uint32_t link_id, const void *packet)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    uint32_t status = 12;

    r_osi_funcs_p->enter();

    unsigned char *env = lld_con_env[link_id];
    if (env != 0) {
        if (FIELD32(env, 36) != 0)
            r_assert_err(0, r_lld_con_llcp_tx_assert_file, 4012);

        uint16_t flags = FIELD16(env, 132);
        FIELD32(env, 36) = (uint32_t)(uintptr_t)packet;
        FIELD16(env, 132) = (uint16_t)(flags | 8u);
        r_lld_con_tx_prog(link_id);

        status = 0;
        if (FIELD8(env, 143) == 0 &&
            (FIELD16(env, 132) & 1u) != 0 &&
            FIELD8(env, 150) != 0) {
            void *event = lld_con_env[link_id];
            uint32_t now = r_lld_read_clock();
            uint32_t time = FIELD32(env, 72);
            uint32_t interval = FIELD32(env, 100);

            if (interval < ((time - now) & clock_mask)) {
                r_sch_arb_remove(event, 0);

                for (;;) {
                    time = FIELD32(env, 72);
                    interval = FIELD32(env, 100);
                    if (interval >= ((time - now) & clock_mask))
                        break;

                    if (FIELD16(env, 126) == 0)
                        r_assert_err(0, r_lld_con_llcp_tx_assert_file, 4040);

                    time = FIELD32(env, 72);
                    interval = FIELD32(env, 100);
                    FIELD32(env, 72) = (time - interval) & clock_mask;

                    uint16_t count = FIELD16(env, 126);
                    FIELD16(env, 126) = (uint16_t)(count - 1u);
                }

                r_lld_con_sched_hack(link_id, now, 0);
                uint32_t arg2 = FIELD32(env, 124);
                uint32_t arg1 = FIELD32(env, 72);
                r_ble_log_internal_x3(UINT32_C(0x40430115), arg1, arg2,
                                      link_id);
            }
        }
    }

    r_osi_funcs_p->leave();
    return status;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t tx_u16_alias __attribute__((__may_alias__));
typedef uint32_t tx_u32_alias __attribute__((__may_alias__));

struct tx_osi_table {
    uint8_t reserved[20];
    void (*enter_critical)(void);
    void (*exit_critical)(void);
};

_Static_assert(sizeof(void *) == 4, "RV32 ILP32 required");
_Static_assert(offsetof(struct tx_osi_table, enter_critical) == 20,
               "unexpected OSI table layout");
_Static_assert(offsetof(struct tx_osi_table, exit_critical) == 24,
               "unexpected OSI table layout");

extern const struct tx_osi_table *volatile r_osi_funcs_p;
extern unsigned char *volatile lld_con_env[];

extern void r_co_list_push_back(void *list, void *node);
extern void r_lld_con_tx_prog(uint32_t link_id);
extern uint32_t r_lld_read_clock(void);
extern void r_sch_arb_remove(void *event, uint32_t flag);
extern void r_lld_con_sched_hack(uint32_t link_id, uint32_t clock,
                                 uint32_t flag);
extern void r_ble_log_internal_x3(uint32_t code, uint32_t arg1,
                                  uint32_t arg2, uint32_t arg3);
extern void r_assert_err(uint32_t condition, const char *file, uint32_t line);

/*
 * The disassembly names .LC0 but does not include its bytes. Either make
 * the original constant link-visible as .LC0 or define TX_ASSERT_FILE
 * to the exact string from that constant when compiling this unit.
 */
#ifndef TX_ASSERT_FILE
extern const char tx_assert_file[] __asm__("w59_lld_con_LC0");
#define TX_ASSERT_FILE tx_assert_file
#endif

#define TX_U8(p, off)  (*(volatile unsigned char *)((p) + (off)))
#define TX_U16(p, off) (*(volatile tx_u16_alias *)((p) + (off)))
#define TX_U32(p, off) (*(volatile tx_u32_alias *)((p) + (off)))

uint8_t r_lld_con_data_tx(uint32_t link_id, void *node)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    uint8_t status = 12;

    r_osi_funcs_p->enter_critical();

    unsigned char *env = lld_con_env[link_id];
    if (env != NULL) {
        r_co_list_push_back(env + 40, node);
        TX_U16(env, 132) = (uint16_t)(TX_U16(env, 132) | 8u);
        r_lld_con_tx_prog(link_id);
        status = 0;

        if (TX_U8(env, 143) == 0 &&
            (TX_U16(env, 132) & 1u) != 0 &&
            TX_U8(env, 150) != 0) {
            void *event = lld_con_env[link_id];
            uint32_t now = r_lld_read_clock();
            uint32_t instant = TX_U32(env, 72);
            uint32_t step = TX_U32(env, 100);

            if (step < ((instant - now) & clock_mask)) {
                r_sch_arb_remove(event, 0);

                for (;;) {
                    instant = TX_U32(env, 72);
                    step = TX_U32(env, 100);
                    if (step >= ((instant - now) & clock_mask))
                        break;

                    if (TX_U16(env, 126) == 0)
                        r_assert_err(0, TX_ASSERT_FILE, UINT32_C(0x1009));

                    instant = TX_U32(env, 72);
                    step = TX_U32(env, 100);
                    TX_U32(env, 72) = (instant - step) & clock_mask;
                    TX_U16(env, 126) =
                        (uint16_t)(TX_U16(env, 126) - 1u);
                }

                r_lld_con_sched_hack(link_id, now, 0);
                uint32_t arg2 = TX_U32(env, 124);
                uint32_t arg1 = TX_U32(env, 72);
                r_ble_log_internal_x3(UINT32_C(0x40430116), arg1, arg2,
                                      link_id);
            }
        }
    }

    r_osi_funcs_p->exit_critical();
    return status;
}

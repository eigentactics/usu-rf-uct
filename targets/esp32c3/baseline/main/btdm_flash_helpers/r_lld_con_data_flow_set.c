/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef void (*osi_irq_fn)(void);

struct osi_irq_table {
    uint32_t reserved[5];
    osi_irq_fn disable;
    osi_irq_fn restore;
};

_Static_assert(sizeof(void *) == 4, "RV32 ILP32 required");
_Static_assert(offsetof(struct osi_irq_table, disable) == 20, "OSI layout mismatch");
_Static_assert(offsetof(struct osi_irq_table, restore) == 24, "OSI layout mismatch");

extern const volatile struct osi_irq_table *volatile r_osi_funcs_p;
extern unsigned char *volatile lld_con_env[];

extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_lld_con_tx_prog(uint8_t);
extern uint32_t r_lld_read_clock(void);
extern void r_sch_arb_remove(void *, uint8_t);
extern void r_lld_con_sched_hack(uint8_t, uint32_t, uint8_t);
extern void r_assert_err(const char *, const char *, int);

/*
 * The listing identifies .LC0 but does not include its bytes. Define
 * LLD_CON_DATA_FLOW_ASSERT_FILE to the original string literal, or expose
 * the original .LC0 at link time.
 */
#ifndef LLD_CON_DATA_FLOW_ASSERT_FILE
extern const char lld_con_assert_file[] __asm__("w59_lld_con_LC0");
#define LLD_CON_DATA_FLOW_ASSERT_FILE lld_con_assert_file
#endif

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define FIELD8(p, n)  (*(volatile unsigned char *)((p) + (n)))
#define FIELD16(p, n) (*(volatile alias_u16 *)((p) + (n)))
#define FIELD32(p, n) (*(volatile alias_u32 *)((p) + (n)))

uint8_t r_lld_con_data_flow_set(uint8_t link_id, uint8_t enable)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    uint8_t status = 12;

    r_osi_funcs_p->disable();

    unsigned char *env = lld_con_env[link_id];
    if (env == NULL)
        goto out;

    status = 0;
    uint32_t log_arg = FIELD16(env, 124);
    log_arg |= (uint32_t)link_id << 16;
    log_arg |= (uint32_t)enable << 24;
    r_ble_log_internal_x1(UINT32_C(0x40e30117), log_arg);

    uint32_t flags = FIELD16(env, 132);
    FIELD16(env, 132) =
        (uint16_t)((flags & ~UINT32_C(0x10)) | ((uint32_t)enable << 4));

    if (enable == 0)
        goto out;

    r_lld_con_tx_prog(link_id);
    if (FIELD8(env, 146) == 0 ||
        FIELD8(env, 143) != 0 ||
        (FIELD16(env, 132) & 1u) == 0 ||
        FIELD8(env, 150) == 0)
        goto out;

    unsigned char *arb_env = lld_con_env[link_id];
    uint32_t now = r_lld_read_clock();
    uint32_t time = FIELD32(env, 72);
    uint32_t interval = FIELD32(env, 100);

    if (((time - now) & clock_mask) <= interval)
        goto out;

    r_sch_arb_remove(arb_env, 0);

    for (;;) {
        time = FIELD32(env, 72);
        interval = FIELD32(env, 100);
        if (((time - now) & clock_mask) <= interval)
            break;

        if (FIELD16(env, 126) == 0)
            r_assert_err(NULL, LLD_CON_DATA_FLOW_ASSERT_FILE, 4169);

        time = FIELD32(env, 72);
        interval = FIELD32(env, 100);
        FIELD32(env, 72) = (time - interval) & clock_mask;

        uint32_t count = FIELD16(env, 126);
        FIELD16(env, 126) = (uint16_t)(count - 1u);
    }

    r_lld_con_sched_hack(link_id, now, 0);
    uint32_t log_word = FIELD32(env, 124);
    time = FIELD32(env, 72);
    r_ble_log_internal_x3(UINT32_C(0x40430118), time, log_word, link_id);

out:
    r_osi_funcs_p->restore();
    return status;
}

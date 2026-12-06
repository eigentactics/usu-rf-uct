/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct lld_sync_env_tag;
extern struct lld_sync_env_tag *lld_sync_env[];

extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern void r_sch_arb_remove(void *, uint32_t);
extern void r_lld_sync_trunc_ind(uint32_t);

/* These declarations forward the RV32 a0 value left by each tail callee. */
extern uint32_t r_lld_sync_cleanup(uint32_t, uint32_t);
extern uint32_t r_lld_sync_sched(uint32_t, uint32_t);
extern uint32_t r_assert_err(const char *, const char *, uint32_t);

/*
 * The disassembly does not include the bytes of lld_sync.o's local .LC0.
 * To support the null-environment path, expose that literal at link time
 * under this assembler name, or define LLD_SYNC_ASSERT_FILE_SYMBOL to
 * the quoted name under which it is exposed.
 */
#ifndef LLD_SYNC_ASSERT_FILE_SYMBOL
#define LLD_SYNC_ASSERT_FILE_SYMBOL "w59_lld_sync_LC0"
#endif
extern const char lld_sync_assert_file[]
    __asm__(LLD_SYNC_ASSERT_FILE_SYMBOL);

uint32_t r_lld_sync_frm_skip_isr(uint32_t sync_id)
{
    struct lld_sync_env_tag *env = lld_sync_env[sync_id];

    if (env == 0)
        return r_assert_err(0, lld_sync_assert_file, 1164u);

    volatile unsigned char *bytes = (volatile unsigned char *)env;
    uint32_t field74 = *(volatile const uint16_t *)(bytes + 74);
    uint32_t state = bytes[91];
    uint32_t trunc = bytes[99];

    r_ble_log_internal_x2(0x40450160u,
                          field74 | (sync_id << 16) | (trunc << 24),
                          state);
    r_sch_arb_remove(env, 1u);

    if (bytes[99] == 1u) {
        r_lld_sync_trunc_ind(sync_id);
        bytes[99] = 0;
    }

    state = bytes[91];
    uint32_t activity_id = bytes[85];

    if (state == 2u)
        return r_lld_sync_cleanup(activity_id, 0u);

    return r_lld_sync_sched(activity_id, 1u);
}

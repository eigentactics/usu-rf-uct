/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t alias_u32 __attribute__((__may_alias__));

extern volatile unsigned char *volatile lld_con_env[];

/*
 * These declarations model the RV32 register interface. The original
 * routine leaves the final callee's a0 unchanged, even if the source-level
 * API treats the routine as void.
 */
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern uint32_t r_ke_msg_send_basic(uint32_t, uint32_t, uint32_t);
extern void r_lld_con_evt_time_update_eco(uint32_t);
extern uint32_t r_lld_con_tx_len_update(uint32_t, uint32_t, uint32_t);
extern uint32_t r_assert_warn(uint32_t, uint32_t, const char *, uint32_t);

/*
 * Bind this symbol to the original lld_con.o .LC0 object when linking.
 * The disassembly gives its address relocation, but not its contents.
 */
extern const char r_lld_instant_proc_end_assert_file[] __asm__("w59_lld_con_LC0");

uint32_t r_lld_instant_proc_end(uint32_t link_id)
{
    volatile unsigned char *const env = lld_con_env[link_id];
    const uint32_t dest = (link_id << 8) | UINT32_C(1);
    uint32_t result;
    uint32_t tx_time;
    uint32_t tx_phy;

    r_ble_log_internal_x1(UINT32_C(0x40a3010b),
                          ((uint32_t)env[70] << 8) | link_id);

    switch (env[70]) {
    case 1:
        (void)r_ke_msg_send_basic(527, dest, 255);
        r_lld_con_evt_time_update_eco(link_id);
        tx_time = *(const volatile alias_u32 *)(env + 100);
        tx_phy = env[148];
        result = r_lld_con_tx_len_update(link_id, tx_phy, tx_time);
        break;

    case 2:
        result = r_ke_msg_send_basic(528, dest, 255);
        break;

    case 3:
        env[147] = env[53];
        env[148] = env[52];
        r_lld_con_evt_time_update_eco(link_id);
        tx_time = *(const volatile alias_u32 *)(env + 100);
        tx_phy = env[148];
        (void)r_lld_con_tx_len_update(link_id, tx_phy, tx_time);
        result = r_ke_msg_send_basic(529, dest, 255);
        break;

    default:
        result = r_assert_warn(0, 0, r_lld_instant_proc_end_assert_file,
                               UINT32_C(0x916));
        break;
    }

    env[70] = 0;
    return result;
}

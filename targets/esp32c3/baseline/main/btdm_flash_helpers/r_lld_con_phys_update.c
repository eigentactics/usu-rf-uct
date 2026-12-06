/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*osi_hook_t)(void);

struct osi_funcs_layout {
    uint32_t reserved[5];
    osi_hook_t enter_critical;  /* offset 20 */
    osi_hook_t exit_critical;   /* offset 24 */
};

extern const struct osi_funcs_layout *volatile r_osi_funcs_p;
extern unsigned char *lld_con_env[];
extern const volatile uint16_t byte_tx_time[];

extern void r_lld_con_tx_len_update(uint32_t link_id, uint32_t tx_phy,
                                   uint32_t tx_len);
extern void r_ble_log_internal_x2(uint32_t event, uint32_t arg1, uint32_t arg2);
extern void r_assert_param(uint32_t value, uint32_t expected,
                           const char *file, uint32_t line);

/*
 * Bind this symbol to lld_con.o's original .LC0 at link time. The supplied
 * disassembly identifies the relocation but does not include the literal.
 */
extern const char r_lld_con_phys_update_assert_file[] __asm__("w59_lld_con_LC0");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_lld_con_phys_update(uint32_t link_id, uint32_t tx_phy,
                              uint32_t rx_phy, uint32_t instant)
{
    uint32_t status = 12;

    r_osi_funcs_p->enter_critical();

    volatile unsigned char *env = lld_con_env[link_id];
    if (env != 0) {
        status = env[70];
        if (status == 0) {
            uint32_t old_tx_phy = env[148];

            env[70] = 3;
            *(volatile alias_u16 *)(env + 68) = (uint16_t)instant;
            env[52] = (unsigned char)tx_phy;
            env[53] = (unsigned char)rx_phy;

            uint16_t new_byte_time = byte_tx_time[tx_phy];
            uint16_t old_byte_time = byte_tx_time[old_tx_phy];
            if (old_byte_time < new_byte_time) {
                uint32_t tx_len = *(const volatile alias_u32 *)(env + 100);
                r_lld_con_tx_len_update(link_id, tx_phy, tx_len);
            }
        } else {
            r_assert_param(status, 0, r_lld_con_phys_update_assert_file,
                           UINT32_C(0x1107));
            status = 12;
        }

        uint32_t event_counter = *(const volatile alias_u16 *)(env + 124);
        r_ble_log_internal_x2(UINT32_C(0x40a3011d),
                             (event_counter << 16) | instant,
                             (rx_phy << 16) | (tx_phy << 8) | link_id);
    }

    r_osi_funcs_p->exit_critical();
    return status;
}

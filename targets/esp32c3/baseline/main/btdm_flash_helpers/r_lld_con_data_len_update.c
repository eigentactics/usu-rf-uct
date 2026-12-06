/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef void (*osi_callback_t)(void);

struct osi_table_prefix {
    uint32_t reserved[5];
    osi_callback_t enter_critical;
    osi_callback_t exit_critical;
};

_Static_assert(offsetof(struct osi_table_prefix, enter_critical) == 20,
               "Unexpected OSI enter callback offset");
_Static_assert(offsetof(struct osi_table_prefix, exit_critical) == 24,
               "Unexpected OSI exit callback offset");

extern const volatile struct osi_table_prefix *volatile r_osi_funcs_p;
extern unsigned char *volatile lld_con_env[];

extern void r_lld_con_evt_time_update_eco(uint32_t link_id);
extern void r_lld_con_tx_len_update(uint32_t link_id, uint32_t value_148,
                                   uint32_t value_100);
extern void r_ble_log_internal_x3(uint32_t tag, uint32_t word1,
                                 uint32_t word2, uint32_t word3);

/* Use RV32 argument words so the log expressions retain the input bits. */
uint32_t r_lld_con_data_len_update(uint32_t link_id, uint32_t arg1,
                                  uint32_t arg2, uint32_t arg3,
                                  uint32_t arg4)
{
    uint32_t status = 12;

    r_osi_funcs_p->enter_critical();

    unsigned char *env = lld_con_env[link_id];
    if (env != NULL) {
        *(volatile uint16_t *)(env + 138) = (uint16_t)arg3;
        *(volatile uint16_t *)(env + 134) = (uint16_t)arg2;
        *(volatile uint16_t *)(env + 136) = (uint16_t)arg1;

        r_lld_con_evt_time_update_eco(link_id);

        uint32_t value_100 = *(const volatile uint32_t *)(env + 100);
        uint32_t value_148 = *(const volatile unsigned char *)(env + 148);
        r_lld_con_tx_len_update(link_id, value_148, value_100);

        r_ble_log_internal_x3(UINT32_C(0x40a3011c),
                              (arg4 << 16) | arg2,
                              (arg3 << 16) | arg4,
                              link_id);
        status = 0;
    }

    r_osi_funcs_p->exit_critical();
    return status;
}

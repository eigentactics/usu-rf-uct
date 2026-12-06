/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly gives relocation targets, but not the storage locations
 * of .LANCHOR1 and .LANCHOR2 or the contents of .LC0. The replacement link
 * must expose these three labels at their original locations. If they are
 * local or stripped, export them from the defining object or supply
 * equivalent linker aliases. Do not allocate replacement storage for them.
 */
extern unsigned char con_state_1[] __asm__("w59_lld_con_LANCHOR1");
extern unsigned char con_state_2[] __asm__("w59_lld_con_LANCHOR2");
extern const char assert_file[] __asm__("w59_lld_con_LC0");

extern unsigned char *lld_con_env[];

extern uint32_t r_lld_read_clock(void);
extern void r_lld_con_update_terminte_info_init(uint32_t link_id);
extern void r_lld_con_llcp_ind_info_clear(uint32_t link_id);
extern const unsigned char *r_sdk_config_get_opts_ext(void);
extern uint32_t r_lld_con_start(uint32_t link_id, void *params);
extern void r_assert_err(uint32_t condition, const char *file, uint32_t line);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t r_lld_con_start_eco(uint32_t link_id, void *params)
{
    volatile unsigned char *p = params;
    uint32_t clock = r_lld_read_clock();

    *(volatile alias_u32 *)(con_state_1 + 80u) = clock;
    *(volatile alias_u16 *)(con_state_1 + (40u + 2u * link_id)) = 0;

    r_lld_con_update_terminte_info_init(link_id);
    r_lld_con_llcp_ind_info_clear(link_id);

    const volatile unsigned char *opts = r_sdk_config_get_opts_ext();
    if (opts[24] == 0)
        p[38] = 0;

    uint32_t status = r_lld_con_start(link_id, params);
    if (status == 0) {
        unsigned char *env = lld_con_env[link_id];

        if (env != 0) {
            *(volatile alias_u16 *)(env + 152u) = UINT16_MAX;
            *(volatile alias_u32 *)(con_state_2 + 4u * link_id) = 0;

            unsigned char mode = ((const volatile unsigned char *)env)[147];
            if (mode == 2 || mode == 3) {
                if (link_id > 11u)
                    r_assert_err(0u, assert_file, 0x29bbu);

                volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)
                    (0x6003132cu + 4u * link_id);

                uint32_t value = *reg;
                *reg = (value & 0xfffffff0u) | 0x0000000eu;

                if (link_id > 11u)
                    r_assert_err(0u, assert_file, 0x295au);

                value = *reg;
                *reg = (value & 0xdfffffffu) | 0x20000000u;
            }
        }
    }

    uint32_t log_value = (status << 16) | ((uint32_t)p[36] << 8) | link_id;
    r_ble_log_internal_x1(0x400300fbu, log_value);
    return status;
}

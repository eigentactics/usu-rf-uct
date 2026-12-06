/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_llc_rem_phy_upd_proc_continue_eco(uint8_t link_id,
                                               uint8_t state,
                                               uint8_t status);
extern void r_assert_param(uint32_t arg0, uint32_t arg1,
                           const char *file, uint32_t line);

/*
 * For the unexpected-error path, export llc_phy_upd.o's .LC0 data under
 * this alias. The disassembly identifies the relocation but does not
 * include the literal's bytes.
 */
extern const char llc_phy_upd_err_cb_lc0[] __asm__("w59_llc_phy_upd_LC0");

uint32_t r_llc_rem_phy_upd_proc_err_cb(uint8_t link_id, uint8_t error_type,
                                     const void *error_data)
{
    const uint32_t log_value = ((uint32_t)error_type << 8) | link_id;

    if (error_type == 0) {
        const uint8_t status = *(const unsigned char *)error_data;
        r_llc_rem_phy_upd_proc_continue_eco(link_id, 0, status);
    } else if (error_type > 3) {
        (void)r_ble_log_internal_x1(UINT32_C(0x804f00bf), log_value);
        r_assert_param(link_id, error_type, llc_phy_upd_err_cb_lc0, 978);
    }

    return r_ble_log_internal_x1(UINT32_C(0x804f00c0), log_value);
}

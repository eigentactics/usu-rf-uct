/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t r_llc_proc_id_get(uint32_t link_id, uint32_t procedure);
extern void r_llc_loc_ch_map_proc_continue_hack(uint32_t link_id,
                                               uint32_t state,
                                               uint32_t status);
extern void r_llc_rem_ch_map_proc_continue(uint32_t link_id,
                                          uint32_t state,
                                          uint32_t status);
extern void r_assert_param(uint32_t link_id, uint32_t error_type,
                           const char *file, uint32_t line);
extern uint32_t r_ble_log_internal_x1(uint32_t tag, uint32_t value);

/*
 * Bind this reference to the original .LC0 data at link time.
 * The supplied disassembly does not contain the literal's bytes.
 */
extern const char ch_map_assert_file[] __asm__("w59_llc_chmap_upd_LC0");

uint32_t r_llc_ch_map_up_proc_err_cb(uint32_t link_id, uint32_t error_type,
                                    const void *error_data)
{
    if (error_type == 0u) {
        uint32_t status = *(const volatile uint8_t *)error_data;

        if (r_llc_proc_id_get(link_id, 0u) == 6u) {
            r_llc_loc_ch_map_proc_continue_hack(link_id, 2u, status);
        } else if (r_llc_proc_id_get(link_id, 1u) == 6u) {
            r_llc_rem_ch_map_proc_continue(link_id, 5u, status);
        }
    } else if ((uint8_t)(error_type - 1u) > 2u) {
        r_assert_param(link_id, error_type, ch_map_assert_file, 370u);
    }

    return r_ble_log_internal_x1(UINT32_C(0x804f0083),
                                 (error_type << 8) | link_id);
}

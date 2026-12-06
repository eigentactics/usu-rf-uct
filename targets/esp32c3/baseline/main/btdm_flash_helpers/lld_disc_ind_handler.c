/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct llc_env_tag;
extern struct llc_env_tag *llc_env[];

extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_llc_proc_err_ind(uint32_t, uint32_t, uint32_t, void *);
extern uint32_t r_llc_proc_id_get(uint32_t, uint32_t);
extern void r_llc_stop(uint32_t);

/*
 * The listing references .LC0 but does not include its contents.
 * At link time, bind this symbol to the original .LC0 string (or
 * provide a byte-for-byte copy if its address need not be preserved).
 */
extern const char lld_disc_ind_handler_assert_file[] __asm__("w59_llc_disconnect_LC0");

int lld_disc_ind_handler(uint32_t msg_id, const void *param,
                         uint32_t dest_id, uint32_t src_id)
{
    (void)msg_id;
    (void)src_id;

    uint32_t link_id = dest_id >> 8;
    unsigned char *env = (unsigned char *)llc_env[link_id];

    if (env == 0)
        r_assert_param(link_id, 0, lld_disc_ind_handler_assert_file, 356);

    const volatile unsigned char *reason_field = param;
    r_ble_log_internal_x1(UINT32_C(0x404f0094),
                         ((uint32_t)*reason_field << 8) | link_id);

    unsigned char reason = *reason_field;
    volatile unsigned char *bytes = env;
    if (reason != 22) {
        bytes[70] = reason;
        bytes[71] = 0;
    }
    bytes[73] = 1;

    void *error_data = env + 70;
    r_llc_proc_err_ind(link_id, 0, 0, error_data);
    if (r_llc_proc_id_get(link_id, 0) != 0) {
        uint32_t proc_id = r_llc_proc_id_get(link_id, 0);
        r_assert_param(link_id, proc_id, lld_disc_ind_handler_assert_file, 370);
    }

    r_llc_proc_err_ind(link_id, 1, 0, error_data);
    if (r_llc_proc_id_get(link_id, 1) != 0) {
        uint32_t proc_id = r_llc_proc_id_get(link_id, 1);
        r_assert_param(link_id, proc_id, lld_disc_ind_handler_assert_file, 373);
    }

    r_llc_stop(link_id);
    return 0;
}

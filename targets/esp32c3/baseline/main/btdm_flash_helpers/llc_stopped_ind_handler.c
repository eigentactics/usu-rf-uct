/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

struct llc_env_tag;

extern struct llc_env_tag *llc_env[];
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_llc_disconnect_end(uint8_t link_id, bool flag, uint8_t reason);
extern void r_llc_cleanup(uint8_t link_id, bool flag);
extern void r_llm_link_disc(uint8_t link_id);
extern void r_assert_param(uint32_t param0, uint32_t param1, const char *file, int line);
/* .LC0 of llc_disconnect.o (assert file name), exported by the archive rewrite. */
extern const char llc_disconnect_file[] __asm__("w59_llc_disconnect_LC0");

int llc_stopped_ind_handler(uint16_t msgid, const void *param,
                            uint16_t dest_id, uint16_t src_id)
{
    (void)msgid;
    (void)param;
    (void)src_id;

    const uint8_t link_id = (uint8_t)(dest_id >> 8);

    const volatile unsigned char *const env =
        (const volatile unsigned char *)llc_env[link_id];
    if (env == 0)
        r_assert_param(link_id, 0, llc_disconnect_file, 386);

    const uint32_t log_reason = env[70];
    r_ble_log_internal_x1(UINT32_C(0x404f0095),
                          (log_reason << 8) | link_id);

    /* Read the reason again after the logging call. */
    const uint8_t reason = env[70];
    r_llc_disconnect_end(link_id, false, reason);
    r_llc_cleanup(link_id, false);
    r_llm_link_disc(link_id);

    return 0;
}

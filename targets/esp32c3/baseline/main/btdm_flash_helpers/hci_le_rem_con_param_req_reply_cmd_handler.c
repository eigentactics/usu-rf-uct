/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *llc_env[];
extern const void *r_sdk_config_get_opts(void);
extern void r_llc_cmd_cmp_send(uint32_t link_id, uint32_t opcode,
                               uint32_t status);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern uint32_t r_llc_con_upd_param_in_range_hack(
    uint32_t link_id, uint32_t interval_max, uint32_t interval_min,
    uint32_t latency, uint32_t timeout);
extern void *r_llc_proc_get(uint32_t link_id, uint32_t slot);
extern void r_llc_rem_con_upd_proc_continue_hack(
    uint32_t link_id, uint32_t state, uint32_t status);

static uint16_t load_u16(const unsigned char *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void update_u16_max(unsigned char *dst, const unsigned char *src)
{
    uint16_t requested = load_u16(src);
    uint16_t current = load_u16(dst);
    uint16_t value = current < requested ? requested : current;
    memcpy(dst, &value, sizeof value);
}

int hci_le_rem_con_param_req_reply_cmd_handler(
    uint32_t link_id, const void *parameters, uint32_t opcode)
{
    const unsigned char *opts = r_sdk_config_get_opts();
    const unsigned char *cmd = parameters;
    uint32_t status = 12;

    if (link_id < opts[13]) {
        const unsigned char *env = llc_env[link_id];

        if (env != 0 && (env[68] & 3u) != 3u) {
            uint16_t timeout = load_u16(cmd + 8);
            uint16_t latency = load_u16(cmd + 6);
            uint16_t interval_min = load_u16(cmd + 2);
            uint16_t interval_max = load_u16(cmd + 4);

            if (r_llc_con_upd_param_in_range_hack(
                    link_id, interval_max, interval_min, latency, timeout) == 0) {
                status = 32;
            } else {
                unsigned char *proc = r_llc_proc_get(link_id, 1);

                if (proc != 0) {
                    update_u16_max(proc + 10, cmd + 4);
                    update_u16_max(proc + 8, cmd + 2);
                    update_u16_max(proc + 14, cmd + 8);
                    r_llc_rem_con_upd_proc_continue_hack(link_id, 8, 0);
                    status = 0;
                }
            }
        }
    }

    r_llc_cmd_cmp_send(link_id, opcode, status);
    if (status != 0)
        r_ble_log_internal_x1(UINT32_C(0x802f0090), (link_id << 8) | status);

    return 0;
}

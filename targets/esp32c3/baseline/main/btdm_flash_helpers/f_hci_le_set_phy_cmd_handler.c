/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*phy_error_callback_t)(void);

extern unsigned char *volatile llc_env[];
extern const volatile unsigned char *r_sdk_config_get_opts(void);
extern void r_ble_log_internal_x1(uint32_t id, uint32_t value);
extern void r_ble_log_internal_x2(uint32_t id, uint32_t value1, uint32_t value2);
extern void r_llc_cmd_stat_send(uint8_t link_id, uint16_t opcode, uint8_t status);
extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest, uint16_t src,
                            uint16_t param_len);
extern void r_llc_proc_state_set(void *proc, uint8_t link_id, uint8_t state);
extern void r_ke_msg_send(void *msg);

/* Only the address is used; the callback is not invoked here. */
extern void r_llc_loc_phy_upd_proc_err_cb(void);

int f_hci_le_set_phy_cmd_handler(uint8_t link_id, const void *param,
                                uint16_t opcode)
{
    const volatile unsigned char *p = param;
    volatile unsigned char *const initial_env = llc_env[link_id];
    volatile unsigned char *env;
    const volatile unsigned char *opts;
    const uint32_t log_link = (uint32_t)link_id << 8;
    uint32_t phy_mask = 1;
    uint8_t status;

    (void)r_sdk_config_get_opts();
    opts = r_sdk_config_get_opts();
    if (link_id < opts[13] && (env = llc_env[link_id]) != 0)
        phy_mask |= ((uint32_t)env[49] & 1u) << 1;

    (void)r_sdk_config_get_opts();
    opts = r_sdk_config_get_opts();
    if (link_id < opts[13] && (env = llc_env[link_id]) != 0)
        phy_mask |= ((uint32_t)env[49] & 8u) >> 1;

    opts = r_sdk_config_get_opts();
    if (link_id >= opts[13] || (env = llc_env[link_id]) == 0 ||
        (env[68] & 3u) == 3u) {
        status = 12;
        r_ble_log_internal_x1(0x800300c2u, log_link | status);
        goto send_status;
    }

    const uint32_t flags = initial_env[69];
    if ((flags & 0x40u) != 0) {
        status = 58;
        r_ble_log_internal_x1(0x800300c3u, (flags << 16) | log_link | status);
        goto send_status;
    }

    const uint32_t all_phys = p[2];
    const uint32_t rx_any = all_phys & 2u;
    const uint32_t tx_any = all_phys & 1u;

    if ((!rx_any && p[4] == 0) || (!tx_any && p[3] == 0)) {
        const uint32_t tx = p[3];
        const uint32_t rx = p[4];
        status = 18;
        r_ble_log_internal_x2(0x800300c4u,
                              (tx << 24) | (all_phys << 16) | log_link | status,
                              rx);
        goto send_status;
    }

    if ((!rx_any && (p[4] & 0xf8u) != 0) ||
        (!tx_any && (p[3] & 0xf8u) != 0)) {
        status = 17;
        r_ble_log_internal_x1(0x800300c5u, 0x00070000u | log_link | status);
        goto send_status;
    }

    if ((!rx_any && (p[4] & phy_mask) == 0) ||
        (!tx_any && (p[3] & phy_mask) == 0)) {
        status = 26;
        r_ble_log_internal_x1(0x800300c6u, (phy_mask << 16) | log_link | status);
        goto send_status;
    }

    const uint16_t task = (uint16_t)(log_link | 1u);
    void *const msg = r_ke_msg_alloc(270, task, task, 20);
    volatile unsigned char *const m = msg;

    m[4] = 9;
    r_llc_proc_state_set(msg, link_id, 0);
    *(phy_error_callback_t volatile *)msg = r_llc_loc_phy_upd_proc_err_cb;

    const uint32_t current_all_phys = p[2];
    m[11] = (unsigned char)((current_all_phys & 2u) ? phy_mask
                                                    : (p[4] & phy_mask));
    m[10] = (unsigned char)((current_all_phys & 1u) ? phy_mask
                                                    : (p[3] & phy_mask));
    *(volatile uint16_t *)(m + 16) = *(const volatile uint16_t *)(p + 6);
    m[14] = 1;

    r_ke_msg_send(msg);
    initial_env[69] = (unsigned char)(initial_env[69] | 0x40u);
    status = 0;

send_status:
    r_llc_cmd_stat_send(link_id, opcode, status);
    return 0;
}

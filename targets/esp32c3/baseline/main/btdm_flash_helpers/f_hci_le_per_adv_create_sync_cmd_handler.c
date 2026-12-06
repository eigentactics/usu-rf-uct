/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uintptr_t alias_uintptr __attribute__((__may_alias__));

extern uint8_t *p_llm_env;

struct coex_hooks {
    void (*notify)(uint32_t activity, uint32_t operation, uint32_t enable);
};

extern const struct coex_hooks *bt_rf_coex_hooks_p;

extern uint32_t llm_is_pal_empty(void);
extern uint32_t r_llm_activity_syncing_get(void);
extern const uint8_t *r_sdk_config_get_opts(void);
extern uint32_t r_llm_is_dev_synced(const uint8_t *address,
                                    uint32_t address_type, uint32_t sid);
extern uint32_t r_llm_activity_free_get(uint8_t *activity);
extern uint32_t r_lld_scan_create_sync(uint32_t activity, uint32_t options,
                                       uint32_t sid, uint32_t address_type,
                                       uint32_t address_lo, uint32_t address_hi);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t arg);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t arg1, uint32_t arg2);
extern void r_llm_cmd_stat_send(uint32_t opcode, uint32_t status);
extern void r_assert_err(uint32_t condition, const char *file, uint32_t line);

/*
 * The replacement link must expose these two llm_scan.o local symbols
 * (or provide aliases at their original addresses). The anchor is shared
 * storage, and the listing does not include the bytes of the assertion string.
 */
extern uint8_t sync_anchor_byte __asm__("w59_llm_scan_LANCHOR0");
extern const char sync_assert_file[] __asm__("w59_llm_scan_LC0");

static inline uint8_t *sync_activity_slot(uint8_t activity)
{
    uintptr_t base = *(const alias_uintptr *)(p_llm_env + 8);
    return (uint8_t *)base + 68u * activity;
}

uint32_t f_hci_le_per_adv_create_sync_cmd_handler(const uint8_t *cmd,
                                                uint32_t opcode)
{
    uint32_t timeout = *(const alias_u16 *)(cmd + 12);
    uint32_t options = cmd[0];
    uint32_t address_type = cmd[2];
    uint32_t sid = cmd[1];
    uint32_t skip = *(const alias_u16 *)(cmd + 10);
    uint32_t status;
    uint32_t result = 0;
    uint8_t activity;
    uint8_t *env;
    const uint8_t *config;
    uint32_t address_lo, address_hi;
    const struct coex_hooks *hooks;

    if ((uint16_t)(timeout - 10u) > 0x3ff6u ||
        (options | address_type) > 1u || sid > 15u || skip > 499u) {
        r_ble_log_internal_x2(0x802e020du, (skip << 16) | timeout,
                              (options << 24) | (sid << 16) |
                              (address_type << 8) | 18u);
        status = 18;
        goto send_status;
    }

    if (options == 1u && llm_is_pal_empty()) {
        r_ble_log_internal_x1(0x802e020eu, 268u);
        status = 12;
        goto send_status;
    }

    env = p_llm_env;
    if (env[215] == 1u) {
        status = 12;
        goto send_status;
    }
    env[215] = 2;

    activity = (uint8_t)r_llm_activity_syncing_get();
    config = r_sdk_config_get_opts();
    if (activity < config[13]) {
        r_ble_log_internal_x1(0x802e020fu, ((uint32_t)activity << 8) | 12u);
        status = 12;
        goto send_status;
    }

    if (cmd[0] == 0u && r_llm_is_dev_synced(cmd + 3, cmd[2], cmd[1])) {
        r_ble_log_internal_x1(0x802e0210u, ((uint32_t)cmd[0] << 8) | 11u);
        status = 11;
        goto send_status;
    }

    status = r_llm_activity_free_get(&activity);
    if (status != 0u) {
        r_ble_log_internal_x1(0x802e0211u, ((uint32_t)activity << 8) | status);
        goto send_status;
    }

    sync_activity_slot(activity)[64] = 14;
    sync_anchor_byte = UINT8_MAX;
    r_ble_log_internal_x1(0x404e0212u, 0x0e00u | activity);

    if (*(const alias_uintptr *)sync_activity_slot(activity) != 0u)
        r_assert_err(0, sync_assert_file, 900);

    address_lo = (uint32_t)cmd[5] << 16;
    address_hi = cmd[7];
    *(alias_uintptr *)sync_activity_slot(activity) = (uintptr_t)cmd;

    address_lo |= (uint32_t)cmd[3] | ((uint32_t)cmd[4] << 8) |
                  ((uint32_t)cmd[6] << 24);
    address_hi |= (uint32_t)cmd[8] << 8;

    result = 1;
    status = r_lld_scan_create_sync(activity, cmd[0], cmd[1], cmd[2],
                                     address_lo, address_hi);
    hooks = bt_rf_coex_hooks_p;
    if (hooks != 0 && hooks->notify != 0)
        hooks->notify(activity, 6, 1);

send_status:
    r_llm_cmd_stat_send(opcode, status);
    return result;
}

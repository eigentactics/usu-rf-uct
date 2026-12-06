/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern uint8_t llm_sync_cancel_cc_act_id[];
extern uint32_t llm_is_pal_empty(void);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void (*cmd_status_fn)(uint32_t, uint32_t);
typedef uint32_t (*sync_count_fn)(void);
typedef const uint8_t *(*get_config_fn)(void);
typedef uint32_t (*find_sync_fn)(const uint8_t *, uint32_t, uint32_t);
typedef uint32_t (*alloc_activity_fn)(uint8_t *);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*start_sync_fn)(uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t, uint32_t);
typedef void (*coex_hook_fn)(uint32_t, uint32_t, uint32_t);

static inline uint8_t *activity_slot(uint8_t activity_id)
{
    const uint8_t *env = p_llm_env;
    uint32_t base = *(const alias_u32 *)(env + 8);
    return (uint8_t *)(uintptr_t)base + 68u * activity_id;
}

uint32_t f_hci_le_per_adv_create_sync_cmd_handler(uint32_t param,
                                                uint32_t opcode)
{
    const uint8_t *cmd = (const uint8_t *)(uintptr_t)param;
    uint32_t retained = 0;
    uint32_t status = 0x12;
    uint16_t timeout = *(const alias_u16 *)(cmd + 12);

    if ((uint16_t)(timeout - 10) > 0x3ff6u ||
        cmd[0] > 1 || cmd[2] > 1 || cmd[1] > 15 ||
        *(const alias_u16 *)(cmd + 10) > 499u)
        goto send_status;

    status = 0x0c;
    if (cmd[0] == 1 && llm_is_pal_empty() != 0)
        goto send_status;

    uint8_t *env = p_llm_env;
    if (env[215] == 1)
        goto send_status;
    env[215] = 2;

    uint8_t activity_id =
        (uint8_t)((sync_count_fn)r_ip_funcs_p[1296 / 4])();
    const uint8_t *config = ((get_config_fn)r_plf_funcs_p[56 / 4])();
    if (activity_id < config[13])
        goto send_status;

    if (cmd[0] == 0 &&
        ((find_sync_fn)r_ip_funcs_p[1244 / 4])(cmd + 3, cmd[2], cmd[1]) != 0) {
        status = 0x0b;
        goto send_status;
    }

    status = ((alloc_activity_fn)r_ip_funcs_p[1196 / 4])(&activity_id);
    if (status != 0)
        goto send_status;

    uint8_t *slot = activity_slot(activity_id);
    slot[64] = 14;
    uint32_t prior_param = *(const alias_u32 *)slot;
    llm_sync_cancel_cc_act_id[0] = 0xff;
    if (prior_param != 0)
        ((assert_fn)r_plf_funcs_p[8 / 4])(0, "llm_scan.c", 900);

    slot = activity_slot(activity_id);
    uint32_t addr_byte2 = cmd[5];
    uint32_t addr_byte4 = cmd[7];
    start_sync_fn start_sync = (start_sync_fn)r_ip_funcs_p[988 / 4];
    *(alias_u32 *)slot = param;

    uint32_t addr_lo = (uint32_t)cmd[3] | ((uint32_t)cmd[4] << 8) |
                       (addr_byte2 << 16) | ((uint32_t)cmd[6] << 24);
    uint32_t addr_hi = addr_byte4 | ((uint32_t)cmd[8] << 8);
    retained = 1;
    status = start_sync(activity_id, cmd[0], cmd[1], cmd[2], addr_lo, addr_hi);

    void **hooks = bt_rf_coex_hooks_p;
    if (hooks != 0) {
        coex_hook_fn hook = (coex_hook_fn)hooks[0];
        if (hook != 0)
            hook(activity_id, 6, 1);
    }

send_status:
    ((cmd_status_fn)r_ip_funcs_p[1212 / 4])(opcode, status);
    return retained;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void *sdk_cfg_priv_opts;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern uint8_t co_null_bdaddr[];

typedef uint8_t *scan_ptr_slot __attribute__((__may_alias__));
typedef uint16_t scan_u16_slot __attribute__((__may_alias__));

#define SCAN_FN(table, offset, type) ((type)((table)[(offset) / 4u]))

static uint16_t scan_load16(const void *p)
{
    return *(const scan_u16_slot *)p;
}

static void scan_store16(void *p, uint16_t value)
{
    *(scan_u16_slot *)p = value;
}

static uint8_t *scan_activity(uint8_t *env, uint8_t id)
{
    return *(scan_ptr_slot *)(env + 8) + 68u * id;
}

static uint8_t *scan_params(uint8_t *activity)
{
    return *(scan_ptr_slot *)activity;
}

static uint8_t scan_activity_limit(void)
{
    const uint8_t *config =
        SCAN_FN(r_plf_funcs_p, 56, const uint8_t *(*)(void))();
    return config[13];
}

static void scan_coex_notify(uint8_t id, uint32_t enabled)
{
    void **hooks = bt_rf_coex_hooks_p;

    if (hooks != 0 && hooks[0] != 0)
        ((void (*)(uint32_t, uint32_t, uint32_t))hooks[0])(id, 3, enabled);
}

static void scan_save_settings(uint8_t *env, uint8_t id,
                               const uint8_t *cmd, uint8_t filter_enabled)
{
    uint8_t *activity;

    env[212] = (uint8_t)((env[212] & 0xfcu) | filter_enabled |
                         ((cmd[1] == 2u) ? 2u : 0u));
    activity = scan_activity(env, id);
    scan_store16(activity + 40, scan_load16(cmd + 2));
    scan_store16(activity + 42, scan_load16(cmd + 4));
}

uint32_t f_hci_le_set_ext_scan_en_cmd_handler(uint32_t command,
                                             uint32_t opcode)
{
    const uint8_t *cmd = (const uint8_t *)(uintptr_t)command;
    uint8_t *env = p_llm_env;
    uint8_t id = 0;
    uint8_t *activity;
    uint8_t *params;
    uint8_t state;
    uint8_t filter_enabled;
    uint16_t period;
    uint32_t status;

    if (env[215] == 1u) {
        status = 12;
        goto complete;
    }
    env[215] = 2;

    while (id < scan_activity_limit()) {
        state = scan_activity(p_llm_env, id)[64];
        if ((uint8_t)(state - 6u) <= 2u)
            break;
        ++id;
    }

    if (cmd[0] == 0u) {
        if (id < scan_activity_limit() &&
            scan_activity(p_llm_env, id)[64] == 7u) {
            uint32_t stop_status =
                SCAN_FN(r_ip_funcs_p, 1084, uint32_t (*)(void))();

            activity = scan_activity(p_llm_env, id);
            if (stop_status == 0u) {
                activity[64] = 8;
                scan_coex_notify(id, 0);
                return 0;
            }

            activity[64] = 6;
            SCAN_FN(r_modules_funcs_p, 184, void (*)(uint32_t, uint32_t))(3, 0);
            SCAN_FN(r_ip_funcs_p, 1340, void (*)(void))();
            status = 0;
        } else {
            const void *options =
                (const void *)((uintptr_t)&sdk_cfg_priv_opts + 14u);
            status = (scan_load16(options) & 8u) ? 254u : 12u;
        }
        goto complete;
    }

    status = 18;
    if (cmd[0] != 1u || cmd[1] > 2u)
        goto complete;

    period = scan_load16(cmd + 4);
    if (cmd[1] == 2u && (period == 0u || scan_load16(cmd + 2) == 0u))
        goto complete;
    if (period != 0u && scan_load16(cmd + 2) >= (uint32_t)period << 7)
        goto complete;

    if (id < scan_activity_limit()) {
        activity = scan_activity(p_llm_env, id);
        state = activity[64];
        if (state == 8u) {
            status = 12;
            goto complete;
        }

        if (state == 7u) {
            uint8_t *address = 0;

            if (scan_params(activity) == 0) {
                SCAN_FN(r_plf_funcs_p, 8,
                        void (*)(uint32_t, const char *, uint32_t))(0, "llm_scan.c", 681);
            }

            env = p_llm_env;
            params = scan_params(scan_activity(env, id));
            if ((params[0] & 2u) != 0u)
                address = env + 18;

            SCAN_FN(r_ip_funcs_p, 1028,
                    void (*)(uint32_t, uint32_t, uint8_t *))(
                scan_load16(cmd + 2), scan_load16(cmd + 4), address);

            filter_enabled = cmd[1] != 0u;
            if (filter_enabled)
                SCAN_FN(r_ip_funcs_p, 1336, void (*)(void))();

            scan_save_settings(p_llm_env, id, cmd, filter_enabled);
            status = 0;
            goto complete;
        }
    } else {
        status = SCAN_FN(r_ip_funcs_p, 1196, uint32_t (*)(uint8_t *))(&id);
        if (status != 0u)
            goto complete;
    }

    activity = scan_activity(p_llm_env, id);
    if (scan_params(activity) == 0) {
        uint8_t *allocated =
            SCAN_FN(r_modules_funcs_p, 200,
                    uint8_t *(*)(uint32_t, uint32_t, uint32_t, uint32_t))(
                0, 0, 0, 16);

        env = p_llm_env;
        *(scan_ptr_slot *)activity = allocated;
        params = scan_params(scan_activity(env, id));
        scan_store16(params + 6, 16);
        scan_store16(params + 8, 16);
        scan_store16(params, 0);
        params[4] = 0;
        params[2] = 1;
        scan_activity(env, id)[64] = 6;
    }

    env = p_llm_env;
    params = scan_params(scan_activity(env, id));

    if (params[0] == 1u &&
        SCAN_FN(r_modules_funcs_p, 0,
                uint32_t (*)(const uint8_t *, const uint8_t *))(
            env + 18, co_null_bdaddr) != 0u)
        goto complete;

    if (params[0] == 3u &&
        SCAN_FN(r_ip_funcs_p, 636, uint32_t (*)(void))() != 0u) {
        env = p_llm_env;
        if (SCAN_FN(r_modules_funcs_p, 0,
                    uint32_t (*)(const uint8_t *, const uint8_t *))(
                env + 18, co_null_bdaddr) != 0u)
            goto complete;
    }

    filter_enabled = cmd[1] != 0u;
    if (filter_enabled)
        SCAN_FN(r_ip_funcs_p, 1336, void (*)(void))();

    scan_save_settings(p_llm_env, id, cmd, filter_enabled);
    SCAN_FN(r_ip_funcs_p, 1300, void (*)(uint32_t, uint32_t))(id, 1);
    scan_activity(p_llm_env, id)[64] = 7;
    scan_coex_notify(id, 1);
    status = 0;

complete:
    SCAN_FN(r_ip_funcs_p, 1208, void (*)(uint32_t, uint32_t))(opcode, status);
    return 0;
}

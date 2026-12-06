/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint8_t *byte_ptr;
typedef byte_ptr alias_ptr __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void (*scan_coex_hook)(uint32_t, uint32_t, uint32_t);

extern byte_ptr volatile p_llm_env;
extern scan_coex_hook const *volatile bt_rf_coex_hooks_p;
extern const uint8_t sdk_cfg_priv_opts[];
extern const uint8_t co_null_bdaddr[];

extern const uint8_t *r_sdk_config_get_opts(void);
extern uint32_t r_lld_scan_stop(void);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_llm_cmd_cmp_send(uint32_t, uint32_t);
extern void r_llm_env_adv_dup_filt_init_eco(void);
extern uint32_t r_llm_activity_free_get(uint8_t *);
extern void *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t r_co_bdaddr_compare(const uint8_t *, const uint8_t *);
extern uint32_t r_lld_res_list_is_empty(void);
extern void llm_cal_duplicate_scan_defer_count(uint32_t);
extern void r_llm_scan_start_eco(uint32_t, uint32_t);

enum {
    ENV_ACTIVITY_TABLE = 8,
    ENV_RANDOM_ADDR = 18,
    ENV_DUP_FLAGS = 212,
    ENV_SCAN_MODE = 215,
    OPT_ACTIVITY_COUNT = 13,
    ACTIVITY_SIZE = 68,
    ACTIVITY_FIELD_40 = 40,
    ACTIVITY_STATE = 64
};

static inline byte_ptr activity_table(const uint8_t *env)
{
    return *(const alias_ptr *)(env + ENV_ACTIVITY_TABLE);
}

static inline byte_ptr activity_at(byte_ptr table, uint8_t index)
{
    return table + (uint32_t)index * ACTIVITY_SIZE;
}

static inline byte_ptr activity_params(const uint8_t *activity)
{
    return *(const alias_ptr *)activity;
}

static inline void notify_scan_coex(const uint8_t *index, uint32_t enabled)
{
    scan_coex_hook const *hooks = bt_rf_coex_hooks_p;

    if (hooks != 0) {
        scan_coex_hook hook = hooks[0];
        if (hook != 0)
            hook(*index, 1, enabled);
    }
}

int f_hci_le_set_scan_en_cmd_handler(const uint8_t *cmd, uint32_t opcode)
{
    byte_ptr env = p_llm_env;
    uint32_t status;
    uint8_t index;

    if (env[ENV_SCAN_MODE] == 2) {
        status = 12;
        goto complete;
    }
    env[ENV_SCAN_MODE] = 1;

    for (index = 0;; ++index) {
        const uint8_t *opts = r_sdk_config_get_opts();
        if (index >= opts[OPT_ACTIVITY_COUNT])
            break;

        uint8_t state =
            activity_at(activity_table(p_llm_env), index)[ACTIVITY_STATE];
        if ((uint8_t)(state - 6) <= 2)
            break;
    }

    switch (cmd[0]) {
    case 0: {
        const uint8_t *opts = r_sdk_config_get_opts();

        if (index >= opts[OPT_ACTIVITY_COUNT] ||
            activity_at(activity_table(p_llm_env), index)[ACTIVITY_STATE] != 7) {
            status = (*(const alias_u16 *)(sdk_cfg_priv_opts + 14) & 4u)
                         ? 254u : 12u;
            goto complete;
        }

        status = r_lld_scan_stop();
        uint32_t stopped_index = index;
        if (status != 0) {
            r_ble_log_internal_x1(0x802e01f9u,
                                  (stopped_index << 8) | status);
            goto complete;
        }

        activity_at(activity_table(p_llm_env),
                    (uint8_t)stopped_index)[ACTIVITY_STATE] = 8;
        r_ble_log_internal_x1(0x404e01f8u, 0x800u | stopped_index);
        notify_scan_coex(&index, 0);
        goto success;
    }

    case 1:
        break;

    default:
        status = 18;
        goto complete;
    }

    status = 18;
    if (cmd[1] > 1)
        goto complete;

    const uint8_t *opts = r_sdk_config_get_opts();
    if (index >= opts[OPT_ACTIVITY_COUNT]) {
        status = r_llm_activity_free_get(&index);
        if (status != 0) {
            r_ble_log_internal_x1(0x802e01fbu,
                                  ((uint32_t)index << 8) | status);
            goto complete;
        }
    } else {
        uint8_t state =
            activity_at(activity_table(p_llm_env), index)[ACTIVITY_STATE];

        if (state == 8) {
            r_ble_log_internal_x1(0x802e01fau,
                                  ((uint32_t)index << 8) | 12u);
            status = 12;
            goto complete;
        }

        if (state == 7) {
            uint8_t duplicates = cmd[1] != 0;
            if (duplicates)
                r_llm_env_adv_dup_filt_init_eco();

            env = p_llm_env;
            env[ENV_DUP_FLAGS] =
                (uint8_t)((env[ENV_DUP_FLAGS] & 0xfeu) | duplicates);
            goto success;
        }
    }

    byte_ptr activity = activity_at(activity_table(p_llm_env), index);
    if (activity_params(activity) == 0) {
        byte_ptr allocated = r_ke_msg_alloc(0, 0, 0, 16);

        env = p_llm_env;
        *(alias_ptr *)activity = allocated;

        byte_ptr table = activity_table(env);
        byte_ptr params = activity_params(activity_at(table, index));
        *(alias_u16 *)(params + 0) = 0;
        uint8_t configured_index = index;
        *(alias_u16 *)(params + 6) = 16;
        *(alias_u16 *)(params + 8) = 16;
        params[4] = 0;
        params[2] = 1;
        activity_at(table, configured_index)[ACTIVITY_STATE] = 6;
        r_ble_log_internal_x1(0x404e01fcu, 0x600u | configured_index);
    }

    env = p_llm_env;
    byte_ptr params = activity_params(activity_at(activity_table(env), index));
    if ((params[0] & 0xfdu) == 1) {
        uint32_t comparison =
            r_co_bdaddr_compare(env + ENV_RANDOM_ADDR, co_null_bdaddr);
        uint8_t addr_type = params[0];

        if (comparison != 0) {
            r_ble_log_internal_x1(0x802e01fdu,
                                  ((uint32_t)addr_type << 8) | status);
            if (status != 0)
                goto complete;
            goto success;
        }

        if (addr_type == 3 && r_lld_res_list_is_empty() != 0 &&
            r_co_bdaddr_compare(p_llm_env + ENV_RANDOM_ADDR,
                                co_null_bdaddr) != 0) {
            r_ble_log_internal_x1(0x802e01feu,
                                  ((uint32_t)params[0] << 8) | status);
            if (status != 0)
                goto complete;
            goto success;
        }
    }

    uint8_t duplicates = cmd[1] != 0;
    if (duplicates) {
        r_llm_env_adv_dup_filt_init_eco();
        llm_cal_duplicate_scan_defer_count(*(const alias_u16 *)(params + 6));
    }

    env = p_llm_env;
    uint8_t start_index = index;
    env[ENV_DUP_FLAGS] =
        (uint8_t)((env[ENV_DUP_FLAGS] & 0xfeu) | duplicates);
    activity = activity_at(activity_table(env), start_index);
    *(alias_u32 *)(activity + ACTIVITY_FIELD_40) = 0;
    r_llm_scan_start_eco(start_index, 0);

    uint8_t started_index = index;
    activity_at(activity_table(p_llm_env), started_index)[ACTIVITY_STATE] = 7;
    r_ble_log_internal_x1(0x404e01ffu, 0x700u | started_index);
    notify_scan_coex(&index, 1);

success:
    if (cmd[0] == 0)
        return 0;
    status = 0;

complete:
    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}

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
extern void llm_cal_duplicate_scan_defer_count(uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint8_t *(*config_fn)(void);
typedef uint32_t (*status_fn)(void);
typedef uint32_t (*reserve_fn)(uint8_t *);
typedef void (*completion_fn)(uint32_t, uint32_t);
typedef void (*clear_duplicates_fn)(void);
typedef void (*start_fn)(uint32_t, uint32_t);
typedef void (*coex_fn)(uint32_t, uint32_t, uint32_t);
typedef uint8_t *(*allocate_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*address_compare_fn)(const uint8_t *, const uint8_t *);

#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))
#define HALF(base, offset) (*(alias_u16 *)((base) + (offset)))
#define WORD(base, offset) (*(alias_u32 *)((base) + (offset)))

static uint8_t *load_pointer(uint8_t *base, unsigned offset)
{
    return (uint8_t *)(uintptr_t)WORD(base, offset);
}

static uint8_t *activity_at(uint8_t *env, uint8_t index)
{
    return load_pointer(env, 8) + 68u * index;
}

static uint8_t activity_count(void)
{
    return SLOT(r_plf_funcs_p, 56, config_fn)()[13];
}

static void set_duplicate_flag(uint8_t *env, unsigned enabled)
{
    env[212] = (uint8_t)((env[212] & 0xfeu) | (enabled != 0));
}

static void notify_coex(uint8_t index, unsigned enabled)
{
    void **hooks = bt_rf_coex_hooks_p;
    if (hooks != 0) {
        coex_fn hook = (coex_fn)hooks[0];
        if (hook != 0)
            hook(index, 1, enabled);
    }
}

uint32_t f_hci_le_set_scan_en_cmd_handler(uint32_t param, uint32_t opcode)
{
    const uint8_t *cmd = (const uint8_t *)(uintptr_t)param;
    uint8_t *env = p_llm_env;
    uint8_t index;
    uint8_t state;
    uint8_t *entry;
    uint8_t *settings;
    uint32_t status;
    unsigned duplicates;

    if (env[215] == 2) {
        status = 12;
        goto complete;
    }
    env[215] = 1;

    for (index = 0; index < activity_count(); ++index) {
        state = activity_at(p_llm_env, index)[64];
        if ((uint8_t)(state - 6) <= 2u)
            break;
    }

    if (cmd[0] == 0) {
        if (index >= activity_count() ||
            activity_at(p_llm_env, index)[64] != 7) {
            uint16_t opts = *(const volatile alias_u16 *)
                ((uintptr_t)&sdk_cfg_priv_opts + 14u);
            status = (opts & 4u) ? 254u : 12u;
            goto complete;
        }

        status = SLOT(r_ip_funcs_p, 1084, status_fn)();
        if (status != 0)
            goto complete;

        activity_at(p_llm_env, index)[64] = 8;
        notify_coex(index, 0);
        goto success;
    }

    status = 18;
    if (cmd[0] != 1 || cmd[1] > 1)
        goto complete;

    if (index >= activity_count()) {
        status = SLOT(r_ip_funcs_p, 1196, reserve_fn)(&index);
        if (status != 0)
            goto complete;
    } else {
        state = activity_at(p_llm_env, index)[64];
        if (state == 8) {
            status = 12;
            goto complete;
        }
        if (state == 7) {
            duplicates = cmd[1];
            if (duplicates != 0)
                SLOT(r_ip_funcs_p, 1336, clear_duplicates_fn)();
            set_duplicate_flag(p_llm_env, duplicates);
            goto success;
        }
    }

    entry = activity_at(p_llm_env, index);
    if (load_pointer(entry, 0) == 0) {
        uint8_t *allocated =
            SLOT(r_modules_funcs_p, 200, allocate_fn)(0, 0, 0, 16);
        env = p_llm_env;
        WORD(entry, 0) = (uint32_t)(uintptr_t)allocated;

        uint8_t *activities = load_pointer(env, 8);
        settings = load_pointer(activities + 68u * index, 0);
        HALF(settings, 6) = 16;
        HALF(settings, 8) = 16;
        HALF(settings, 0) = 0;
        settings[4] = 0;
        settings[2] = 1;
        activities[68u * index + 64u] = 6;
    }

    env = p_llm_env;
    settings = load_pointer(activity_at(env, index), 0);
    if ((settings[0] & 0xfdu) == 1u) {
        if (SLOT(r_modules_funcs_p, 0, address_compare_fn)
                (env + 18, co_null_bdaddr) != 0)
            goto address_check_failed;

        if (settings[0] == 3 &&
            SLOT(r_ip_funcs_p, 636, status_fn)() != 0) {
            env = p_llm_env;
            if (SLOT(r_modules_funcs_p, 0, address_compare_fn)
                    (env + 18, co_null_bdaddr) != 0)
                goto address_check_failed;
        }
    }

    duplicates = cmd[1];
    if (duplicates != 0) {
        SLOT(r_ip_funcs_p, 1336, clear_duplicates_fn)();
        llm_cal_duplicate_scan_defer_count(HALF(settings, 6));
    }

    env = p_llm_env;
    {
        uint8_t start_index = index;
        set_duplicate_flag(env, duplicates);
        WORD(activity_at(env, start_index), 40) = 0;
        SLOT(r_ip_funcs_p, 1300, start_fn)(start_index, 0);
    }
    {
        uint8_t started_index = index;
        activity_at(p_llm_env, started_index)[64] = 7;
        notify_coex(started_index, 1);
    }
    goto success;

address_check_failed:
    if (status != 0)
        goto complete;

success:
    if (cmd[0] == 0)
        return 0;
    status = 0;

complete:
    SLOT(r_ip_funcs_p, 1208, completion_fn)(opcode, status);
    return 0;
}

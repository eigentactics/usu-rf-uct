/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern uint8_t co_null_bdaddr[];

/* The configuration halfword is relative to the symbol, not its contents. */
extern const uint8_t sdk_cfg_bytes[] __asm__("sdk_cfg_priv_opts");
extern void *controller_memcpy(void *, const void *, size_t) __asm__("memcpy");

#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))

typedef const uint8_t *(*get_config_fn)(void);
typedef uint32_t (*lookup_fn)(uint32_t, uint32_t);
typedef uint32_t (*index_fn)(uint32_t);
typedef uint32_t (*alloc_fn)(uint8_t *);
typedef void (*init_fn)(uint32_t);
typedef uint32_t (*compare_fn)(const void *, const void *);
typedef uint32_t (*peer_check_fn)(const void *, uint32_t);
typedef uint32_t (*start_fn)(uint32_t, void *);
typedef void (*coex_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*complete_fn)(uint32_t, uint32_t);

static uint16_t get_le16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t get_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void put_le16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
}

static void put_le32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
    p[2] = (uint8_t)(v >> 16);
    p[3] = (uint8_t)(v >> 24);
}

static uint8_t *load_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)get_le32(p);
}

uint32_t hci_le_set_adv_en_cmd_handler(void *param, uint32_t opcode)
{
    uint8_t *cmd = param;
    _Alignas(8) uint8_t frame[48];
    uint8_t *id = frame + 6;
    uint8_t *reserved_id = frame + 7;
    uint8_t *args = frame + 8;
    uint8_t *env, *sets, *set, *params;
    uint32_t status, active, hook_id;
    uint8_t enable, limit, random_addr, phy;
    void **hooks;

    if (((const uint8_t *)p_llm_env)[215] == 2 ||
        SLOT(r_plf_funcs_p, 240, get_config_fn)()[37] == 0) {
        status = 12;
        goto complete;
    }

    ((uint8_t *)p_llm_env)[215] = 1;
    status = SLOT(r_ip_funcs_p, 1348, lookup_fn)(255, 0);
    enable = cmd[0];
    *id = (uint8_t)status;

    if (enable > 1) {
        status = 18;
        goto complete;
    }

    limit = SLOT(r_plf_funcs_p, 56, get_config_fn)()[13];
    if (enable == 0) {
        if (*id >= limit ||
            load_ptr((const uint8_t *)p_llm_env + 8)[68u * *id + 64] != 2) {
            status = (get_le16(sdk_cfg_bytes + 14) & 1u) ? 254u : 12u;
            goto complete;
        }

        status = SLOT(r_ip_funcs_p, 488, index_fn)(*id);
        if (status != 0)
            goto complete;

        hook_id = *id;
        sets = load_ptr((const uint8_t *)p_llm_env + 8);
        sets[68u * hook_id + 64] = 3;
        active = 0;
        goto notify;
    }

    if (*id >= limit) {
        status = SLOT(r_ip_funcs_p, 1196, alloc_fn)(id);
        if (status != 0)
            goto complete;
        SLOT(r_ip_funcs_p, 1356, init_fn)(*id);
    } else if (load_ptr((const uint8_t *)p_llm_env + 8)[68u * *id + 64] != 1) {
        status = 12;
        goto complete;
    }

    env = p_llm_env;
    *reserved_id = 0;
    sets = load_ptr(env + 8);
    params = load_ptr(sets + 68u * *id);

    if ((params[11] & 1u) &&
        SLOT(r_modules_funcs_p, 0, compare_fn)(env + 18, co_null_bdaddr) != 0) {
        status = 18;
        goto complete;
    }

    if (get_le16(params + 2) & 1u) {
        status = SLOT(r_ip_funcs_p, 1196, alloc_fn)(reserved_id);
        if (status != 0)
            goto complete;

        if ((get_le16(params + 2) & 12u) &&
            SLOT(r_ip_funcs_p, 1240, peer_check_fn)(params + 13, params[12]) != 0) {
            status = 11;
            goto complete;
        }
    }

    put_le16(args + 24, get_le16(params + 2));
    put_le32(args + 12, (uint32_t)params[7] |
                        ((uint32_t)params[8] << 8) |
                        ((uint32_t)params[9] << 16));
    args[29] = params[10];
    args[30] = params[11];
    random_addr = args[30] & 1u;
    args[31] = params[12];
    controller_memcpy(args + 6, params + 13, 6);

    args[32] = params[19];
    env = p_llm_env;
    args[33] = params[20];
    phy = params[21];
    args[34] = phy;
    args[35] = params[22];
    args[36] = phy;
    args[37] = params[24];
    args[38] = params[25];

    if (random_addr) {
        controller_memcpy(args, env + 18, 6);
    } else {
        put_le32(args, get_le32(env + 12));
        put_le16(args + 4, get_le16(env + 16));
    }

    set = load_ptr(env + 8) + 68u * *id;
    put_le16(args + 26, 0);
    args[28] = 0;
    put_le16(args + 16, get_le16(set + 40));
    put_le16(args + 20, get_le16(set + 42));
    put_le16(args + 18, get_le16(set + 50));
    put_le16(args + 22, get_le16(set + 52));
    args[39] = env[198];

    status = SLOT(r_ip_funcs_p, 484, start_fn)(*id, args);
    if (status != 0)
        goto complete;

    hook_id = *id;
    sets = load_ptr((const uint8_t *)p_llm_env + 8);
    set = sets + 68u * hook_id;
    set[64] = 2;
    if (get_le16(params + 2) & 1u) {
        uint8_t other = *reserved_id;
        set[62] = other;
        sets[68u * other + 64] = 4;
    }
    active = 1;

notify:
    hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL) {
        coex_fn hook = SLOT(hooks, 0, coex_fn);
        if (hook != NULL)
            hook(hook_id, 0, active);
    }

    if (cmd[0] == 0)
        return 0;
    status = 0;

complete:
    SLOT(r_ip_funcs_p, 1208, complete_fn)(opcode, status);
    return 0;
}

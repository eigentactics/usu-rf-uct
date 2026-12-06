/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern uint8_t g_ble_con_interval_min[];
extern uint8_t co_null_bdaddr[];
extern const uint8_t one_bits[];

extern void lld_peer_rpa_to_id(uint8_t *addr, uint8_t *addr_type);

typedef uint8_t *(*get_config_fn)(void);
typedef uint32_t (*peer_connected_fn)(const uint8_t *, uint32_t);
typedef uint32_t (*addr_equal_fn)(const uint8_t *, const uint8_t *);
typedef uint32_t (*get_activity_fn)(uint8_t *);
typedef uint32_t (*plan_request_fn)(void *);
typedef void (*assert_error_fn)(uint32_t, const char *, uint32_t);
typedef void (*assert_param_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*coex_notify_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*start_init_fn)(void *);
typedef void (*command_status_fn)(uint32_t, uint32_t);

static uint32_t load16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load32(const uint8_t *p)
{
    return load16(p) | (load16(p + 2) << 16);
}

static void store16(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

static void store32(uint8_t *p, uint32_t value)
{
    store16(p, value);
    store16(p + 2, value >> 16);
}

static uint8_t *activity_table(const uint8_t *env)
{
    return (uint8_t *)(uintptr_t)load32(env + 8);
}

uint32_t f_hci_le_ext_create_con_cmd_handler(void *param, uint32_t opcode)
{
    _Alignas(16) uint8_t frame[176];
    uint8_t *const cmd = param;
    uint8_t *const activity = frame + 6;
    uint8_t *const peer_type = frame + 7;
    uint8_t *const peer_addr = frame + 8;
    uint8_t *const init = frame + 16;
    uint8_t *const plans = frame + 80;
    uint8_t *env;
    uint8_t *table;
    uint8_t *entry;
    uint32_t status;
    uint32_t result = 0;
    uint32_t mask, count, i, interval_floor, own_type;
    uint32_t selected;

    *activity = 0;
    memset(plans, 0, 96);

    env = p_llm_env;
    if (env[215] == 1) {
        status = 12;
        goto send_status;
    }
    env[215] = 2;

    for (;;) {
        const uint8_t *config = ((get_config_fn)r_plf_funcs_p[56 / 4])();
        uint32_t index = *activity;

        if (index >= config[13])
            break;
        table = activity_table(p_llm_env);
        if (table[68 * index + 64] == 5)
            break;
        *activity = (uint8_t)(index + 1);
    }

    {
        const uint8_t *config = ((get_config_fn)r_plf_funcs_p[56 / 4])();
        if (*activity < config[13]) {
            status = 12;
            goto send_status;
        }
    }

    if (cmd[0] == 0 &&
        ((peer_connected_fn)r_ip_funcs_p[1240 / 4])(cmd + 3, cmd[2])) {
        status = 11;
        goto send_status;
    }

    *peer_type = cmd[2];
    memcpy(peer_addr, cmd + 3, 6);
    if (((const uint8_t *)p_llm_env)[198] != 0)
        lld_peer_rpa_to_id(peer_addr, peer_type);

    mask = cmd[9];
    if ((mask & ~7u) != 0)
        goto invalid_parameters;

    count = (uint8_t)(one_bits[mask] + one_bits[0]);

    for (i = 0; i < count; ++i) {
        const uint8_t *p = cmd + 10 + 16 * i;
        uint32_t scan_interval, scan_window;

        if ((mask & 2u) != 0 && i == (mask & 1u))
            continue;
        scan_window = load16(p + 2);
        scan_interval = load16(p);
        if (scan_interval < scan_window || scan_window <= 3 ||
            scan_interval <= 3)
            goto invalid_parameters;
    }

    interval_floor = load16(g_ble_con_interval_min);
    for (i = 0; i < count; ++i) {
        const uint8_t *p = cmd + 10 + 16 * i;
        uint32_t interval_min = load16(p + 4);
        uint32_t interval_max = load16(p + 6);
        uint32_t latency, timeout;

        if (interval_max < interval_min || load16(p + 14) < load16(p + 12))
            goto invalid_parameters;
        timeout = load16(p + 10);
        if (interval_min < interval_floor || interval_max > 3200 ||
            (uint16_t)(timeout - 10) > 3190)
            goto invalid_parameters;
        latency = load16(p + 8);
        if (latency > 499 ||
            10 * timeout < (5 * (latency + 1) * interval_max + 1) / 2)
            goto invalid_parameters;
    }

    if (*peer_type > 1)
        goto invalid_parameters;
    own_type = cmd[1];
    if (own_type > 3)
        goto invalid_parameters;
    if ((own_type & 1u) != 0 &&
        ((addr_equal_fn)r_modules_funcs_p[0])(
            (const uint8_t *)p_llm_env + 18, co_null_bdaddr))
        goto invalid_parameters;

    status = ((get_activity_fn)r_ip_funcs_p[1196 / 4])(activity);
    if (status != 0)
        goto send_status;

    for (i = 0; i < count; ++i) {
        const uint8_t *p = cmd + 10 + 16 * i;
        uint8_t *plan = plans + 32 * i;
        uint32_t index = *activity;
        uint32_t interval_min = 2 * load16(p + 4);
        uint32_t interval_max = 2 * load16(p + 6);
        uint32_t duration_min = load16(p + 12);
        uint32_t duration_max = load16(p + 14);

        if (duration_min > interval_min)
            duration_min = interval_min;
        if (duration_min < 5)
            duration_min = 5;
        if (duration_max > interval_max)
            duration_max = interval_max;
        if (duration_max < duration_min)
            duration_max = duration_min;

        store32(plan + 0, interval_min);
        store32(plan + 4, interval_max);
        store32(plan + 8, duration_min);
        store32(plan + 12, duration_max);
        store16(plan + 16, index);
        plan[18] = 0;
        plan[19] = 0;
        if (((plan_request_fn)r_ip_funcs_p[1784 / 4])(plan) != 0) {
            status = 59;
            goto send_status;
        }
    }

    entry = activity_table(p_llm_env) + 68 * (uint32_t)*activity;
    if (load32(entry) != 0)
        ((assert_error_fn)r_plf_funcs_p[8 / 4])(0, "llm_init.c", 501);

    own_type = cmd[1];
    switch (own_type) {
    case 0:
    case 2:
        env = p_llm_env;
        entry = activity_table(env) + 68 * (uint32_t)*activity;
        store32(entry + 4, load32(env + 12));
        store16(entry + 8, load16(env + 16));
        break;
    case 1:
    case 3:
        env = p_llm_env;
        entry = activity_table(env) + 68 * (uint32_t)*activity;
        memcpy(entry + 4, env + 18, 6);
        break;
    default:
        ((assert_param_fn)r_plf_funcs_p[12 / 4])(
            own_type, 0, "llm_init.c", 522);
        break;
    }

    env = p_llm_env;
    table = activity_table(env);
    store32(table + 68 * (uint32_t)*activity, (uint32_t)(uintptr_t)cmd);
    selected = *activity;
    table[68 * selected + 64] = 5;

    memcpy(init + 6, peer_addr, 6);
    memcpy(init + 12, env + 29, 5);
    mask = cmd[9];
    init[18] = (uint8_t)mask;

    for (i = 0; i < count; ++i) {
        const uint8_t *p = cmd + 10 + 16 * i;
        const uint8_t *plan = plans + 32 * i;
        uint8_t *phy = init + 24 + 12 * i;

        store16(phy + 0, load16(p));
        store16(phy + 2, load16(p + 2));
        store16(phy + 4, load32(plan + 20) >> 1);
        store16(phy + 6, load32(plan + 24));
        store16(phy + 8, load16(p + 8));
        store16(phy + 10, load16(p + 10));
    }

    if ((mask & 5u) == 5u) {
        uint8_t *first = init + 24;
        uint8_t *last = first + 12 * (count - 1);
        uint32_t total_window = load16(first + 2) + load16(last + 2);

        if (load16(first) < total_window)
            store16(first, total_window);
        if (load16(last) < total_window)
            store16(last, total_window);
    }

    init[19] = (uint8_t)selected;
    init[20] = cmd[1];
    init[21] = *peer_type;
    init[22] = cmd[0];
    entry = activity_table(env) + 68 * selected;
    store32(init, load32(entry + 4));
    store16(init + 4, load16(entry + 8));
    init[17] = 1;
    init[60] = env[198];

    {
        void **hooks = bt_rf_coex_hooks_p;
        if (hooks != NULL && hooks[0] != NULL)
            ((coex_notify_fn)hooks[0])(selected, 3, 1);
    }

    status = ((start_init_fn)r_ip_funcs_p[1172 / 4])(init);
    if (status != 0)
        status = 3;
    result = 1;
    goto send_status;

invalid_parameters:
    status = 18;
send_status:
    ((command_status_fn)r_ip_funcs_p[1212 / 4])(opcode, status);
    return result;
}

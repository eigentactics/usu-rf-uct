/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern uint8_t co_null_bdaddr[];
extern uint8_t g_ble_con_interval_min[];
extern void lld_peer_rpa_to_id(uint8_t *, uint8_t *);

static uint16_t get16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t get32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void put16(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
}

static void put32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
    p[2] = (uint8_t)(v >> 16);
    p[3] = (uint8_t)(v >> 24);
}

static uint8_t *activity_table(const uint8_t *env)
{
    return (uint8_t *)(uintptr_t)get32(env + 8);
}

static void copy_bytes(void *dst, const void *src, size_t n)
{
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    (void)copy(dst, src, n);
}

static uint32_t clamp_event_length(uint32_t length, uint32_t interval)
{
    if (length > interval)
        length = interval;
    return length < 5 ? 5 : length;
}

uint32_t f_hci_le_create_con_cmd_handler(void *arg, uint32_t opcode)
{
    const uint8_t *cmd = arg;
    _Alignas(4) uint8_t frame[112];
    uint8_t *const slot = frame + 6;
    uint8_t *const peer_type = frame + 7;
    uint8_t *const peer_addr = frame + 8;
    uint8_t *const plan = frame + 16;
    uint8_t *const init = frame + 48;
    uint8_t *env = p_llm_env;
    uint8_t *table, *activity, *record;
    const uint8_t *cfg;
    uint32_t status, scan_interval, scan_window, interval_min, interval_max;
    uint32_t latency, timeout, event_min, event_max;
    uint8_t own_type, index;
    void **hooks;

    *slot = 0;
    status = 12;
    if (env[215] == 2)
        goto done;
    env[215] = 1;

    for (;;) {
        cfg = ((const uint8_t *(*)(void))r_plf_funcs_p[56 / 4])();
        index = *slot;
        if (index >= cfg[13])
            break;
        env = p_llm_env;
        if (activity_table(env)[68u * index + 64] == 5)
            break;
        *slot = (uint8_t)(index + 1);
    }

    cfg = ((const uint8_t *(*)(void))r_plf_funcs_p[56 / 4])();
    if (*slot < cfg[13])
        goto done;

    if (cmd[4] == 0 &&
        ((uint32_t (*)(const uint8_t *, uint32_t))
             r_ip_funcs_p[1240 / 4])(cmd + 6, cmd[5]) != 0) {
        status = 11;
        goto done;
    }

    *peer_type = cmd[5];
    copy_bytes(peer_addr, cmd + 6, 6);
    env = p_llm_env;
    if (env[198] != 0)
        lld_peer_rpa_to_id(peer_addr, peer_type);

    status = 18;
    scan_window = get16(cmd + 2);
    scan_interval = get16(cmd);
    if (scan_interval < scan_window)
        goto done;

    interval_min = get16(cmd + 14);
    interval_max = get16(cmd + 16);
    if (interval_max < interval_min ||
        (uint16_t)(scan_window - 4u) > 0x3ffcu ||
        (uint16_t)(scan_interval - 4u) > 0x3ffcu ||
        get16(cmd + 24) < get16(cmd + 22))
        goto done;

    timeout = get16(cmd + 20);
    if (interval_min < get16(g_ble_con_interval_min) ||
        interval_max > 3200u ||
        (uint16_t)(timeout - 10u) > 3190u)
        goto done;

    latency = get16(cmd + 18);
    if (latency > 499u || *peer_type > 3u)
        goto done;
    own_type = cmd[12];
    if (own_type > 3u || (latency + 1u) * interval_max >= 4u * timeout)
        goto done;

    if ((own_type & 1u) != 0) {
        env = p_llm_env;
        if (((uint32_t (*)(const uint8_t *, const uint8_t *))
                 r_modules_funcs_p[0])(env + 18, co_null_bdaddr) != 0)
            goto done;
    }

    status = ((uint32_t (*)(uint8_t *))r_ip_funcs_p[1196 / 4])(slot);
    if (status != 0)
        goto done;

    interval_min = 2u * get16(cmd + 14);
    interval_max = 2u * get16(cmd + 16);
    event_min = clamp_event_length(get16(cmd + 22), interval_min);
    event_max = clamp_event_length(get16(cmd + 24), interval_max);

    put32(plan + 0, interval_min);
    put32(plan + 4, interval_max);
    put32(plan + 8, event_min);
    put16(plan + 16, *slot);
    put32(plan + 12, event_max);
    put16(plan + 18, 0);
    if (((uint32_t (*)(uint8_t *))r_ip_funcs_p[1784 / 4])(plan) != 0) {
        status = 13;
        goto done;
    }

    env = p_llm_env;
    activity = activity_table(env) + 68u * *slot;
    if (get32(activity) != 0) {
        ((void (*)(uint32_t, const char *, uint32_t))
             r_plf_funcs_p[8 / 4])(0, "llm_init.c", 218);
    }

    env = p_llm_env;
    activity = activity_table(env) + 68u * *slot;
    record = ((uint8_t *(*)(uint32_t, uint32_t, uint32_t, uint32_t))
                  r_modules_funcs_p[200 / 4])(0, 0, 0, 58);
    put32(activity, (uintptr_t)record);

    env = p_llm_env;
    table = activity_table(env);
    record = (uint8_t *)(uintptr_t)get32(table + 68u * *slot);
    if (record != NULL) {
        uint32_t saved_timeout;

        record[9] = 1;
        put16(record + 10, get16(cmd));
        put16(record + 12, get16(cmd + 2));
        record[0] = cmd[4];
        own_type = cmd[12];
        record[1] = own_type;
        record[2] = *peer_type;
        copy_bytes(record + 3, peer_addr, 6);
        put16(record + 14, get16(cmd + 14));
        put16(record + 16, get16(cmd + 16));
        put16(record + 18, get16(cmd + 18));
        saved_timeout = get16(cmd + 20);
        put16(record + 22, event_min);
        put16(record + 24, event_max);
        put16(record + 20, saved_timeout);

        if (own_type == 0 || own_type == 2) {
            activity = table + 68u * *slot;
            put32(activity + 4, get32(env + 12));
            put16(activity + 8, get16(env + 16));
        } else if (own_type == 1 || own_type == 3) {
            copy_bytes(table + 68u * *slot + 4, env + 18, 6);
        } else {
            ((void (*)(uint32_t, uint32_t, const char *, uint32_t))
                 r_plf_funcs_p[12 / 4])(own_type, 0, "llm_init.c", 260);
        }
    }

    index = *slot;
    env = p_llm_env;
    activity_table(env)[68u * index + 64] = 5;
    copy_bytes(init + 6, peer_addr, 6);
    copy_bytes(init + 12, env + 29, 5);
    init[18] = 1;
    init[19] = index;
    put16(init + 24, get16(cmd));
    put16(init + 26, get16(cmd + 2));
    put16(init + 28, get32(plan + 20) >> 1);
    put16(init + 30, get32(plan + 24));
    put16(init + 32, get16(cmd + 18));
    put16(init + 34, get16(cmd + 20));
    init[20] = cmd[12];
    init[21] = *peer_type;
    init[22] = cmd[4];

    activity = activity_table(env) + 68u * index;
    init[17] = 0;
    put32(init, get32(activity + 4));
    put16(init + 4, get16(activity + 8));
    init[60] = env[198];

    hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL && hooks[0] != NULL)
        ((void (*)(uint32_t, uint32_t, uint32_t))hooks[0])(index, 1, 1);

    status = ((uint32_t (*)(uint8_t *))r_ip_funcs_p[1172 / 4])(init) != 0
                 ? 3u : 0u;

done:
    ((void (*)(uint32_t, uint32_t))r_ip_funcs_p[1212 / 4])(opcode, status);
    return 0;
}

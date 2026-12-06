/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t *volatile p_llm_env;
extern const uint8_t one_bits[];
extern uint16_t g_ble_con_interval_min;
extern const uint8_t co_null_bdaddr[6];

typedef void (*coex_hook_fn)(uint32_t, uint32_t, uint32_t);
extern struct {
    coex_hook_fn first;
} *volatile bt_rf_coex_hooks_p;

extern const uint8_t *r_sdk_config_get_opts(void);
extern uint32_t r_llm_is_dev_connected(const uint8_t *, uint32_t);
extern void r_llm_cmd_stat_send(uint32_t, uint32_t);
extern void lld_peer_rpa_to_id(uint8_t *, uint8_t *);
extern uint32_t r_co_bdaddr_compare(const uint8_t *, const uint8_t *);
extern uint32_t r_llm_activity_free_get(uint8_t *);
extern uint32_t r_sch_plan_req(void *);
extern uint32_t r_lld_init_start_hack(void *);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern void r_assert_err(uint32_t, const char *, uint32_t);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);

/* Use separate C identifiers so these remain external calls. */
extern void *call_memset(void *, int, size_t) __asm__("memset");
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");

/* The contents of .LC0 are not included in the disassembly. */
#ifndef LLM_INIT_ASSERT_FILE
#define LLM_INIT_ASSERT_FILE "llm_init.c"
#endif

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t get16(const void *p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t get32(const void *p)
{
    return *(const alias_u32 *)p;
}

static inline void put16(void *p, uint32_t x)
{
    *(alias_u16 *)p = (uint16_t)x;
}

static inline void put32(void *p, uint32_t x)
{
    *(alias_u32 *)p = x;
}

static inline uint8_t *activities(const uint8_t *env)
{
    return (uint8_t *)(uintptr_t)get32(env + 8);
}

uint32_t f_hci_le_ext_create_con_cmd_handler(uint8_t *cmd, uint32_t opcode)
{
    _Alignas(4) uint8_t frame[176];
    uint8_t *const act_id = frame + 6;
    uint8_t *const peer_type = frame + 7;
    uint8_t *const peer_addr = frame + 8;
    uint8_t *const init = frame + 16;
    uint8_t *const plans = frame + 80;
    const uint8_t *const params = cmd + 10;
    uint32_t status;
    uint32_t result = 0;
    uint8_t *env;

    *act_id = 0;
    call_memset(plans, 0, 96);

    env = p_llm_env;
    if (env[215] == 1) {
        status = 12;
        goto done;
    }
    env[215] = 2;

    for (;;) {
        const uint8_t *opts = r_sdk_config_get_opts();
        if (*act_id >= opts[13])
            break;
        if (activities(p_llm_env)[68u * *act_id + 64] == 5)
            break;
        ++*act_id;
    }
    {
        const uint8_t *opts = r_sdk_config_get_opts();
        if (*act_id < opts[13]) {
            r_ble_log_internal_x1(0x802e01e1u, ((uint32_t)*act_id << 8) | 12u);
            status = 12;
            goto done;
        }
    }

    if (cmd[0] == 0 && r_llm_is_dev_connected(cmd + 3, cmd[2]) != 0) {
        r_ble_log_internal_x1(0x802e01e2u, ((uint32_t)cmd[0] << 8) | 11u);
        status = 11;
        goto done;
    }

    *peer_type = cmd[2];
    call_memcpy(peer_addr, cmd + 3, 6);
    if (p_llm_env[198] != 0)
        lld_peer_rpa_to_id(peer_addr, peer_type);

    const uint32_t phys = cmd[9];
    if (phys & 0xf8u) {
        r_ble_log_internal_x1(0x802e01e3u, (phys << 8) | 18u);
        goto invalid;
    }
    const unsigned count = (uint8_t)(one_bits[phys] + one_bits[0]);

    for (unsigned i = 0; i < count; ++i) {
        const uint8_t *p = params + 16u * i;
        if ((phys & 2u) && i == (phys & 1u))
            continue;
        const uint32_t window = get16(p + 2);
        const uint32_t interval = get16(p);
        if (interval < window || window <= 3u || interval <= 3u) {
            r_ble_log_internal_x2(0x802e01e4u, (interval << 16) | window,
                                  (i << 8) | 18u);
            goto invalid;
        }
    }

    const uint32_t global_min = g_ble_con_interval_min;
    for (unsigned i = 0; i < count; ++i) {
        const uint8_t *p = params + 16u * i + 4;
        const uint32_t min_interval = get16(p);
        const uint32_t max_interval = get16(p + 2);
        if (max_interval < min_interval)
            goto bad_connection_params;
        const uint32_t min_event = get16(p + 8);
        const uint32_t max_event = get16(p + 10);
        if (max_event < min_event)
            goto bad_connection_params;
        const uint32_t timeout = get16(p + 6);
        if (min_interval < global_min || max_interval > 3200u ||
            (uint16_t)(timeout - 10u) > 3190u)
            goto bad_connection_params;
        const uint32_t latency = get16(p + 4);
        if (latency > 499u ||
            timeout * 10u < ((latency + 1u) * max_interval * 5u + 1u) / 2u)
            goto bad_connection_params;
        continue;

    bad_connection_params:
        r_ble_log_internal_x1(0x802e01e5u, (i << 8) | 18u);
        goto invalid;
    }

    const uint32_t own_type = cmd[1];
    if (*peer_type > 1u || own_type > 3u) {
        r_ble_log_internal_x1(0x802e01e6u,
                              (own_type << 16) | ((uint32_t)*peer_type << 8) | 18u);
        goto invalid;
    }
    if ((own_type & 1u) &&
        r_co_bdaddr_compare(p_llm_env + 18, co_null_bdaddr) != 0) {
        r_ble_log_internal_x1(0x802e01e7u, ((uint32_t)cmd[1] << 8) | 18u);
        goto invalid;
    }

    status = r_llm_activity_free_get(act_id);
    if (status != 0) {
        r_ble_log_internal_x1(0x802e01e8u, ((uint32_t)*act_id << 8) | status);
        goto done;
    }

    for (unsigned i = 0; i < count; ++i) {
        const uint32_t id = *act_id;
        const uint8_t *p = params + 16u * i + 4;
        uint8_t *plan = plans + 32u * i;
        const uint32_t min_interval = get16(p) * 2u;
        const uint32_t max_interval = get16(p + 2) * 2u;
        uint32_t min_duration = get16(p + 8);
        if (min_duration > min_interval)
            min_duration = min_interval;
        if (min_duration < 5u)
            min_duration = 5u;
        uint32_t max_duration = get16(p + 10);
        if (max_duration > max_interval)
            max_duration = max_interval;
        if (max_duration < min_duration)
            max_duration = min_duration;

        put32(plan + 4, max_interval);
        put32(plan, min_interval);
        put32(plan + 8, min_duration);
        put32(plan + 12, max_duration);
        plan[18] = 0;
        plan[19] = 0;
        put16(plan + 16, id);

        if (r_sch_plan_req(plan) != 0) {
            r_ble_log_internal_x1(0x802e01e9u, (i << 8) | 13u);
            status = 59;
            goto done;
        }
    }

    if (get32(activities(p_llm_env) + 68u * *act_id) != 0)
        r_assert_err(0, LLM_INIT_ASSERT_FILE, 501);

    switch (cmd[1]) {
    case 0:
    case 2: {
        env = p_llm_env;
        uint8_t *slot = activities(env) + 68u * *act_id;
        const uint32_t addr_lo = get32(env + 12);
        const uint32_t addr_hi = get16(env + 16);
        put32(slot + 4, addr_lo);
        put16(slot + 8, addr_hi);
        break;
    }
    case 1:
    case 3:
        env = p_llm_env;
        call_memcpy(activities(env) + 68u * *act_id + 4, env + 18, 6);
        break;
    default:
        r_assert_param(cmd[1], 0, LLM_INIT_ASSERT_FILE, 522);
        break;
    }

    uint8_t *slots = activities(p_llm_env);
    put32(slots + 68u * *act_id, (uint32_t)(uintptr_t)cmd);
    const uint32_t assigned_id = *act_id;
    slots[68u * assigned_id + 64] = 5;
    r_ble_log_internal_x1(0x404e01eau, assigned_id | 0x500u);

    call_memcpy(init + 6, peer_addr, 6);
    env = p_llm_env;
    call_memcpy(init + 12, env + 29, 5);

    const uint32_t start_phys = cmd[9];
    init[18] = (uint8_t)start_phys;
    for (unsigned i = 0; i < count; ++i) {
        const uint8_t *p = params + 16u * i;
        const uint8_t *plan = plans + 32u * i;
        uint8_t *out = init + 24 + 12u * i;
        put16(out, get16(p));
        put16(out + 2, get16(p + 2));
        put16(out + 4, get32(plan + 20) >> 1);
        put16(out + 6, get32(plan + 24));
        put16(out + 8, get16(p + 8));
        put16(out + 10, get16(p + 10));
    }

    if ((start_phys & 5u) == 5u) {
        uint8_t *first = init + 24;
        uint8_t *last = first + 12 * ((int)count - 1);
        const uint32_t combined = get16(first + 2) + get16(last + 2);
        if (get16(first) < combined)
            put16(first, combined);
        if (get16(last) < combined)
            put16(last, combined);
    }

    const uint32_t start_id = *act_id;
    init[20] = cmd[1];
    init[19] = (uint8_t)start_id;
    init[21] = *peer_type;
    init[22] = cmd[0];
    const uint8_t *slot = activities(env) + 68u * start_id;
    const uint32_t local_lo = get32(slot + 4);
    const uint32_t local_hi = get16(slot + 8);
    put32(init, local_lo);
    put16(init + 4, local_hi);
    init[17] = 1;
    init[60] = env[198];

    __typeof__(bt_rf_coex_hooks_p) hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL) {
        coex_hook_fn hook = hooks->first;
        if (hook != NULL)
            hook(start_id, 3, 1);
    }

    status = r_lld_init_start_hack(init);
    result = 1;
    if (status != 0) {
        r_ble_log_internal_x1(0x802e01ebu, ((uint32_t)*act_id << 8) | status);
        status = 3;
    }
    goto done;

invalid:
    status = 18;
done:
    r_llm_cmd_stat_send(opcode, status);
    return result;
}

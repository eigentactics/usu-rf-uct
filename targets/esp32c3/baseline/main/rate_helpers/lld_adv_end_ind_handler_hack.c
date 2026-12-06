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

extern const uint8_t sdk_opts_bytes[] __asm__("sdk_cfg_priv_opts");

/* Use non-builtin names so the retail memcpy/memset calls remain calls. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");
extern void *fill_bytes(void *, int, size_t) __asm__("memset");

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

static inline uint16_t rd16(const void *p)
{
    return *(const u16_alias *)p;
}

static inline uint32_t rd32(const void *p)
{
    return *(const u32_alias *)p;
}

static inline void wr16(void *p, uint16_t v)
{
    *(u16_alias *)p = v;
}

static inline void wr32(void *p, uint32_t v)
{
    *(u32_alias *)p = v;
}

static inline uint8_t *activity_table(const uint8_t *env)
{
    return (uint8_t *)(uintptr_t)rd32(env + 8);
}

static inline uint8_t *activity(uint32_t id)
{
    return activity_table(p_llm_env) + 68u * id;
}

typedef void (*call_u32)(uint32_t);
typedef void (*call_u32_u32)(uint32_t, uint32_t);
typedef void (*send_fn)(void *);
typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*assert_param_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t (*lookup_fn)(const void *, uint32_t);
typedef uint32_t (*start_fn)(uint32_t, void *);
typedef uint32_t (*claim_fn)(uint8_t *);
typedef void (*prepare_fn)(uint32_t, void *, void *);
typedef uint8_t *(*config_fn)(void);
typedef uint32_t (*query_fn)(uint32_t);
typedef uint32_t (*timing_fn)(uint32_t, uint16_t *, uint16_t *);
typedef void (*address_fn)(const void *, uint32_t, uint32_t);
typedef void (*peer_fn)(uint32_t, const void *, uint32_t);
typedef void (*coex_state_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*coex_timing_fn)(uint32_t, uint32_t, const void *);

#define IP(offset, type) ((type)r_ip_funcs_p[(offset) / 4])
#define PLF(offset, type) ((type)r_plf_funcs_p[(offset) / 4])

static inline uint8_t *alloc_event(uint32_t length)
{
    return ((alloc_fn)r_modules_funcs_p[200 / 4])(0x1104, 0, 62, length);
}

static inline void send_event(uint8_t *event)
{
    IP(140, send_fn)(event);
}

static void connection_events(uint8_t *msg, const uint8_t *params,
                              const uint8_t *link_id)
{
    uint32_t enhanced = IP(1248, query_fn)(9);
    uint8_t *event;
    uint8_t connected;

    if (enhanced) {
        event = alloc_event(32);
        event[0] = 10;
        connected = msg[53];
        event[1] = connected ? 0 : 60;
        event[4] = 1;
        wr16(event + 2, *link_id);

        if (connected) {
            copy_bytes(event + 6, msg + 21, 6);
            event[5] = msg[55];

            if (params[11] & 2)
                copy_bytes(event + 12, msg + 9, 6);
            else
                fill_bytes(event + 12, 0, 6);

            if (msg[55] & 2)
                copy_bytes(event + 18, msg + 15, 6);
            else
                fill_bytes(event + 18, 0, 6);

            wr16(event + 24, rd16(msg + 30));
            wr16(event + 26, rd16(msg + 32));
            wr16(event + 28, rd16(msg + 34));
            event[30] = msg[42];
        } else {
            event[5] = params[12];
            copy_bytes(event + 6, params + 13, 6);
        }
    } else {
        event = alloc_event(20);
        event[0] = 1;
        connected = msg[53];
        event[1] = connected ? 0 : 60;

        if (connected) {
            uint8_t addr_type;
            event[4] = 1;
            wr16(event + 2, *link_id);
            addr_type = msg[55];
            if (addr_type & 2) {
                event[5] = 1;
                copy_bytes(event + 6, msg + 15, 6);
            } else {
                event[5] = addr_type & 1;
                copy_bytes(event + 6, msg + 21, 6);
            }

            wr16(event + 12, rd16(msg + 30));
            wr16(event + 14, rd16(msg + 32));
            wr16(event + 16, rd16(msg + 34));
            event[18] = msg[42];
        }
    }

    send_event(event);
    if (msg[53]) {
        event = alloc_event(6);
        event[0] = 20;
        wr16(event + 2, *link_id);
        event[4] = msg[54];
        send_event(event);
    }
}

static void restart_advertising(uint32_t id, const uint8_t *params)
{
    _Alignas(4) uint8_t req[40];
    const uint8_t *env;
    const uint8_t *adv;
    uint16_t props;

    fill_bytes(req, 0, sizeof req);
    if (rd16(params + 2) & 12)
        PLF(8, assert_fn)(0, "llm_adv.c", 0xafc);

    props = rd16(params + 2);
    wr16(req + 24, props);
    wr32(req + 12, (uint32_t)params[7] |
                   ((uint32_t)params[8] << 8) |
                   ((uint32_t)params[9] << 16));
    req[29] = params[10];
    req[30] = params[11];
    req[31] = params[12];
    copy_bytes(req + 6, params + 13, 6);
    req[32] = (props & 4) ? 0 : params[19];
    req[33] = params[20];
    req[34] = params[21];
    req[36] = params[21];
    req[35] = params[22];
    req[37] = params[24];
    req[38] = params[25];

    env = p_llm_env;
    adv = activity_table(env) + 68u * id;
    wr32(req, rd32(adv + 4));
    wr16(req + 4, rd16(adv + 8));
    wr16(req + 16, rd16(adv + 40));
    wr16(req + 20, rd16(adv + 42));
    req[28] = 0;
    wr16(req + 18, rd16(adv + 50));
    wr16(req + 22, rd16(adv + 52));
    wr16(req + 26, 0);
    req[39] = env[198];

    if (IP(484, start_fn)(id, req) != 0) {
        PLF(8, assert_fn)(0, "llm_adv.c", 0xb2b);
    } else {
        void **hooks;
        activity(id)[64] = 2;
        hooks = bt_rf_coex_hooks_p;
        if (hooks && hooks[0])
            ((coex_state_fn)hooks[0])(id, (rd16(params + 2) & 16) ? 0 : 2, 1);
    }
}

static void accept_connection(uint32_t id, uint8_t *msg, const uint8_t *params,
                              uint8_t *link_id)
{
    _Alignas(4) uint8_t req[40];
    const uint8_t *peer = msg + 21;
    uint8_t *env;
    uint8_t *table;
    uint8_t *link;
    uint32_t new_id;
    uint32_t state;
    uint32_t peer_index;
    uint32_t slot_callback = 0;
    uint8_t slot_enabled;
    void **hooks;

    wr16(req, rd16(msg + 2));
    wr32(req + 32, 0);
    wr16(req + 2, rd16(msg + 4));
    wr16(req + 4, rd16(msg + 6));
    req[6] = msg[8];
    req[7] = msg[27];
    wr32(req + 8, rd32(msg + 28));
    wr32(req + 12, rd32(msg + 32));
    wr32(req + 16, rd32(msg + 36));
    req[20] = msg[40];
    req[21] = msg[41];
    req[22] = msg[42];
    wr16(req + 24, rd16(msg + 44));
    wr32(req + 28, rd32(msg + 48));
    req[37] = 1;
    req[36] = msg[52];
    req[38] = msg[54];
    req[39] = (uint8_t)(1u ^ ((rd16(params + 2) >> 4) & 1u));

    if (*link_id == 255) {
        PLF(8, assert_fn)(0, "llm_adv.c", 0xbc9);
        return;
    }

    if (activity(*link_id)[64] == 0) {
        uint32_t status = IP(1196, claim_fn)(link_id);
        env = p_llm_env;
        new_id = *link_id;
        table = activity_table(env);
        if (status != 0) {
            PLF(12, assert_param_fn)(id, table[68u * new_id + 64],
                                    "llm_adv.c", 0xb5a);
        } else {
            table[68u * id + 62] = (uint8_t)new_id;
            table[68u * new_id + 64] = 4;
        }
    }

    env = p_llm_env;
    IP(1688, prepare_fn)(*link_id, req, env + 156);
    new_id = *link_id;
    state = activity(new_id)[64];
    if (state != 4)
        PLF(12, assert_param_fn)(new_id, state, "llm_adv.c", 0xb61);

    new_id = *link_id;
    env = p_llm_env;
    link = activity_table(env) + 68u * new_id;
    copy_bytes(link + 4, peer, 6);
    wr32(link + 20, 0);
    link[65] = msg[55];
    link[64] = 9;
    link[40] = 1;
    wr32(link + 16, (uint32_t)rd16(msg + 30) << 1);
    wr32(link + 24, 5);
    wr32(link + 28, 5);
    slot_enabled = env[216] != 0;
    if (slot_enabled)
        slot_callback = (uint32_t)(uintptr_t)r_ip_funcs_p[1504 / 4];
    link[34] = slot_enabled;
    wr32(link + 36, slot_callback);
    wr16(link + 32, (uint16_t)new_id);

    if (PLF(56, config_fn)()[21] == 1) {
        uint32_t handle = link[32];
        uint32_t old = rd32(link + 28);
        uint32_t value = (IP(832, query_fn)(handle) >> 1) / 625u;
        wr32(link + 28, value < old ? old : value);

        old = rd32(link + 24);
        value = (IP(832, query_fn)(handle) >> 1) / 625u;
        wr32(link + 24, value < old ? old : value);
    } else if (PLF(56, config_fn)()[21] == 2) {
        uint16_t first, second;
        if (IP(836, timing_fn)(link[32], &first, &second) == 0) {
            wr32(link + 28, first);
            wr32(link + 24, second);
        }
    }

    if (sdk_opts_bytes[68])
        IP(1788, send_fn)(link + 12);

    IP(648, address_fn)(peer, msg[55], 1);
    peer_index = IP(1224, lookup_fn)(peer, msg[55]);
    if (peer_index <= 11 &&
        (((const uint8_t *)p_llm_env)[10u * peer_index + 45] & 2))
        IP(704, peer_fn)(peer_index, peer, msg[55]);

    IP(116, call_u32)(*link_id);
    activity(id)[64] = 1;

    hooks = bt_rf_coex_hooks_p;
    if (hooks) {
        coex_timing_fn timing;
        if (hooks[0]) {
            ((coex_state_fn)hooks[0])(id, (rd16(params + 2) & 16) ? 0 : 2, 0);
            ((coex_state_fn)bt_rf_coex_hooks_p[0])(*link_id, 7, 1);
        }

        timing = (coex_timing_fn)bt_rf_coex_hooks_p[1];
        if (timing) {
            _Alignas(4) uint8_t data[12];
            const uint8_t *adv = activity(id);
            wr16(data, rd16(msg + 30));
            wr16(data + 2, rd16(msg + 32));
            wr32(data + 4, 0);
            wr32(data + 8, 0);
            wr16(data + 4, (uint16_t)rd32(adv + 28));
            timing(*link_id, 7, data);
        }
    }
}

uint32_t lld_adv_end_ind_handler_hack(uint32_t ignored, void *indication)
{
    uint8_t *msg = indication;
    uint32_t id = msg[0];
    uint8_t connected = msg[53];
    uint8_t *env = p_llm_env;
    uint8_t *adv = activity_table(env) + 68u * id;
    uint8_t link_id = adv[62];
    uint8_t state = adv[64];
    const uint8_t *params = (const uint8_t *)(uintptr_t)rd32(adv);

    (void)ignored;

    if (state == 3) {
        if (env[215] == 1) {
            IP(1208, call_u32_u32)(0x200a, 0);
        } else {
            uint8_t remaining;
            if (env[214] == 0)
                PLF(8, assert_fn)(0, "llm_adv.c", 0xadd);
            env = p_llm_env;
            remaining = (uint8_t)(env[214] - 1);
            env[214] = remaining;
            if (remaining == 0)
                IP(1208, call_u32_u32)(0x2039, 0);
        }
        activity(id)[64] = 1;
    } else if (connected) {
        if (IP(1240, lookup_fn)(msg + 21, msg[55]) == 0) {
            accept_connection(id, msg, params, &link_id);
            connection_events(msg, params, &link_id);
            goto finish;
        }
        restart_advertising(id, params);
    } else if (msg[1] == 60 || msg[1] == 67) {
        adv[64] = 1;
    }

    if (rd16(params + 2) & 1) {
        uint8_t *table = activity_table(p_llm_env);
        adv = table + 68u * id;
        if (adv[64] != 2 || adv[62] != link_id)
            table[68u * link_id + 64] = 0;
    }

    connected = 0;
    if (msg[1] == 60)
        connection_events(msg, params, &link_id);

finish:
    env = p_llm_env;
    if (env[215] == 2 && (connected || msg[1] != 0)) {
        uint8_t *event = alloc_event(8);
        event[0] = 18;
        event[1] = msg[1];
        event[2] = params[0];
        wr16(event + 4, link_id);
        event[6] = msg[56];
        send_event(event);
    }

    adv = activity(id);
    if (adv[64] != 2)
        adv[62] = 255;
    return 0;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly identifies the assertion filename only as .LC0.
 * Define LLM_ADV_ASSERT_FILE to its string from llm_adv.o if assertion
 * calls must report the exact original filename.
 */
#ifndef LLM_ADV_ASSERT_FILE
#define LLM_ADV_ASSERT_FILE "llm_adv.c"
#endif

static const char assert_file[] = LLM_ADV_ASSERT_FILE;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void (*coex_state_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*coex_params_fn)(uint32_t, uint32_t, const void *);

struct coex_hooks {
    coex_state_fn state;
    coex_params_fn params;
};

extern uint8_t *p_llm_env;
extern const struct coex_hooks *bt_rf_coex_hooks_p;
extern uint8_t sdk_cfg_priv_opts[];

extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_ble_log_internal_hex(uint32_t, uint32_t, const void *);
extern void r_llm_cmd_cmp_send(uint32_t, uint32_t);
extern void r_assert_err(uint32_t, const char *, uint32_t);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern uint32_t r_llm_is_dev_connected(const void *, uint32_t);
extern uint32_t r_lld_adv_start_eco(uint32_t, void *);
extern uint32_t r_llm_activity_free_get(uint8_t *);
extern void r_llc_start_eco_hack(uint32_t, void *, void *);
extern void r_llc_con_move_cbk(void);
extern const uint8_t *r_sdk_config_get_opts(void);
extern uint32_t r_lld_con_evt_duration_min_get(uint32_t);
extern uint32_t r_lld_con_evt_sd_evt_time_get(uint32_t, void *, void *);
extern void r_sch_plan_set_hack(void *);
extern void r_lld_res_list_peer_update_hack(const void *, uint32_t, uint32_t);
extern uint32_t r_llm_dev_list_search(const void *, uint32_t);
extern void r_lld_white_list_rem(uint32_t, const void *, uint32_t);
extern void r_hci_ble_conhdl_register(uint32_t);
extern uint32_t r_llm_le_evt_mask_check(uint32_t);
extern uint8_t *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_hci_send_2_host(void *);

/* Keep the explicit library calls instead of allowing builtin expansion. */
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *call_memset(void *, int, size_t) __asm__("memset");

static inline uint16_t get16(const void *p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t get32(const void *p)
{
    return *(const alias_u32 *)p;
}

static inline void put16(void *p, uint16_t v)
{
    *(alias_u16 *)p = v;
}

static inline void put32(void *p, uint32_t v)
{
    *(alias_u32 *)p = v;
}

static inline uint8_t *activity_table(const uint8_t *env)
{
    return (uint8_t *)(uintptr_t)get32(env + 8);
}

static inline uint8_t *activity(const uint8_t *env, uint32_t id)
{
    return activity_table(env) + 68u * id;
}

static inline uint32_t adv_coex_type(const uint8_t *adv)
{
    return (get16(adv + 2) & 16u) ? 0u : 2u;
}

static inline uint8_t *alloc_event(uint32_t size)
{
    return r_ke_msg_alloc(0x1104, 0, 62, size);
}

int lld_adv_end_ind_handler_hack(uint16_t msgid, const void *param,
                                uint16_t dest_id, uint16_t src_id)
{
    const uint8_t *ind = param;
    const uint32_t adv_id = ind[0];
    uint32_t connected = ind[53];
    uint8_t *env = p_llm_env;
    uint8_t *act = activity(env, adv_id);
    uint8_t conn_id = act[62];
    const uint8_t *adv = (const uint8_t *)(uintptr_t)get32(act);
    const uint8_t *peer = ind + 21;
    _Alignas(4) uint8_t work[40];
    _Alignas(4) uint8_t aux[12];
    uint16_t sd_first;

    (void)msgid;
    (void)dest_id;
    (void)src_id;

    r_ble_log_internal_x1(0x406e01b6,
                         adv_id | (connected << 8) |
                         ((uint32_t)conn_id << 16) |
                         ((uint32_t)act[64] << 24));

    env = p_llm_env;
    act = activity(env, adv_id);
    if (act[64] == 3) {
        if (env[215] == 1) {
            r_llm_cmd_cmp_send(0x200a, 0);
        } else {
            if (env[214] == 0)
                r_assert_err(0, assert_file, 0xadd);
            env = p_llm_env;
            uint8_t remaining = (uint8_t)(env[214] - 1u);
            env[214] = remaining;
            if (remaining == 0)
                r_llm_cmd_cmp_send(0x2039, 0);
        }
        activity(p_llm_env, adv_id)[64] = 1;
        r_ble_log_internal_x1(0x404e01b7, adv_id | 0x100u);
        goto cleanup;
    }

    if (!connected) {
        uint8_t status = ind[1];
        if (status == 60 || status == 67) {
            act[64] = 1;
            r_ble_log_internal_x1(0x404e01bf, adv_id | 0x100u);
        }
        goto cleanup;
    }

    if (r_llm_is_dev_connected(peer, ind[55])) {
        call_memset(work, 0, sizeof work);
        r_ble_log_internal_x1(0x606e01b8, ind[55]);
        r_ble_log_internal_hex(0x606e01b9, 6, peer);
        if (get16(adv + 2) & 12u)
            r_assert_err(0, assert_file, 0xafc);

        uint16_t flags = get16(adv + 2);
        put16(work + 24, flags);
        put32(work + 12, (uint32_t)adv[7] |
                        ((uint32_t)adv[8] << 8) |
                        ((uint32_t)adv[9] << 16));
        work[29] = adv[10];
        work[30] = adv[11];
        work[31] = adv[12];
        call_memcpy(work + 6, adv + 13, 6);
        work[32] = (flags & 4u) ? 0 : adv[19];
        work[33] = adv[20];
        work[34] = adv[21];
        work[35] = adv[22];
        work[36] = work[34];
        work[37] = adv[24];
        work[38] = adv[25];

        env = p_llm_env;
        act = activity(env, adv_id);
        put32(work, get32(act + 4));
        put16(work + 4, get16(act + 8));
        put16(work + 16, get16(act + 40));
        put16(work + 20, get16(act + 42));
        put16(work + 18, get16(act + 50));
        put16(work + 22, get16(act + 52));
        work[28] = 0;
        put16(work + 26, 0);
        work[39] = env[198];

        if (r_lld_adv_start_eco(adv_id, work) == 0) {
            activity(p_llm_env, adv_id)[64] = 2;
            const struct coex_hooks *hooks = bt_rf_coex_hooks_p;
            if (hooks && hooks->state)
                hooks->state(adv_id, adv_coex_type(adv), 1);
            r_ble_log_internal_x1(
                0x404e01ba,
                adv_id | ((uint32_t)activity(p_llm_env, adv_id)[64] << 8));
        } else {
            r_assert_err(0, assert_file, 0xb2b);
        }
        goto cleanup;
    }

    put16(work, get16(ind + 2));
    put16(work + 2, get16(ind + 4));
    put16(work + 4, get16(ind + 6));
    work[6] = ind[8];
    work[7] = ind[27];
    put32(work + 8, get32(ind + 28));
    put32(work + 12, get32(ind + 32));
    put32(work + 16, get32(ind + 36));
    work[20] = ind[40];
    work[21] = ind[41];
    work[22] = ind[42];
    put16(work + 24, get16(ind + 44));
    put32(work + 28, get32(ind + 48));
    put32(work + 32, 0);
    work[37] = 1;
    work[36] = ind[52];
    work[38] = ind[54];
    work[39] = (uint8_t)(((get16(adv + 2) >> 4) ^ 1u) & 1u);

    r_ble_log_internal_x1(0x406e01bb, ind[55]);
    r_ble_log_internal_hex(0x406e01bc, 6, peer);

    if (conn_id == 255) {
        r_assert_err(0, assert_file, 0xbc9);
        goto connection_event;
    }

    if (activity(p_llm_env, conn_id)[64] == 0) {
        uint32_t result = r_llm_activity_free_get(&conn_id);
        uint8_t *table = activity_table(p_llm_env);
        uint8_t *slot = table + 68u * conn_id;
        if (result != 0) {
            r_assert_param(adv_id, slot[64], assert_file, 0xb5a);
        } else {
            table[68u * adv_id + 62] = conn_id;
            slot[64] = 4;
            r_ble_log_internal_x1(0x404e01bd, conn_id | 0x400u);
        }
    }

    r_llc_start_eco_hack(conn_id, work, p_llm_env + 156);
    {
        uint8_t state = activity(p_llm_env, conn_id)[64];
        if (state != 4)
            r_assert_param(conn_id, state, assert_file, 0xb61);
    }

    {
        uint32_t id = conn_id;
        uint8_t *slot = activity(p_llm_env, id);
        call_memcpy(slot + 4, peer, 6);
        slot[65] = ind[55];
        slot[64] = 9;
        slot[40] = 1;
        r_ble_log_internal_x1(0x404e01be, id | 0x900u);
    }

    env = p_llm_env;
    {
        uint32_t id = conn_id;
        uint8_t *slot = activity(env, id);
        put32(slot + 16, (uint32_t)get16(ind + 30) << 1);
        put32(slot + 24, 5);
        put32(slot + 28, 5);
        put32(slot + 20, 0);
        uint8_t move_enabled = env[216] != 0;
        put32(slot + 36, move_enabled
                        ? (uint32_t)(uintptr_t)&r_llc_con_move_cbk : 0);
        slot[34] = move_enabled;
        put16(slot + 32, (uint16_t)id);

        if (r_sdk_config_get_opts()[21] == 1) {
            uint32_t handle = slot[32];
            uint32_t old = get32(slot + 28);
            uint32_t duration =
                (r_lld_con_evt_duration_min_get(handle) >> 1) / 625u;
            put32(slot + 28, duration < old ? old : duration);

            old = get32(slot + 24);
            duration = (r_lld_con_evt_duration_min_get(handle) >> 1) / 625u;
            put32(slot + 24, duration < old ? old : duration);
        } else if (r_sdk_config_get_opts()[21] == 2) {
            if (r_lld_con_evt_sd_evt_time_get(slot[32], &sd_first, aux) == 0) {
                put32(slot + 28, sd_first);
                put32(slot + 24, get16(aux));
            }
        }

        if (sdk_cfg_priv_opts[68] != 0)
            r_sch_plan_set_hack(slot + 12);
    }

    r_lld_res_list_peer_update_hack(peer, ind[55], 1);
    {
        uint32_t index = r_llm_dev_list_search(peer, ind[55]);
        if (index <= 11 && (p_llm_env[45 + 10u * index] & 2u))
            r_lld_white_list_rem(index, peer, ind[55]);
    }

    r_hci_ble_conhdl_register(conn_id);
    activity(p_llm_env, adv_id)[64] = 1;
    {
        const struct coex_hooks *hooks = bt_rf_coex_hooks_p;
        if (hooks) {
            if (hooks->state) {
                hooks->state(adv_id, adv_coex_type(adv), 0);
                bt_rf_coex_hooks_p->state(conn_id, 7, 1);
            }
            coex_params_fn fn = bt_rf_coex_hooks_p->params;
            if (fn) {
                put16(aux, get16(ind + 30));
                put16(aux + 2, get16(ind + 32));
                put32(aux + 4, 0);
                put32(aux + 8, 0);
                put16(aux + 4,
                      (uint16_t)get32(activity(p_llm_env, adv_id) + 28));
                fn(conn_id, 7, aux);
            }
        }
    }
    goto connection_event;

cleanup:
    if (get16(adv + 2) & 1u) {
        uint8_t *table = activity_table(p_llm_env);
        act = table + 68u * adv_id;
        if (act[64] != 2 || act[62] != conn_id) {
            table[68u * conn_id + 64] = 0;
            r_ble_log_internal_x1(0x404e01c0,
                                 adv_id | ((uint32_t)act[64] << 8));
        }
    }
    connected = 0;
    if (ind[1] != 60)
        goto finish;

connection_event:
    {
        uint8_t *event;
        if (r_llm_le_evt_mask_check(9)) {
            event = alloc_event(32);
            event[0] = 10;
            uint8_t success = ind[53];
            event[1] = success ? 0 : 60;
            event[4] = 1;
            put16(event + 2, conn_id);
            if (success) {
                call_memcpy(event + 6, peer, 6);
                event[5] = ind[55];
                if (adv[11] & 2u)
                    call_memcpy(event + 12, ind + 9, 6);
                else
                    call_memset(event + 12, 0, 6);
                if (ind[55] & 2u)
                    call_memcpy(event + 18, ind + 15, 6);
                else
                    call_memset(event + 18, 0, 6);
                put16(event + 24, get16(ind + 30));
                put16(event + 26, get16(ind + 32));
                put16(event + 28, get16(ind + 34));
                event[30] = ind[42];
            } else {
                event[5] = adv[12];
                call_memcpy(event + 6, adv + 13, 6);
            }
        } else {
            event = alloc_event(20);
            event[0] = 1;
            uint8_t success = ind[53];
            event[1] = success ? 0 : 60;
            if (success) {
                event[4] = 1;
                put16(event + 2, conn_id);
                uint8_t type = ind[55];
                if (type & 2u) {
                    event[5] = 1;
                    call_memcpy(event + 6, ind + 15, 6);
                } else {
                    event[5] = type & 1u;
                    call_memcpy(event + 6, peer, 6);
                }
                put16(event + 12, get16(ind + 30));
                put16(event + 14, get16(ind + 32));
                put16(event + 16, get16(ind + 34));
                event[18] = ind[42];
            }
        }

        r_hci_send_2_host(event);
        if (ind[53]) {
            event = alloc_event(6);
            event[0] = 20;
            put16(event + 2, conn_id);
            event[4] = ind[54];
            r_hci_send_2_host(event);
        }
    }

finish:
    if (p_llm_env[215] == 2 && (connected || ind[1] != 0)) {
        uint8_t *event = alloc_event(8);
        event[0] = 18;
        event[1] = ind[1];
        event[2] = adv[0];
        put16(event + 4, conn_id);
        event[6] = ind[56];
        r_hci_send_2_host(event);
    }

    act = activity(p_llm_env, adv_id);
    if (act[64] != 2)
        act[62] = 255;
    return 0;
}

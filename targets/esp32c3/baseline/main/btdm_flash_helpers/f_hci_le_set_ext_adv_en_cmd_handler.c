/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The listing does not include the contents of .LC0. For byte-exact
 * assertion diagnostics, define LLM_ADV_ASSERT_FILE to that string literal.
 */
#ifndef LLM_ADV_ASSERT_FILE
#define LLM_ADV_ASSERT_FILE "llm_adv.c"
#endif

static const char assert_file[] = LLM_ADV_ASSERT_FILE;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void (*coex_fn)(uint32_t, uint32_t, uint32_t);

struct coex_hooks {
    coex_fn activity;
};

extern uint8_t *volatile p_llm_env;
extern const struct coex_hooks *volatile bt_rf_coex_hooks_p;
extern const uint8_t sdk_cfg_priv_opts[];
extern const uint8_t co_null_bdaddr[];

extern const uint8_t *r_sdk_config_get_opts(void);
extern uint32_t r_llm_adv_hdl_to_id(uint32_t, uint32_t);
extern uint32_t r_llm_adv_con_len_check(const void *, uint32_t);
extern uint32_t r_llm_is_dev_connected(const void *, uint32_t);
extern uint32_t r_co_bdaddr_compare(const void *, const void *);
extern uint32_t r_llm_activity_free_get(uint8_t *);
extern void r_llm_cmd_cmp_send(uint32_t, uint32_t);

extern uint32_t r_lld_adv_stop(uint32_t);
extern void r_lld_adv_restart(uint32_t, uint32_t, uint32_t);
extern uint32_t r_lld_adv_start_eco(uint32_t, void *);
extern uint32_t r_lld_per_adv_start(uint32_t, void *);
extern void r_lld_adv_sync_info_update(uint32_t, uint32_t, uint32_t);

extern uint32_t r_llm_per_adv_slot_dur(uint32_t, uint32_t);
extern uint32_t r_sch_plan_req(void *);
extern void r_sch_plan_set_hack(void *);

extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern void r_assert_err(uint32_t, const char *, uint32_t);

/* Retain the external memcpy call even when its constant size can be inlined. */
extern void *copy_peer_address(void *, const void *, size_t) __asm__("memcpy");

static inline uint16_t get16(const void *p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t get32(const void *p)
{
    return *(const alias_u32 *)p;
}

static inline void put16(void *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static inline void put32(void *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static inline uint8_t *getptr(const void *p)
{
    return (uint8_t *)(uintptr_t)get32(p);
}

static inline uint8_t *table(uint8_t *env)
{
    return getptr(env + 8);
}

static inline uint8_t *entry(uint8_t *base, uint32_t id)
{
    return base + 68u * id;
}

static inline uint8_t *current_entry(uint32_t id)
{
    return entry(table(p_llm_env), id);
}

static inline uint8_t activity_count(void)
{
    return r_sdk_config_get_opts()[13];
}

static inline void notify_coex(uint32_t id, uint32_t kind, uint32_t enabled)
{
    const struct coex_hooks *hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL) {
        coex_fn fn = hooks->activity;
        if (fn != NULL)
            fn(id, kind, enabled);
    }
}

static inline void mark_stopping(uint32_t id, uint32_t log_code)
{
    uint8_t *env = p_llm_env;
    entry(table(env), id)[64] = 3;
    env[214] = (uint8_t)(env[214] + 1u);
    r_ble_log_internal_x1(log_code, 0x300u | id);
}

static inline void reserve_connection(uint32_t adv_id, uint8_t conn_id)
{
    uint8_t *base = table(p_llm_env);
    entry(base, adv_id)[62] = conn_id;
    entry(base, conn_id)[64] = 4;
}

uint32_t f_hci_le_set_ext_adv_en_cmd_handler(uint8_t *cmd, uint32_t opcode)
{
    uint32_t status;
    uint8_t needed = 0;
    uint8_t *env = p_llm_env;
    _Alignas(4) uint8_t scratch[88];
    uint8_t *const periodic = scratch;
    uint8_t *const plan = scratch + 16;
    uint8_t *const start = scratch + 48;

    if (env[215] == 1) {
        status = 12;
        goto complete;
    }

    env[215] = 2;
    if (cmd[0] == 0) {
        uint32_t pending = env[214];
        if (pending != 0) {
            r_ble_log_internal_x1(0x402e0191u, (pending << 16) | 18u);
            return 2;
        }
    } else if (cmd[0] != 1) {
        goto invalid;
    }

    if (get16(cmd) == 1)
        goto invalid;

    if (cmd[1] == 0) {
        for (uint8_t id = 0; id < activity_count(); ++id) {
            if (current_entry(id)[64] != 2)
                continue;
            if (r_lld_adv_stop(id) != 0)
                continue;
            mark_stopping(id, 0x404e019du);
            notify_coex(id, 2, 0);
        }
        goto finish;
    }

    /* Validate each set and replace its handle with the internal activity ID. */
    for (uint8_t i = 0; ; ++i) {
        uint8_t *slot = cmd + i + 2;
        uint32_t handle = *slot;
        if (handle > 239)
            goto invalid;

        uint32_t id = r_llm_adv_hdl_to_id(handle, 0);
        if (id == 255) {
            r_ble_log_internal_x1(0x802e0192u,
                ((uint32_t)cmd[0] << 24) | ((uint32_t)*slot << 16) |
                ((uint32_t)i << 8) | 66u);
            status = 66;
            goto complete;
        }

        uint8_t *adv = current_entry(id);
        uint32_t adv_fragment = get16(adv + 44);
        uint32_t scan_fragment = get16(adv + 54);
        uint32_t id_log = id << 8;
        if (adv_fragment != 0 || scan_fragment != 0) {
            r_ble_log_internal_x2(0x802e0193u,
                adv_fragment | (scan_fragment << 16), id_log | 18u);
            goto invalid;
        }

        if (cmd[0] == 1) {
            uint8_t *params = getptr(adv);
            uint32_t props = get16(params + 2);

            if ((props & 2u) && (get16(adv + 52) | (props & 16u)) == 0) {
                r_ble_log_internal_x1(0x802e0194u, id_log | 12u);
                status = 12;
                goto complete;
            }

            if ((props & 17u) == 1 &&
                r_llm_adv_con_len_check(params, get16(adv + 42)) != 0) {
                uint32_t detail = get16(params + 2);
                detail |= (uint32_t)get16(current_entry(id) + 42) << 16;
                r_ble_log_internal_x2(0x802e0195u, detail, id_log | 18u);
                goto invalid;
            }

            props = get16(params + 2);
            if (props & 1u) {
                if ((props & 12u) &&
                    r_llm_is_dev_connected(params + 13, params[12]) != 0) {
                    r_ble_log_internal_x1(0x802e0196u,
                        0x000b0000u | get16(params + 2));
                    status = 11;
                    goto complete;
                }

                props = get16(params + 2);
                if (props & 8u) {
                    uint32_t duration = get16(cmd + 12 + 2u * i);
                    if ((uint16_t)(duration - 1u) > 127u) {
                        r_ble_log_internal_x2(0x802e0197u,
                            props | (duration << 16), ((uint32_t)i << 8) | 18u);
                        goto invalid;
                    }
                }
                ++needed;
            }

            if ((params[11] & 1u) &&
                r_co_bdaddr_compare(current_entry(id) + 4, co_null_bdaddr) != 0) {
                r_ble_log_internal_x1(0x802e0198u,
                    ((uint32_t)params[11] << 16) | id_log | 18u);
                goto invalid;
            }
        } else if (!(get16(sdk_cfg_priv_opts + 14) & 2u) && adv[64] != 2) {
            status = 12;
            goto complete;
        }

        *slot = (uint8_t)id;
        if ((uint8_t)(i + 1u) >= cmd[1])
            break;
    }

    if (needed != 0) {
        uint8_t free_count = 0;
        for (uint8_t id = 0; id < activity_count(); ++id) {
            free_count += current_entry(id)[64] == 0;
            if (free_count >= needed)
                break;
        }
        if (free_count < needed) {
            r_ble_log_internal_x1(0x802e0199u,
                ((uint32_t)needed << 16) | ((uint32_t)free_count << 8) | 7u);
            status = 7;
            goto complete;
        }
    }

    for (uint8_t i = 0; i < cmd[1]; ++i) {
        uint32_t enable = cmd[0];
        uint32_t id = cmd[2 + i];
        env = p_llm_env;
        uint8_t *adv = entry(table(env), id);
        uint32_t state = adv[64];

        if (enable == 0) {
            if ((get16(sdk_cfg_priv_opts + 14) & 2u) && state != 2)
                continue;
            if (r_lld_adv_stop(id) != 0)
                continue;

            mark_stopping(id, 0x404e019cu);

            uint8_t scan_id = 0;
            while (scan_id < activity_count()) {
                if (current_entry(scan_id)[64] == 2)
                    break;
                ++scan_id;
            }
            if (scan_id >= activity_count())
                notify_coex(id, 2, 0);
            continue;
        }

        if (state == 2) {
            r_lld_adv_restart(id, get16(cmd + 12 + 2u * i), cmd[32 + i]);

            uint8_t *base = table(p_llm_env);
            adv = entry(base, id);
            uint8_t *params = getptr(adv);
            if (params != NULL && (get16(params + 2) & 1u)) {
                start[0] = adv[62];
                if (start[0] == 255 || entry(base, start[0])[64] == 0) {
                    uint32_t err = r_llm_activity_free_get(start);
                    if (err == 0)
                        reserve_connection(id, start[0]);
                    else
                        r_assert_param(err, 0, assert_file, 1635);
                }
            }
            continue;
        }

        uint8_t *params = getptr(adv);
        uint32_t props = get16(params + 2);
        put16(start + 24, (uint16_t)props);
        put32(start + 12, (uint32_t)params[7] |
                          ((uint32_t)params[8] << 8) |
                          ((uint32_t)params[9] << 16));
        start[29] = params[10];
        start[30] = params[11];
        start[31] = params[12];
        copy_peer_address(start + 6, params + 13, 6);
        start[32] = (props & 4u) ? 0 : params[19];
        start[33] = adv[60];
        start[34] = params[21];
        start[35] = (props & 16u) ? 0 : params[22];
        start[36] = (props & 16u) ? 1 : params[23];
        start[37] = params[24];
        start[38] = params[25];
        put32(start, get32(adv + 4));
        put16(start + 4, get16(adv + 8));
        put16(start + 16, get16(adv + 40));
        put16(start + 20, get16(adv + 42));
        put16(start + 18, get16(adv + 50));
        put16(start + 22, get16(adv + 52));
        put16(start + 26, get16(cmd + 12 + 2u * i));
        start[28] = cmd[32 + i];
        start[39] = env[198];

        status = r_lld_adv_start_eco(id, start);
        if (status != 0) {
            r_assert_param(id, 0, assert_file, 1775);
            goto complete;
        }

        current_entry(id)[64] = 2;
        r_ble_log_internal_x1(0x404e019au, 0x200u | id);

        uint32_t per_id = current_entry(id)[61];
        if ((get16(params + 2) & 19u) == 0 && per_id < activity_count()) {
            uint8_t *base = table(p_llm_env);
            uint8_t *per = entry(base, per_id);
            if (per[64] == 11) {
                uint8_t *per_params = getptr(per);
                params = getptr(entry(base, id));

                put32(plan + 4, (uint32_t)get16(per_params + 4) << 1);
                put32(plan, (uint32_t)get16(per_params + 2) << 1);
                uint32_t duration =
                    r_llm_per_adv_slot_dur(get16(per + 42), params[23]);
                put32(plan + 8, duration);
                put32(plan + 12, duration);
                put16(plan + 18, 0);
                put16(plan + 16, (uint16_t)per_id);

                if (r_sch_plan_req(plan) != 0)
                    goto finish;

                uint8_t secondary_phy = params[23];
                put16(periodic + 2, get16(per_params + 6));
                put16(periodic, (uint16_t)(get32(plan + 20) >> 1));
                put16(periodic + 8, (uint16_t)get32(plan + 24));
                put32(periodic + 4, get32(current_entry(per_id) + 40));
                periodic[12] = secondary_phy;
                periodic[10] = params[11];
                periodic[11] = params[20];

                if (r_lld_per_adv_start(per_id, periodic) == 0) {
                    per = current_entry(per_id);
                    per[64] = 12;
                    r_ble_log_internal_x1(0x404e019bu, 0xc00u | per_id);
                    r_lld_adv_sync_info_update(id, per_id, get16(periodic));

                    put32(per + 20, get32(plan + 24));
                    put32(per + 16, get32(plan + 20));
                    put32(per + 24, get32(plan + 8));
                    uint32_t max_duration = get32(plan + 12);
                    put16(per + 32, (uint16_t)per_id);
                    put32(per + 36, 0);
                    put32(per + 28, max_duration);
                    per[34] = 0;
                    r_sch_plan_set_hack(per + 12);
                    notify_coex(per_id, 4, 1);
                }

                notify_coex(id, 2, 1);
                continue;
            }
        }

        if (get16(params + 2) & 1u) {
            if (r_llm_activity_free_get(plan) == 0)
                reserve_connection(id, plan[0]);
            else
                r_assert_err(0, assert_file, 1763);
        }

        notify_coex(id, 2, 1);
    }

finish:
    if (cmd[0] == 0 && p_llm_env[214] != 0)
        return 0;
    status = 0;
    goto complete;

invalid:
    status = 18;
complete:
    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_llm_env;
extern void *sdk_cfg_priv_opts;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern uint8_t co_null_bdaddr[];

/* Keep the peer-address copy as an external call. */
extern void *adv_copy(void *, const void *, size_t) __asm__("memcpy");

#define IP(offset, type)  ((type)r_ip_funcs_p[(offset) / 4u])
#define PLF(offset, type) ((type)r_plf_funcs_p[(offset) / 4u])

typedef uint32_t (*id_fn)(uint32_t);
typedef uint32_t (*lookup_fn)(uint32_t, uint32_t);
typedef uint32_t (*check_fn)(uint8_t *, uint32_t);
typedef uint32_t (*addr_check_fn)(const uint8_t *, const uint8_t *);
typedef uint32_t (*start_fn)(uint32_t, uint8_t *);
typedef uint32_t (*buffer_fn)(uint8_t *);
typedef void (*buffer_void_fn)(uint8_t *);
typedef void (*three_fn)(uint32_t, uint32_t, uint32_t);
typedef uint8_t *(*config_fn)(void);
typedef void (*complete_fn)(uint32_t, uint32_t);
typedef void (*report4_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*report3_fn)(uint32_t, const char *, uint32_t);

static uint16_t get16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t get32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void put16(uint8_t *p, uint16_t x)
{
    p[0] = (uint8_t)x;
    p[1] = (uint8_t)(x >> 8);
}

static void put32(uint8_t *p, uint32_t x)
{
    p[0] = (uint8_t)x;
    p[1] = (uint8_t)(x >> 8);
    p[2] = (uint8_t)(x >> 16);
    p[3] = (uint8_t)(x >> 24);
}

static uint8_t *load_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)get32(p);
}

static uint8_t *set_table(const uint8_t *env)
{
    return load_ptr(env + 8);
}

static uint8_t *adv_set(uint8_t *table, uint32_t id)
{
    return table + 68u * id;
}

static uint8_t set_limit(void)
{
    return PLF(56, config_fn)()[13];
}

static int relaxed_disable(void)
{
    /* The access is relative to the symbol, not to its stored value. */
    return (get16((const uint8_t *)((uintptr_t)&sdk_cfg_priv_opts + 14u))
            & 2u) != 0;
}

static void coex_notify(uint32_t id, uint32_t kind, uint32_t enabled)
{
    void **hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL) {
        three_fn notify = (three_fn)hooks[0];
        if (notify != NULL)
            notify(id, kind, enabled);
    }
}

static void mark_stopping(uint32_t id)
{
    uint8_t *env = p_llm_env;
    adv_set(set_table(env), id)[64] = 3;
    ++env[214];
}

static void link_aux_set(uint32_t id, uint8_t aux_id)
{
    uint8_t *table = set_table(p_llm_env);
    adv_set(table, id)[62] = aux_id;
    adv_set(table, aux_id)[64] = 4;
}

uint32_t f_hci_le_set_ext_adv_en_cmd_handler(void *message, uint32_t context)
{
    uint8_t *cmd = message;
    uint8_t *env = p_llm_env;
    uint32_t status;
    uint8_t needed = 0;

    /* These three call buffers share the original relative stack layout. */
    _Alignas(8) uint8_t scratch[88];
    uint8_t *period = scratch;
    uint8_t *schedule = scratch + 16;
    uint8_t *start = scratch + 48;

    if (env[215] == 1)
        goto disallowed;
    env[215] = 2;

    if (cmd[0] == 0) {
        if (env[214] != 0)
            return 2;
    } else if (cmd[0] != 1) {
        goto invalid;
    }

    if (get16(cmd) == 1)
        goto invalid;

    if (cmd[1] == 0) {
        for (uint8_t id = 0; id < set_limit(); ++id) {
            if (adv_set(set_table(p_llm_env), id)[64] == 2 &&
                IP(488, id_fn)(id) == 0) {
                mark_stopping(id);
                coex_notify(id, 2, 0);
            }
        }
        goto finish;
    }

    /* Validate each entry and replace the host handle with the internal ID. */
    {
        uint8_t i = 0;
        do {
            uint8_t *entry = cmd + i;
            uint32_t handle = entry[2];
            if (handle > 239)
                goto invalid;

            uint32_t id = IP(1348, lookup_fn)(handle, 0);
            if (id == 255) {
                status = 66;
                goto complete;
            }

            uint8_t *set = adv_set(set_table(p_llm_env), id);
            if (get16(set + 44) != 0 || get16(set + 54) != 0)
                goto invalid;

            if (cmd[0] == 1) {
                uint8_t *params = load_ptr(set);
                uint16_t props = get16(params + 2);

                if ((props & 2u) != 0 &&
                    (get16(set + 52) | (props & 16u)) == 0)
                    goto disallowed;

                if ((props & 17u) == 1 &&
                    IP(1344, check_fn)(params, get16(set + 42)) != 0)
                    goto invalid;

                props = get16(params + 2);
                if ((props & 1u) != 0) {
                    if ((props & 12u) != 0 &&
                        IP(1240, check_fn)(params + 13, params[12]) != 0) {
                        status = 11;
                        goto complete;
                    }
                    if ((get16(params + 2) & 8u) != 0 &&
                        (uint16_t)(get16(cmd + 12 + 2u * i) - 1u) > 127u)
                        goto invalid;
                    ++needed;
                }

                if ((params[11] & 1u) != 0) {
                    set = adv_set(set_table(p_llm_env), id);
                    if (((addr_check_fn)r_modules_funcs_p[0])
                            (set + 4, co_null_bdaddr) != 0)
                        goto invalid;
                }
            } else if (!relaxed_disable() && set[64] != 2) {
                goto disallowed;
            }

            entry[2] = (uint8_t)id;
            ++i;
        } while (i < cmd[1]);
    }

    if (needed != 0) {
        uint8_t free_sets = 0;
        for (uint8_t id = 0; free_sets < needed && id < set_limit(); ++id) {
            if (adv_set(set_table(p_llm_env), id)[64] == 0)
                ++free_sets;
        }
        if (free_sets < needed) {
            status = 7;
            goto complete;
        }
    }

    for (uint8_t i = 0; i < cmd[1]; ++i) {
        uint8_t enable = cmd[0];
        uint8_t *entry = cmd + i;
        uint32_t id = entry[2];
        env = p_llm_env;
        uint8_t *set = adv_set(set_table(env), id);
        uint8_t state = set[64];

        if (enable == 0) {
            if (relaxed_disable() && state != 2)
                continue;
            if (IP(488, id_fn)(id) != 0)
                continue;

            mark_stopping(id);

            uint8_t j = 0;
            while (j < set_limit()) {
                if (adv_set(set_table(p_llm_env), j)[64] == 2)
                    break;
                ++j;
            }
            if (j >= set_limit())
                coex_notify(id, 2, 0);
            continue;
        }

        if (state == 2) {
            IP(468, three_fn)(id, get16(cmd + 12 + 2u * i), entry[32]);

            uint8_t *table = set_table(p_llm_env);
            set = adv_set(table, id);
            uint8_t *params = load_ptr(set);
            if (params != NULL && (get16(params + 2) & 1u) != 0) {
                start[0] = set[62];
                if (start[0] == 255 || adv_set(table, start[0])[64] == 0) {
                    uint32_t result = IP(1196, buffer_fn)(start);
                    if (result == 0)
                        link_aux_set(id, start[0]);
                    else
                        PLF(12, report4_fn)(result, 0, "llm_adv.c", 1635);
                }
            }
            continue;
        }

        uint8_t *params = load_ptr(set);
        uint16_t props = get16(params + 2);
        put16(start + 24, props);
        put32(start + 12, (uint32_t)params[7]
                        | ((uint32_t)params[8] << 8)
                        | ((uint32_t)params[9] << 16));
        start[29] = params[10];
        start[30] = params[11];
        start[31] = params[12];
        adv_copy(start + 6, params + 13, 6);
        start[32] = (props & 4u) != 0 ? 0 : params[19];
        start[33] = set[60];
        start[34] = params[21];
        start[35] = (props & 16u) != 0 ? 0 : params[22];
        start[36] = (props & 16u) != 0 ? 1 : params[23];
        start[37] = params[24];
        start[38] = params[25];
        put32(start, get32(set + 4));
        put16(start + 4, get16(set + 8));
        put16(start + 16, get16(set + 40));
        put16(start + 20, get16(set + 42));
        put16(start + 18, get16(set + 50));
        put16(start + 22, get16(set + 52));
        put16(start + 26, get16(cmd + 12 + 2u * i));
        start[28] = entry[32];
        start[39] = env[198];

        status = IP(484, start_fn)(id, start);
        if (status != 0) {
            PLF(12, report4_fn)(id, 0, "llm_adv.c", 1775);
            goto complete;
        }

        set = adv_set(set_table(p_llm_env), id);
        set[64] = 2;
        uint8_t per_id = set[61];

        if ((get16(params + 2) & 19u) == 0 && per_id < set_limit()) {
            uint8_t *table = set_table(p_llm_env);
            uint8_t *per_set = adv_set(table, per_id);

            if (per_set[64] == 11) {
                uint8_t *per_params = load_ptr(per_set);
                params = load_ptr(adv_set(table, id));
                uint16_t adv_length = get16(per_set + 42);

                put32(schedule + 4, 2u * get16(per_params + 4));
                put32(schedule, 2u * get16(per_params + 2));
                uint32_t slot = IP(1364, lookup_fn)(adv_length, params[23]);
                put16(schedule + 18, 0);
                put32(schedule + 8, slot);
                put32(schedule + 12, slot);
                put16(schedule + 16, per_id);

                if (IP(1784, buffer_fn)(schedule) != 0)
                    goto finish;

                uint8_t phy = params[23];
                put16(period + 2, get16(per_params + 6));
                put16(period, (uint16_t)(get32(schedule + 20) >> 1));
                put16(period + 8, (uint16_t)get32(schedule + 24));
                per_set = adv_set(set_table(p_llm_env), per_id);
                put32(period + 4, get32(per_set + 40));
                uint8_t addr_type = params[11];
                period[12] = phy;
                period[10] = addr_type;
                period[11] = params[20];

                if (IP(776, start_fn)(per_id, period) == 0) {
                    per_set = adv_set(set_table(p_llm_env), per_id);
                    per_set[64] = 12;
                    IP(496, three_fn)(id, per_id, get16(period));

                    put32(per_set + 20, get32(schedule + 24));
                    put32(per_set + 16, get32(schedule + 20));
                    put32(per_set + 24, get32(schedule + 8));
                    uint32_t end_slot = get32(schedule + 12);
                    per_set[34] = 0;
                    put16(per_set + 32, per_id);
                    put32(per_set + 28, end_slot);
                    put32(per_set + 36, 0);
                    IP(1788, buffer_void_fn)(per_set + 12);
                    coex_notify(per_id, 4, 1);
                }

                coex_notify(id, 2, 1);
                continue;
            }
        }

        if ((get16(params + 2) & 1u) != 0) {
            if (IP(1196, buffer_fn)(schedule) == 0)
                link_aux_set(id, schedule[0]);
            else
                PLF(8, report3_fn)(0, "llm_adv.c", 1763);
        }
        coex_notify(id, 2, 1);
    }

finish:
    if (cmd[0] == 0 && ((uint8_t *)p_llm_env)[214] != 0)
        return 0;
    status = 0;
    goto complete;

invalid:
    status = 18;
    goto complete;

disallowed:
    status = 12;

complete:
    IP(1208, complete_fn)(context, status);
    return 0;
}

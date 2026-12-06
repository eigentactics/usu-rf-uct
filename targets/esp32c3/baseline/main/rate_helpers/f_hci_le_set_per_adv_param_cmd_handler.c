/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern uint32_t lld_phy_coded_500k_get(void);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint8_t *alias_byte_ptr __attribute__((__may_alias__));

typedef uint32_t (*lookup_fn)(uint32_t, uint32_t);
typedef uint32_t (*allocate_fn)(uint8_t *);
typedef void (*release_fn)(void *);
typedef void (*complete_fn)(uint32_t, uint32_t);

struct coex_params {
    uint32_t interval_max;
    uint16_t timing;
    uint8_t phy;
    uint8_t reserved0;
    uint32_t reserved1;
};

typedef void (*coex_fn)(uint32_t, uint32_t, struct coex_params *);

static inline uint8_t *activity_table(void)
{
    return *(alias_byte_ptr *)((uint8_t *)p_llm_env + 8);
}

static inline uint8_t *activity_at(uint8_t *table, uint32_t id)
{
    return table + 68u * id;
}

uint32_t f_hci_le_set_per_adv_param_cmd_handler(void *param, uint32_t opcode)
{
    uint8_t *cmd = param;
    uint8_t *env = p_llm_env;
    void **ip = r_ip_funcs_p;
    uint32_t status;
    uint32_t accepted = 0;
    uint8_t periodic_id;

    if (env[215] == 1) {
        status = 12;
        goto complete;
    }

    env[215] = 2;
    uint32_t handle = cmd[0];
    if (handle > 239)
        goto invalid;

    uint32_t adv_id = ((lookup_fn)ip[1348 / 4])(handle, 0);
    if (adv_id == 255) {
        status = 66;
        goto complete;
    }

    uint8_t *table = activity_table();
    periodic_id = activity_at(table, adv_id)[61];
    if (periodic_id == 255) {
        status = ((allocate_fn)r_ip_funcs_p[1196 / 4])(&periodic_id);
        if (status != 0)
            goto complete;

        table = activity_table();
        activity_at(table, adv_id)[61] = periodic_id;
        activity_at(table, periodic_id)[50] = 255;
    } else if (activity_at(table, periodic_id)[64] != 10) {
        status = 12;
        goto complete;
    }

    if (cmd[0] > 239 ||
        *(const alias_u16 *)(cmd + 4) < *(const alias_u16 *)(cmd + 2))
        goto invalid;

    table = activity_table();
    uint8_t *adv_params = *(alias_byte_ptr *)activity_at(table, adv_id);
    if ((*(const alias_u16 *)(adv_params + 2) & 0x33u) != 0)
        goto invalid;

    uint8_t *old_params = *(alias_byte_ptr *)activity_at(table, periodic_id);
    if (old_params != 0) {
        ((release_fn)r_modules_funcs_p[216 / 4])(
            (void *)((uintptr_t)old_params - 12u));
        *(alias_byte_ptr *)activity_at(activity_table(), periodic_id) = 0;
    }

    table = activity_table();
    *(alias_byte_ptr *)activity_at(table, periodic_id) = cmd;
    uint8_t *periodic = activity_at(table, periodic_id);
    periodic[64] = 10;

    if (bt_rf_coex_hooks_p != 0 && bt_rf_coex_hooks_p[1] != 0) {
        uint8_t *periodic_params = *(alias_byte_ptr *)periodic;
        adv_params = *(alias_byte_ptr *)activity_at(table, adv_id);
        struct coex_params info = {
            .interval_max = *(const alias_u16 *)(periodic_params + 4),
            .timing = *(const alias_u16 *)(periodic + 42),
        };

        if (adv_params[23] > 2 && lld_phy_coded_500k_get() != 0)
            info.phy = adv_params[23];
        else
            info.phy = (uint8_t)(adv_params[23] - 1);

        ((coex_fn)bt_rf_coex_hooks_p[1])(periodic_id, 4, &info);
    }

    status = 0;
    accepted = 1;
    goto complete;

invalid:
    status = 18;

complete:
    ((complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return accepted;
}

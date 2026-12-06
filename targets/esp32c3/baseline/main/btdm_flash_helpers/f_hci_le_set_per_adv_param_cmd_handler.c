/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t *p_llm_env;
extern uint8_t *bt_rf_coex_hooks_p;

extern uint8_t r_llm_adv_hdl_to_id(uint8_t handle, uint8_t mode);
extern uint8_t r_llm_activity_free_get(uint8_t *activity_id);
extern void r_ke_msg_free(void *message);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern uint8_t lld_phy_coded_500k_get(void);
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint8_t status);

struct coex_params {
    uint32_t interval;
    uint16_t timing;
    uint8_t phy;
    uint8_t reserved[5];
};

typedef void (*coex_callback)(uint8_t activity_id, uint8_t event,
                              struct coex_params *params);

_Static_assert(sizeof(void *) == 4, "requires ILP32");
_Static_assert(sizeof(coex_callback) == 4, "requires RV32 function pointers");
_Static_assert(sizeof(struct coex_params) == 12, "incorrect coex payload size");
_Static_assert(offsetof(struct coex_params, timing) == 4, "incorrect timing offset");
_Static_assert(offsetof(struct coex_params, phy) == 6, "incorrect PHY offset");

static uint16_t load_u16(const void *address)
{
    uint16_t value;
    memcpy(&value, address, sizeof(value));
    return value;
}

static uint8_t *load_ptr(const void *address)
{
    uint8_t *value;
    memcpy(&value, address, sizeof(value));
    return value;
}

static void store_ptr(void *address, uint8_t *value)
{
    memcpy(address, &value, sizeof(value));
}

static uint8_t *activity_table(void)
{
    return load_ptr(p_llm_env + 8);
}

static uint8_t *activity_entry(uint8_t *table, uint8_t id)
{
    return table + 68u * id;
}

static coex_callback load_callback(const uint8_t *hooks)
{
    coex_callback callback;
    memcpy(&callback, hooks + 4, sizeof(callback));
    return callback;
}

int f_hci_le_set_per_adv_param_cmd_handler(void *param, uint16_t opcode)
{
    uint8_t *cmd = param;
    uint8_t *env = p_llm_env;
    uint8_t status;
    int retained = 0;

    if (env[215] == 1) {
        status = 12;
        goto complete;
    }
    env[215] = 2;

    uint8_t handle = cmd[0];
    if (handle > 239) {
        r_ble_log_internal_x1(0x802e019eu, ((uint32_t)handle << 8) | 18u);
        status = 18;
        goto complete;
    }

    uint8_t adv_id = r_llm_adv_hdl_to_id(handle, 0);
    if (adv_id == 255) {
        r_ble_log_internal_x1(0x802e019fu,
                              0x00ff0042u | ((uint32_t)cmd[0] << 8));
        status = 66;
        goto complete;
    }

    uint8_t *table = activity_table();
    uint8_t per_id = activity_entry(table, adv_id)[61];
    if (per_id == 255) {
        status = r_llm_activity_free_get(&per_id);
        if (status != 0) {
            r_ble_log_internal_x1(0x802e01a0u,
                                  ((uint32_t)per_id << 16) |
                                  ((uint32_t)adv_id << 8) | status);
            goto complete;
        }

        table = activity_table();
        activity_entry(table, adv_id)[61] = per_id;
        activity_entry(table, per_id)[50] = 255;
    } else if (activity_entry(table, per_id)[64] != 10) {
        status = 12;
        goto complete;
    }

    status = 18;
    if (cmd[0] > 239 || load_u16(cmd + 4) < load_u16(cmd + 2))
        goto complete;

    table = activity_table();
    uint8_t *adv_param = load_ptr(activity_entry(table, adv_id));
    if ((load_u16(adv_param + 2) & 0x33u) != 0)
        goto complete;

    uint8_t *old_param = load_ptr(activity_entry(table, per_id));
    if (old_param != NULL) {
        r_ke_msg_free((void *)((uintptr_t)old_param - 12u));
        store_ptr(activity_entry(activity_table(), per_id), NULL);
    }

    uint8_t *per_entry = activity_entry(activity_table(), per_id);
    store_ptr(per_entry, cmd);
    per_entry[64] = 10;
    r_ble_log_internal_x1(0x404e01a1u, 0x0a00u | per_id);

    uint8_t *hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL && load_callback(hooks) != NULL) {
        table = activity_table();
        per_entry = activity_entry(table, per_id);
        uint8_t *per_param = load_ptr(per_entry);
        adv_param = load_ptr(activity_entry(table, adv_id));

        struct coex_params params = {0};
        params.interval = load_u16(per_param + 4);
        params.timing = load_u16(per_entry + 42);
        if (adv_param[23] > 2 && lld_phy_coded_500k_get() != 0)
            params.phy = adv_param[23];
        else
            params.phy = (uint8_t)(adv_param[23] - 1);

        load_callback(bt_rf_coex_hooks_p)(per_id, 4, &params);
    }

    status = 0;
    retained = 1;

complete:
    r_llm_cmd_cmp_send(opcode, status);
    return retained;
}

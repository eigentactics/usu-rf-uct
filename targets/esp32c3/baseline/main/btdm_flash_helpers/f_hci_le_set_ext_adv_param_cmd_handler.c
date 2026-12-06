/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct {
    const uint8_t *params;
    uint8_t reserved04[38];
    uint16_t coex_value42;
    uint8_t reserved44[8];
    uint16_t coex_value52;
    uint8_t reserved54[6];
    uint8_t tx_power;
    uint8_t field61;
    uint8_t field62;
    uint8_t reserved63;
    uint8_t state;
    uint8_t reserved65[3];
} adv_entry_t;

typedef struct {
    uint8_t reserved00[8];
    adv_entry_t *entries;
    uint8_t reserved12[203];
    uint8_t adv_mode;
} llm_env_view_t;

typedef struct {
    uint32_t interval_max;
    uint16_t value42;
    uint16_t value52;
    uint8_t channel_map;
    uint8_t primary_phy;
    uint8_t secondary_phy;
    uint8_t secondary_skip;
} adv_coex_params_t;

typedef uint32_t (*rf_call_t)(uint32_t, uint32_t);
typedef void (*adv_coex_call_t)(uint32_t, uint32_t, adv_coex_params_t *);

typedef struct {
    uint8_t reserved00[20];
    rf_call_t index_to_power;
    rf_call_t power_to_index;
    rf_call_t default_index;
} rf_view_t;

typedef struct {
    uint8_t reserved00[4];
    adv_coex_call_t adv_update;
} coex_hooks_view_t;

_Static_assert(sizeof(void *) == 4, "RV32 ILP32 required");
_Static_assert(sizeof(adv_entry_t) == 68, "advertising entry stride");
_Static_assert(offsetof(adv_entry_t, coex_value42) == 42, "entry layout");
_Static_assert(offsetof(adv_entry_t, coex_value52) == 52, "entry layout");
_Static_assert(offsetof(adv_entry_t, tx_power) == 60, "entry layout");
_Static_assert(offsetof(adv_entry_t, state) == 64, "entry layout");
_Static_assert(offsetof(llm_env_view_t, entries) == 8, "environment layout");
_Static_assert(offsetof(llm_env_view_t, adv_mode) == 215, "environment layout");
_Static_assert(sizeof(adv_coex_params_t) == 12, "coexistence parameter layout");
_Static_assert(offsetof(rf_view_t, index_to_power) == 20, "RF table layout");
_Static_assert(offsetof(rf_view_t, power_to_index) == 24, "RF table layout");
_Static_assert(offsetof(rf_view_t, default_index) == 28, "RF table layout");
_Static_assert(offsetof(coex_hooks_view_t, adv_update) == 4, "hook table layout");

extern llm_env_view_t *p_llm_env;
extern rf_view_t rwip_rf;
extern coex_hooks_view_t *bt_rf_coex_hooks_p;
extern const uint8_t co_null_bdaddr[];

extern uint8_t *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_ke_msg_free(void *);
extern uint32_t r_llm_adv_hdl_to_id(uint32_t, uint32_t);
extern uint32_t r_llm_activity_free_get(uint8_t *);
extern const uint8_t *r_sdk_config_get_opts_ext(void);
extern int r_co_bdaddr_compare(const void *, const void *);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern uint32_t lld_phy_coded_500k_get(void);
extern void r_hci_send_2_host(void *);

/*
 * The listing does not include the bytes at .LC0. Override this literal
 * with those bytes if the assertion path for an invalid address type is used.
 */
#ifndef LLM_ADV_ASSERT_FILE
#define LLM_ADV_ASSERT_FILE "llm_adv.c"
#endif

static uint16_t read_le16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t read_le24(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16);
}

static uint32_t sign_extend_byte(uint32_t value)
{
    return ((value & UINT32_C(0xff)) ^ UINT32_C(0x80)) - UINT32_C(0x80);
}

static volatile adv_entry_t *adv_entry(uint32_t id)
{
    return &p_llm_env->entries[id];
}

uint32_t f_hci_le_set_ext_adv_param_cmd_handler(const uint8_t *params,
                                                uint32_t src_id)
{
    uint8_t *response = r_ke_msg_alloc(0x1101, 0, src_id, 2);
    volatile llm_env_view_t *env = p_llm_env;
    uint32_t status = 12;
    uint32_t retained = 0;
    uint32_t lookup_id;
    uint8_t id;
    uint16_t properties;
    uint32_t interval_min, interval_max;
    const uint8_t *opts;
    const uint8_t *old_params;
    volatile adv_entry_t *entry;
    uint32_t power;
    rf_call_t to_index, to_power;

    if (env->adv_mode == 1)
        goto send;

    env->adv_mode = 2;
    lookup_id = r_llm_adv_hdl_to_id(params[0], 0);
    id = (uint8_t)lookup_id;
    if (lookup_id == 255) {
        status = r_llm_activity_free_get(&id);
        if (status != 0)
            goto send;
        adv_entry(id)->field61 = 255;
    } else {
        uint32_t state = adv_entry(lookup_id)->state;
        if (state != 1) {
            r_ble_log_internal_x1(UINT32_C(0x802e018c),
                                  (state << 16) | (lookup_id << 8) | 12u);
            goto send;
        }
    }

    if (params[0] > 239)
        goto invalid;

    properties = read_le16(params + 2);
    if ((properties & 16u) != 0 &&
        (properties > 29u ||
         ((UINT32_C(0x202d0000) >> properties) & 1u) == 0))
        goto invalid;

    opts = r_sdk_config_get_opts_ext();
    {
        uint8_t option = opts[34];
        properties = read_le16(params + 2);
        if (option == 0 && (properties & 16u) != 0) {
            uint16_t bit = (uint16_t)(properties - 19u);
            if (bit <= 10u && ((UINT32_C(1029) >> bit) & 1u) != 0)
                goto invalid;
        }
    }

    if ((properties & 16u) == 0) {
        unsigned kind = properties & 3u;
        if (kind == 3u || (properties & 8u) != 0 ||
            (kind != 0 && (properties & 32u) != 0))
            goto invalid;
        if ((properties & 1u) != 0 && r_sdk_config_get_opts_ext()[34] == 0)
            goto invalid;
    }

    properties = read_le16(params + 2);
    if ((properties & 16u) != 0 && params[21] != 1)
        goto invalid;

    interval_min = read_le24(params + 4);
    interval_max = read_le24(params + 7);
    if (interval_max < interval_min ||
        (uint8_t)(params[10] - 1) > 6 ||
        params[19] > 3 ||
        interval_min <= 7 || interval_max <= 7 ||
        (params[21] & 253u) != 1)
        goto invalid;
    if ((properties & 16u) == 0 && (uint8_t)(params[23] - 1) > 2)
        goto invalid;
    if ((properties & 4u) != 0 &&
        r_co_bdaddr_compare(params + 13, co_null_bdaddr) != 0)
        goto invalid;
    if (params[24] > 15 || params[25] > 1)
        goto invalid;

    old_params = adv_entry(id)->params;
    if (old_params != NULL) {
        r_ke_msg_free((void *)((uintptr_t)old_params - 12u));
        adv_entry(id)->params = NULL;
    }

    entry = adv_entry(id);
    entry->params = params;
    entry->field62 = 255;
    if (params[11] > 3)
        r_assert_param(params[11], 0, LLM_ADV_ASSERT_FILE, 839);

    adv_entry(id)->state = 1;
    r_ble_log_internal_x1(UINT32_C(0x404e018d), (uint32_t)id | 256u);

    power = params[20];
    if (power == 127) {
        rf_call_t default_index = rwip_rf.default_index;
        to_power = rwip_rf.index_to_power;
        power = default_index(6, 13);
        power = to_power(power, 1);
    }
    to_index = rwip_rf.power_to_index;
    to_power = rwip_rf.index_to_power;
    power = to_index(sign_extend_byte(power), 0);
    power = to_power(power, 1);

    entry = adv_entry(id);
    entry->tx_power = (uint8_t)power;
    response[1] = (uint8_t)power;

    {
        coex_hooks_view_t *hooks = bt_rf_coex_hooks_p;
        if (hooks != NULL && hooks->adv_update != NULL) {
            adv_coex_params_t info;
            info.interval_max = interval_max;
            info.value42 = entry->coex_value42;
            info.value52 = entry->coex_value52;
            info.channel_map = params[10];

            if (params[21] > 2 && lld_phy_coded_500k_get() != 0)
                info.primary_phy = params[21];
            else
                info.primary_phy = (uint8_t)(params[21] - 1);

            if (params[23] > 2 && lld_phy_coded_500k_get() != 0)
                info.secondary_phy = params[23];
            else
                info.secondary_phy = (uint8_t)(params[23] - 1);

            info.secondary_skip = params[22];
            bt_rf_coex_hooks_p->adv_update(id, 2, &info);
        }
    }

    status = 0;
    retained = 1;
    goto send;

invalid:
    status = 18;
send:
    response[0] = (uint8_t)status;
    r_hci_send_2_host(response);
    return retained;
}

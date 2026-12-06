/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern uint8_t rwip_rf[];
extern uint8_t co_null_bdaddr[];
extern uint32_t lld_phy_coded_500k_get(void);

/* Native aligned accesses to firmware objects whose layouts are fixed. */
typedef void *alias_ptr __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

static inline void *load_ptr(const void *p)
{
    return *(const alias_ptr *)p;
}

static inline uint16_t load_u16(const void *p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t load_u24(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16);
}

static inline uint8_t *adv_set(uint32_t index)
{
    uint8_t *base = load_ptr((uint8_t *)p_llm_env + 8);
    return base + 68u * index;
}

static inline uint32_t adv_config_enabled(void)
{
    typedef uint8_t *(*get_config_fn)(void);
    return ((get_config_fn)r_plf_funcs_p[240 / 4])()[34];
}

typedef struct {
    uint32_t interval_max;
    uint16_t field_42;
    uint16_t field_52;
    uint8_t channel_map;
    uint8_t primary_phy;
    uint8_t secondary_phy;
    uint8_t secondary_max_skip;
} adv_coex_params;

uint32_t f_hci_le_set_ext_adv_param_cmd_handler(void *param, uint32_t opcode)
{
    typedef uint8_t *(*alloc_response_fn)(uint32_t, uint32_t, uint32_t,
                                         uint32_t);
    typedef uint32_t (*lookup_fn)(uint32_t, uint32_t);
    typedef uint32_t (*alloc_set_fn)(uint8_t *);
    typedef uint32_t (*addr_cmp_fn)(const void *, const void *);
    typedef void (*free_msg_fn)(void *);
    typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);
    typedef uint32_t (*power_to_index_fn)(int32_t, uint32_t);
    typedef uint32_t (*index_to_power_fn)(uint32_t, uint32_t);
    typedef uint32_t (*default_index_fn)(uint32_t, uint32_t);
    typedef void (*coex_fn)(uint32_t, uint32_t, const adv_coex_params *);
    typedef void (*send_fn)(void *);

    uint8_t *cmd = param;
    uint8_t *response =
        ((alloc_response_fn)r_modules_funcs_p[200 / 4])(0x1101, 0, opcode, 2);
    uint8_t *env = p_llm_env;
    uint8_t index;
    uint32_t status;
    uint32_t consumed = 0;
    uint32_t found;
    uint16_t props;
    uint32_t interval_min, interval_max;
    uint8_t *set;
    void *old_param;
    int32_t power;
    uint32_t power_index;
    index_to_power_fn index_to_power;
    power_to_index_fn power_to_index;

    if (env[215] == 1)
        goto disallowed;
    env[215] = 2;

    found = ((lookup_fn)r_ip_funcs_p[1348 / 4])(cmd[0], 0);
    index = (uint8_t)found;
    if (found == 255) {
        status = ((alloc_set_fn)r_ip_funcs_p[1196 / 4])(&index);
        if (status != 0)
            goto done;
        adv_set(index)[61] = 255;
    } else if (adv_set(found)[64] != 1) {
        goto disallowed;
    }

    if (cmd[0] > 239)
        goto invalid;
    props = load_u16(cmd + 2);
    if ((props & 16u) &&
        (props > 29 || ((0x202d0000u >> props) & 1u) == 0))
        goto invalid;

    uint32_t enabled = adv_config_enabled();
    props = load_u16(cmd + 2);
    if (enabled == 0 && (props & 16u)) {
        uint16_t delta = (uint16_t)(props - 19);
        if (delta <= 10 && ((0x405u >> delta) & 1u))
            goto invalid;
    }

    if (!(props & 16u)) {
        uint32_t kind = props & 3u;
        if (kind == 3 || (props & 8u) || (kind != 0 && (props & 32u)))
            goto invalid;
        if ((props & 1u) && adv_config_enabled() == 0)
            goto invalid;
    }

    props = load_u16(cmd + 2);
    if ((props & 16u) && cmd[21] != 1)
        goto invalid;

    interval_min = load_u24(cmd + 4);
    interval_max = load_u24(cmd + 7);
    if (interval_max < interval_min || (uint8_t)(cmd[10] - 1) > 6 ||
        cmd[19] > 3 || interval_min <= 7 || interval_max <= 7 ||
        (cmd[21] & 0xfdu) != 1)
        goto invalid;
    if (!(props & 16u) && (uint8_t)(cmd[23] - 1) > 2)
        goto invalid;
    if ((props & 4u) &&
        ((addr_cmp_fn)r_modules_funcs_p[0])(cmd + 13, co_null_bdaddr) != 0)
        goto invalid;
    if (cmd[24] > 15 || cmd[25] > 1)
        goto invalid;

    old_param = load_ptr(adv_set(index));
    if (old_param != 0) {
        ((free_msg_fn)r_modules_funcs_p[216 / 4])(
            (void *)((uintptr_t)old_param - 12u));
        *(alias_ptr *)adv_set(index) = 0;
    }

    set = adv_set(index);
    *(alias_ptr *)set = cmd;
    set[62] = 255;

    if (cmd[11] > 3)
        ((assert_fn)r_plf_funcs_p[12 / 4])(cmd[11], 0, "llm_adv.c", 839);

    adv_set(index)[64] = 1;

    power = (int8_t)cmd[20];
    if (power == 127) {
        default_index_fn default_index = (default_index_fn)load_ptr(rwip_rf + 28);
        index_to_power = (index_to_power_fn)load_ptr(rwip_rf + 20);
        power_index = default_index(6, 13);
        power = (int8_t)index_to_power(power_index, 1);
    }

    power_to_index = (power_to_index_fn)load_ptr(rwip_rf + 24);
    index_to_power = (index_to_power_fn)load_ptr(rwip_rf + 20);
    power_index = power_to_index(power, 0);
    power = (int8_t)index_to_power(power_index, 1);
    set = adv_set(index);
    set[60] = (uint8_t)power;
    response[1] = (uint8_t)power;

    if (bt_rf_coex_hooks_p != 0 && bt_rf_coex_hooks_p[1] != 0) {
        adv_coex_params info;
        info.interval_max = interval_max;
        info.field_42 = load_u16(set + 42);
        info.field_52 = load_u16(set + 52);
        info.channel_map = cmd[10];

        if (cmd[21] > 2 && lld_phy_coded_500k_get() != 0)
            info.primary_phy = cmd[21];
        else
            info.primary_phy = (uint8_t)(cmd[21] - 1);

        if (cmd[23] > 2 && lld_phy_coded_500k_get() != 0)
            info.secondary_phy = cmd[23];
        else
            info.secondary_phy = (uint8_t)(cmd[23] - 1);

        info.secondary_max_skip = cmd[22];
        ((coex_fn)bt_rf_coex_hooks_p[1])(index, 2, &info);
    }

    status = 0;
    consumed = 1;
    goto done;

invalid:
    status = 18;
    goto done;

disallowed:
    status = 12;

done:
    response[0] = (uint8_t)status;
    ((send_fn)r_ip_funcs_p[140 / 4])(response);
    return consumed;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t adv_u16_alias __attribute__((__may_alias__));
typedef uint32_t adv_u32_alias __attribute__((__may_alias__));
typedef uint8_t *adv_ptr_alias __attribute__((__may_alias__));

typedef void (*adv_coex_fn)(uint32_t id, uint32_t reserved, uint32_t enabled);
typedef adv_coex_fn adv_coex_alias __attribute__((__may_alias__));

extern uint8_t *volatile p_llm_env;
extern const uint8_t *volatile bt_rf_coex_hooks_p;
extern const uint8_t sdk_cfg_priv_opts[];
extern const uint8_t co_null_bdaddr[];

extern const uint8_t *r_sdk_config_get_opts_ext(void);
extern const uint8_t *r_sdk_config_get_opts(void);
extern uint32_t r_llm_adv_hdl_to_id(uint32_t handle, uint32_t arg);
extern uint32_t r_llm_activity_free_get(uint8_t *id);
extern void r_llm_adv_set_dft_params(uint32_t id);
extern uint32_t r_co_bdaddr_compare(const uint8_t *a, const uint8_t *b);
extern uint32_t r_llm_is_dev_connected(const uint8_t *addr, uint32_t addr_type);
extern uint32_t r_lld_adv_stop(uint32_t id);
extern uint32_t r_lld_adv_start_eco(uint32_t id, const void *params);
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint32_t status);
extern void r_ble_log_internal_x1(uint32_t code, uint32_t arg);

/* Keep the two address-copy sites as external memcpy calls. */
extern void *adv_memcpy(void *dst, const void *src, size_t n) __asm__("memcpy");

_Static_assert(sizeof(void *) == 4, "32-bit pointers required");

static inline uint32_t adv_read8(const uint8_t *p)
{
    return *(const volatile uint8_t *)p;
}

static inline uint32_t adv_read16(const uint8_t *p)
{
    return *(const volatile adv_u16_alias *)p;
}

static inline uint32_t adv_read32(const uint8_t *p)
{
    return *(const volatile adv_u32_alias *)p;
}

static inline uint8_t *adv_read_ptr(const uint8_t *p)
{
    return *(const volatile adv_ptr_alias *)p;
}

static inline void adv_write8(uint8_t *p, uint32_t v)
{
    *(volatile uint8_t *)p = (uint8_t)v;
}

static inline void adv_write16(uint8_t *p, uint32_t v)
{
    *(volatile adv_u16_alias *)p = (uint16_t)v;
}

static inline void adv_write32(uint8_t *p, uint32_t v)
{
    *(volatile adv_u32_alias *)p = v;
}

static inline uint8_t *adv_activity(uint8_t *env, uint32_t id)
{
    return adv_read_ptr(env + 8) + 68u * id;
}

int hci_le_set_adv_en_cmd_handler(const uint8_t *cmd, uint16_t opcode)
{
    uint8_t ids[2]; /* Advertising activity ID, then connection activity ID. */
    _Alignas(4) uint8_t start[40];
    const uint8_t *opts;
    const uint8_t *params;
    const uint8_t *hooks;
    uint8_t *env;
    uint8_t *activity;
    uint32_t status;
    uint32_t enable;
    uint32_t id;
    uint32_t state;
    uint32_t own_addr_type;
    uint32_t value;
    uint32_t coex_enabled;

    if (adv_read8(p_llm_env + 215) == 2) {
        status = 12;
        goto complete;
    }

    opts = r_sdk_config_get_opts_ext();
    if (adv_read8(opts + 37) == 0) {
        status = 12;
        goto complete;
    }

    adv_write8(p_llm_env + 215, 1);
    ids[0] = (uint8_t)r_llm_adv_hdl_to_id(255, 0);
    enable = adv_read8(cmd);

    if (enable == 0) {
        opts = r_sdk_config_get_opts();
        id = ids[0];

        if (id >= adv_read8(opts + 13) ||
            adv_read8(adv_activity(p_llm_env, id) + 64) != 2) {
            status = (adv_read16(sdk_cfg_priv_opts + 14) & 1u) ? 254u : 12u;
            r_ble_log_internal_x1(0x802e0183u, (id << 8) | status);
            goto complete;
        }

        status = r_lld_adv_stop(id);
        id = ids[0];
        activity = adv_activity(p_llm_env, id);
        if (status != 0) {
            state = adv_read8(activity + 64);
            enable = adv_read8(cmd);
            r_ble_log_internal_x1(0x802e0185u,
                                  (state << 24) | (enable << 16) |
                                  (id << 8) | status);
            goto complete;
        }

        adv_write8(activity + 64, 3);
        r_ble_log_internal_x1(0x404e0184u, id | 0x300u);
        coex_enabled = 0;
        goto notify_coex;
    }

    if (enable != 1) {
        status = 18;
        goto complete;
    }

    opts = r_sdk_config_get_opts();
    id = ids[0];
    if (id < adv_read8(opts + 13)) {
        state = adv_read8(adv_activity(p_llm_env, id) + 64);
        if (state != 1) {
            r_ble_log_internal_x1(0x802e0186u,
                                  (state << 16) | (id << 8) | 12u);
            status = 12;
            goto complete;
        }
    } else {
        status = r_llm_activity_free_get(&ids[0]);
        id = ids[0];
        if (status != 0) {
            r_ble_log_internal_x1(0x802e0187u, (id << 8) | status);
            goto complete;
        }
        r_llm_adv_set_dft_params(id);
    }

    id = ids[0];
    env = p_llm_env;
    ids[1] = 0;
    params = adv_read_ptr(adv_activity(env, id));

    if ((adv_read8(params + 11) & 1u) != 0 &&
        r_co_bdaddr_compare(env + 18, co_null_bdaddr) != 0) {
        value = adv_read8(params + 11);
        r_ble_log_internal_x1(0x802e0188u, (value << 8) | 18u);
        status = 18;
        goto complete;
    }

    if ((adv_read16(params + 2) & 1u) != 0) {
        status = r_llm_activity_free_get(&ids[1]);
        if (status != 0) {
            r_ble_log_internal_x1(0x802e0189u,
                                  ((uint32_t)ids[1] << 8) | status);
            goto complete;
        }

        value = adv_read16(params + 2);
        uint32_t peer_addr_type = adv_read8(params + 12);
        if ((value & 12u) != 0 &&
            r_llm_is_dev_connected(params + 13, peer_addr_type) != 0) {
            r_ble_log_internal_x1(0x802e018au,
                                  ((uint32_t)ids[0] << 8) | 11u);
            status = 11;
            goto complete;
        }
    }

    adv_write16(start + 24, adv_read16(params + 2));
    value = adv_read8(params + 9) << 16;
    value |= adv_read8(params + 8) << 8;
    value |= adv_read8(params + 7);
    adv_write32(start + 12, value);
    adv_write8(start + 29, adv_read8(params + 10));
    own_addr_type = adv_read8(params + 11);
    adv_write8(start + 30, own_addr_type);
    adv_write8(start + 31, adv_read8(params + 12));
    adv_memcpy(start + 6, params + 13, 6);

    value = adv_read8(params + 19);
    env = p_llm_env;
    adv_write8(start + 32, value);
    adv_write8(start + 33, adv_read8(params + 20));
    value = adv_read8(params + 21);
    adv_write8(start + 34, value);
    state = adv_read8(params + 22);
    adv_write8(start + 36, value);
    adv_write8(start + 35, state);
    adv_write8(start + 37, adv_read8(params + 24));
    adv_write8(start + 38, adv_read8(params + 25));

    if ((own_addr_type & 1u) != 0) {
        adv_memcpy(start, env + 18, 6);
    } else {
        adv_write32(start, adv_read32(env + 12));
        adv_write16(start + 4, adv_read16(env + 16));
    }

    id = ids[0];
    activity = adv_activity(env, id);
    adv_write16(start + 26, 0);
    adv_write8(start + 28, 0);
    adv_write16(start + 16, adv_read16(activity + 40));
    adv_write16(start + 20, adv_read16(activity + 42));
    value = adv_read16(activity + 50);
    state = adv_read16(activity + 52);
    adv_write16(start + 18, value);
    adv_write16(start + 22, state);
    adv_write8(start + 39, adv_read8(env + 198));

    status = r_lld_adv_start_eco(id, start);
    if (status != 0)
        goto complete;

    id = ids[0];
    adv_write8(adv_activity(p_llm_env, id) + 64, 2);
    r_ble_log_internal_x1(0x404e018bu, id | 0x200u);

    if ((adv_read16(params + 2) & 1u) != 0) {
        env = p_llm_env;
        uint32_t conn_id = ids[1];
        uint8_t *base = adv_read_ptr(env + 8);
        id = ids[0];
        adv_write8(base + 68u * id + 62, conn_id);
        adv_write8(base + 68u * conn_id + 64, 4);
    }

    coex_enabled = 1;

notify_coex:
    hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL) {
        adv_coex_fn hook = *(const volatile adv_coex_alias *)hooks;
        if (hook != NULL)
            hook(ids[0], 0, coex_enabled);
    }

    if (adv_read8(cmd) == 0)
        return 0;
    status = 0;

complete:
    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}

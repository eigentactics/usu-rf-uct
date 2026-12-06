/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t *p_llm_env;
extern const uint8_t *bt_rf_coex_hooks_p;
extern const uint8_t co_null_bdaddr[];
extern const uint8_t adv_evt_type2prop[];

extern const uint8_t *r_sdk_config_get_opts_ext(void);
extern uint8_t r_llm_adv_hdl_to_id(uint8_t handle, uint8_t flag);
extern uint8_t r_llm_activity_free_get(uint8_t *id);
extern void r_llm_adv_set_dft_params(uint8_t id);
extern int r_co_bdaddr_compare(const void *a, const void *b);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint8_t status);

/* Keep the two six-byte copies as external calls. */
extern void *controller_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t mem_u16 __attribute__((__may_alias__));
typedef uint32_t mem_u32 __attribute__((__may_alias__));
typedef uint8_t *mem_byte_ptr __attribute__((__may_alias__));
typedef void (*coex_fn)(uint8_t, uint8_t, void *);
typedef coex_fn mem_coex_fn __attribute__((__may_alias__));

_Static_assert(sizeof(void *) == 4 && sizeof(coex_fn) == 4,
               "This translation unit requires the RV32 ILP32 ABI");

static uint16_t read16(const void *p)
{
    return *(const mem_u16 *)p;
}

static uint32_t read32(const void *p)
{
    return *(const mem_u32 *)p;
}

static void write16(void *p, uint16_t value)
{
    *(mem_u16 *)p = value;
}

static void write32(void *p, uint32_t value)
{
    *(mem_u32 *)p = value;
}

static uint8_t *read_ptr(const void *p)
{
    return *(const mem_byte_ptr *)p;
}

static uint8_t *activity_at(const uint8_t *env, uint8_t id)
{
    return read_ptr(env + 8) + 68u * id;
}

int hci_le_set_adv_param_cmd_handler(const void *command, uint16_t opcode)
{
    const uint8_t *cmd = command;
    uint8_t status = 12;
    uint8_t id;
    uint8_t type;
    uint8_t force_zero_filter;
    uint8_t own_type;
    uint8_t *env;
    uint8_t *activity;
    uint8_t *params;
    const uint8_t *hooks;
    uint16_t interval_max;

    if (p_llm_env[215] == 2)
        goto complete;

    force_zero_filter = r_sdk_config_get_opts_ext()[37];
    if (force_zero_filter == 0)
        goto complete;

    p_llm_env[215] = 1;
    id = r_llm_adv_hdl_to_id(255, 0);

    if (id == 255) {
        status = r_llm_activity_free_get(&id);
        if (status != 0) {
            r_ble_log_internal_x1(0x802e0178u,
                                  ((uint32_t)id << 8) | status);
            goto complete;
        }
        r_llm_adv_set_dft_params(id);
    } else {
        uint8_t state = activity_at(p_llm_env, id)[64];

        if (state != 1) {
            r_ble_log_internal_x1(0x802e0177u,
                                  ((uint32_t)state << 16) |
                                  ((uint32_t)id << 8) | 12u);
            goto complete;
        }
    }

    activity_at(p_llm_env, id)[61] = 255;

    type = cmd[4];
    if (type > 4)
        goto invalid;
    if (type != 1) {
        uint16_t min = read16(cmd);
        uint16_t max = read16(cmd + 2);

        if (max < min || min < 8 || max > 0x4000u)
            goto invalid;
    }

    if ((uint8_t)(cmd[13] - 1) > 6 ||
        cmd[14] > 3 || cmd[5] > 3 || cmd[6] > 1)
        goto invalid;

    {
        uint8_t option = r_sdk_config_get_opts_ext()[34];

        type = cmd[4];
        if (option == 0 && (uint8_t)(type - 2) > 1)
            goto invalid;
    }

    if (type == 1 || type == 4) {
        if (r_co_bdaddr_compare(cmd + 7, co_null_bdaddr) != 0) {
            r_ble_log_internal_x1(0x802e0179u,
                                  ((uint32_t)cmd[4] << 16) |
                                  ((uint32_t)id << 8) | 18u);
            goto invalid;
        }
    } else {
        force_zero_filter = 0;
    }

    env = p_llm_env;
    activity = activity_at(env, id);
    params = read_ptr(activity);
    write16(params + 2, adv_evt_type2prop[cmd[4]]);

    interval_max = read16(cmd + 2);
    params[9] = 0;
    params[8] = (uint8_t)(interval_max >> 8);
    params[7] = (uint8_t)interval_max;

    {
        uint16_t interval_min = read16(cmd);

        params[6] = 0;
        write16(params + 4, interval_min);
    }

    params[10] = cmd[13];
    own_type = cmd[5];
    params[11] = own_type;
    params[12] = cmd[6];
    controller_memcpy(params + 13, cmd + 7, 6);
    params[19] = force_zero_filter ? 0 : cmd[14];

    /* The prior validation limits own_type to 0 through 3. */
    if (own_type == 0 || own_type == 2) {
        write32(activity + 4, read32(env + 12));
        write16(activity + 8, read16(env + 16));
    } else if (own_type == 1 || own_type == 3) {
        controller_memcpy(activity + 4, env + 18, 6);
    }

    activity_at(p_llm_env, id)[64] = 1;
    r_ble_log_internal_x1(0x404e017au, (uint32_t)id | 0x100u);

    hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL) {
        coex_fn notify = *(const mem_coex_fn *)(hooks + 4);

        if (notify != NULL) {
            uint8_t notify_id = id;
            uint32_t info[3];

            params = read_ptr(activity_at(p_llm_env, notify_id));
            info[1] = 0;
            info[2] = 0;
            info[0] = ((uint32_t)params[9] << 16) |
                      ((uint32_t)params[8] << 8) | params[7];
            ((unsigned char *)info)[4] = params[10];
            notify(notify_id, 0, info);
        }
    }

    status = 0;
    goto complete;

invalid:
    status = 18;

complete:
    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *p_llm_env;

extern const uint8_t *r_sdk_config_get_opts(void);
extern uint32_t r_llm_activity_free_get(uint8_t *index);
extern void *r_ke_msg_alloc(uint32_t id, uint32_t dest, uint32_t src,
                            uint32_t length);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t first,
                                 uint32_t second);
extern void r_llm_cmd_cmp_send(uint32_t opcode, uint32_t status);

typedef uint16_t halfword_t __attribute__((__may_alias__));
typedef uint8_t *byte_ptr_t __attribute__((__may_alias__));

static uint8_t load_byte(const void *address)
{
    return *(const volatile uint8_t *)address;
}

static uint16_t load_halfword(const void *address)
{
    return *(const volatile halfword_t *)address;
}

static uint8_t *load_pointer(const void *address)
{
    return *(const volatile byte_ptr_t *)address;
}

static void store_byte(void *address, uint8_t value)
{
    *(volatile uint8_t *)address = value;
}

static void store_halfword(void *address, uint16_t value)
{
    *(volatile halfword_t *)address = value;
}

static void store_pointer(void *address, uint8_t *value)
{
    *(volatile byte_ptr_t *)address = value;
}

static uint8_t *activity_at(uint8_t *table, uint8_t index)
{
    return table + 68u * index;
}

int f_hci_le_set_scan_param_cmd_handler(const void *parameters, uint32_t opcode)
{
    const uint8_t *param = parameters;
    uint8_t *env = load_pointer(&p_llm_env);
    const uint8_t *opts;
    uint8_t index;
    uint8_t i;
    uint8_t state;
    uint32_t status;

    if (load_byte(env + 215) == 2) {
        r_ble_log_internal_x1(0x802e01f0u, 524u);
        status = 12;
        goto complete;
    }

    store_byte(env + 215, 1);

    i = 0;
    for (;;) {
        index = i;
        opts = r_sdk_config_get_opts();
        i = index;
        if (i >= load_byte(opts + 13))
            break;

        env = load_pointer(&p_llm_env);
        state = load_byte(activity_at(load_pointer(env + 8), i) + 64);
        if ((uint8_t)(state - 6) <= 2)
            break;

        i = (uint8_t)(i + 1);
    }

    opts = r_sdk_config_get_opts();
    i = index;
    if (i < load_byte(opts + 13)) {
        env = load_pointer(&p_llm_env);
        state = load_byte(activity_at(load_pointer(env + 8), i) + 64);
        if (state != 6) {
            r_ble_log_internal_x1(0x802e01f1u,
                                  ((uint32_t)state << 16) |
                                  ((uint32_t)i << 8) | 12u);
            status = 12;
            goto complete;
        }
    } else {
        status = r_llm_activity_free_get(&index);
        i = index;
        if (status != 0) {
            r_ble_log_internal_x1(0x802e01f2u, ((uint32_t)i << 8) | status);
            goto complete;
        }

        env = load_pointer(&p_llm_env);
        store_byte(activity_at(load_pointer(env + 8), i) + 64, 6);
        r_ble_log_internal_x1(0x404e01f3u, 0x600u | i);
    }

    {
        uint16_t window = load_halfword(param + 4);
        uint16_t interval = load_halfword(param + 2);
        uint8_t scan_type = load_byte(param);
        uint8_t own_addr_type;
        uint8_t filter_policy;
        uint8_t *activity;
        uint8_t *table;
        uint8_t *message;

        if (interval < window || scan_type > 1 ||
            (uint16_t)(window - 4) > 0x3ffcu ||
            (uint16_t)(interval - 4) > 0x3ffcu) {
            r_ble_log_internal_x2(0x802e01f4u,
                                  ((uint32_t)interval << 16) | window,
                                  ((uint32_t)scan_type << 8) | 18u);
            status = 18;
            goto complete;
        }

        own_addr_type = load_byte(param + 6);
        filter_policy = load_byte(param + 7);
        if ((own_addr_type | filter_policy) > 3) {
            r_ble_log_internal_x1(0x802e01f5u,
                                  ((uint32_t)filter_policy << 16) |
                                  ((uint32_t)own_addr_type << 8) | 18u);
            status = 18;
            goto complete;
        }

        env = load_pointer(&p_llm_env);
        if (load_byte(env + 198) == 0 && filter_policy > 1) {
            r_ble_log_internal_x1(0x802e01f6u,
                                  ((uint32_t)filter_policy << 16) | 18u);
            status = 18;
            goto complete;
        }

        i = index;
        activity = activity_at(load_pointer(env + 8), i);
        if (load_pointer(activity) == 0)
            store_pointer(activity, r_ke_msg_alloc(0, 0, 0, 16));

        env = load_pointer(&p_llm_env);
        table = load_pointer(env + 8);
        message = load_pointer(activity_at(table, index));

        store_byte(message + 2, 1);
        store_byte(message + 4, load_byte(param));
        store_halfword(message + 6, load_halfword(param + 2));
        store_halfword(message + 8, load_halfword(param + 4));
        store_byte(message, load_byte(param + 6));
        i = index;
        store_byte(message + 1, load_byte(param + 7));
        store_byte(activity_at(table, i) + 64, 6);
        r_ble_log_internal_x1(0x404e01f7u, 0x600u | i);
        status = 0;
    }

complete:
    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}

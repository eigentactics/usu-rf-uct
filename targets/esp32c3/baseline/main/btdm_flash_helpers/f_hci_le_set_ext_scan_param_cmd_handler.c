/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t *p_llm_env;

extern const uint8_t *r_sdk_config_get_opts(void);
extern uint32_t r_llm_activity_free_get(uint8_t *activity_index);
extern void r_ke_msg_free(void *message);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_ble_log_internal_x2(uint32_t event, uint32_t value1,
                                  uint32_t value2);
extern void r_llm_cmd_cmp_send(uint32_t opcode, uint32_t status);

enum {
    ACTIVITY_TABLE_OFFSET = 8,
    SCAN_MODE_OFFSET = 215,
    ACTIVITY_STRIDE = 68,
    ACTIVITY_STATE_OFFSET = 64,
    SCAN_CONFIGURED = 6,
    COMMAND_DISALLOWED = 12,
    INVALID_PARAMETERS = 18
};

static uint8_t *activity_table(void)
{
    uint8_t *table;
    memcpy(&table, p_llm_env + ACTIVITY_TABLE_OFFSET, sizeof table);
    return table;
}

static uint8_t *activity_record(uint8_t *table, uint8_t index)
{
    return table + (unsigned)index * ACTIVITY_STRIDE;
}

static uint16_t load_halfword(const uint8_t *address)
{
    uint16_t value;
    memcpy(&value, address, sizeof value);
    return value;
}

int f_hci_le_set_ext_scan_param_cmd_handler(const uint8_t *params,
                                           uint32_t opcode)
{
    uint32_t status;
    int retained = 0;
    uint8_t *env = p_llm_env;
    uint8_t index = 0;

    if (env[SCAN_MODE_OFFSET] == 1) {
        status = COMMAND_DISALLOWED;
        goto complete;
    }
    env[SCAN_MODE_OFFSET] = 2;

    while (index < r_sdk_config_get_opts()[13]) {
        uint8_t state =
            activity_record(activity_table(), index)[ACTIVITY_STATE_OFFSET];
        if ((uint8_t)(state - SCAN_CONFIGURED) <= 2)
            break;
        ++index;
    }

    /* The original checks the activity limit again after the search. */
    if (index < r_sdk_config_get_opts()[13]) {
        uint8_t state =
            activity_record(activity_table(), index)[ACTIVITY_STATE_OFFSET];
        if (state != SCAN_CONFIGURED) {
            status = COMMAND_DISALLOWED;
            r_ble_log_internal_x1(UINT32_C(0x802e0200),
                                   ((uint32_t)state << 16) |
                                   ((uint32_t)index << 8) | status);
            goto complete;
        }
    } else {
        status = r_llm_activity_free_get(&index);
        if (status != 0) {
            r_ble_log_internal_x1(UINT32_C(0x802e0201),
                                   ((uint32_t)index << 8) | status);
            goto complete;
        }
    }

    unsigned phy_count;
    status = INVALID_PARAMETERS;
    switch (params[2]) {
    case 1:
    case 4:
        phy_count = 1;
        break;
    case 5:
        phy_count = 2;
        break;
    default:
        goto complete;
    }

    for (unsigned i = 0; i < phy_count; ++i) {
        const uint8_t *phy = params + 4 + 6 * i;
        uint32_t window = load_halfword(phy + 4);
        uint32_t interval = load_halfword(phy + 2);
        uint32_t type = phy[0];

        if (interval < window || type > 1 || window <= 3 || interval <= 3) {
            r_ble_log_internal_x2(UINT32_C(0x802e0202),
                                   (interval << 16) | window,
                                   (type << 16) | ((uint32_t)i << 8) | status);
            goto complete;
        }
    }

    uint32_t own_address_type = params[0];
    uint32_t filter_policy = params[1];
    if ((own_address_type | filter_policy) > 3) {
        r_ble_log_internal_x1(UINT32_C(0x802e0203),
                               (filter_policy << 16) |
                               (own_address_type << 8) | status);
        goto complete;
    }

    uintptr_t previous;
    memcpy(&previous, activity_record(activity_table(), index),
           sizeof previous);
    if (previous != 0) {
        r_ke_msg_free((void *)(previous - 12u));
        const uintptr_t zero = 0;
        memcpy(activity_record(activity_table(), index), &zero, sizeof zero);
    }

    uint8_t *table = activity_table();
    memcpy(activity_record(table, index), &params, sizeof params);
    uint8_t configured_index = index;
    activity_record(table, configured_index)[ACTIVITY_STATE_OFFSET] =
        SCAN_CONFIGURED;
    r_ble_log_internal_x1(UINT32_C(0x404e0204),
                           UINT32_C(0x600) | configured_index);
    status = 0;
    retained = 1;

complete:
    r_llm_cmd_cmp_send(opcode, status);
    return retained;
}

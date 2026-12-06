/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint8_t *llm_byte_ptr __attribute__((__may_alias__));
typedef uint16_t llm_halfword __attribute__((__may_alias__));

extern llm_byte_ptr volatile p_llm_env;
extern const volatile uint8_t *r_sdk_config_get_opts(void);
extern void r_bt_rma_deregister_rule_cs_idx(uint8_t index);
extern void r_bt_rtp_deregister_rule_cs_idx(uint8_t index);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);

/* Use a separate C identifier so the compiler emits a call to memset. */
extern void *llm_memset(void *, int, size_t) __asm__("memset");

uint8_t r_llm_activity_free_get(uint8_t *activity_id)
{
    volatile uint8_t *out = activity_id;
    uint8_t index = 0;

    for (;;) {
        *out = index;
        if (index >= r_sdk_config_get_opts()[13])
            break;

        index = *out;
        uint8_t *env = p_llm_env;
        llm_byte_ptr volatile *table_slot =
            (llm_byte_ptr volatile *)(env + 8);
        uint8_t *table = *table_slot;
        uint8_t *record = table + 68u * index;

        if (*(const volatile uint8_t *)(record + 64) != 0) {
            index = (uint8_t)(index + 1u);
            continue;
        }

        llm_memset(record + 40, 0, 24);

        /* Reload the index before each halfword store. */
        index = *out;
        table = *table_slot;
        *(volatile llm_halfword *)(table + 68u * index + 48u) = 1650;
        index = *out;
        *(volatile llm_halfword *)(table + 68u * index + 58u) = 1650;
        index = *out;
        *(volatile llm_halfword *)(table + 68u * index + 48u) = 1650;

        index = *out;
        uintptr_t address = (uintptr_t)0x6003132cu + 4u * index;
        *(volatile uint32_t *)address = 0;
        r_bt_rma_deregister_rule_cs_idx(index);
        r_bt_rtp_deregister_rule_cs_idx(index);
        break;
    }

    uint8_t saved_index = *out;
    uint8_t status = saved_index < r_sdk_config_get_opts()[13] ? 0u : 7u;
    uint8_t logged_index = *out;
    r_ble_log_internal_x1(0x404e0175u,
                         ((uint32_t)logged_index << 8) | status);
    return status;
}

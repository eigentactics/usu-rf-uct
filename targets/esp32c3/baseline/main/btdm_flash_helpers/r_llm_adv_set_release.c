/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *volatile p_llm_env;

/* The final log call supplies the outgoing RV32 a0 value. */
extern uint32_t r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_ble_util_buf_adv_tx_free(uint16_t handle);
extern void r_ke_msg_free(void *message);
extern const void *r_sdk_config_get_opts(void);
extern void r_bt_rtp_deregister_rule_cs_idx(uint32_t index);
extern void r_bt_rma_deregister_rule_cs_idx(uint32_t index);

/* Access the firmware layout at the original load and store widths. */
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uintptr_t adv_table(void)
{
    uintptr_t env = (uintptr_t)p_llm_env;
    return *(const volatile alias_u32 *)(env + 8u);
}

static inline uintptr_t adv_record(uint32_t offset)
{
    return adv_table() + offset;
}

static inline uint32_t load_byte(uintptr_t address)
{
    return *(const volatile unsigned char *)address;
}

static void release_tx_word(uintptr_t record, uint32_t offset, uint32_t field)
{
    uint16_t handle = *(const volatile alias_u16 *)(record + field);

    if (handle != 0) {
        r_ble_util_buf_adv_tx_free(handle);
        *(volatile alias_u32 *)(adv_record(offset) + field) = 0;
    }
}

static void release_tx_halfwords(uint32_t offset, uint32_t field)
{
    uint16_t handle =
        *(const volatile alias_u16 *)(adv_record(offset) + field);

    if (handle != 0) {
        r_ble_util_buf_adv_tx_free(handle);
        uintptr_t address = adv_record(offset) + field;
        *(volatile alias_u16 *)address = 0;
        *(volatile alias_u16 *)(address + 2u) = 0;
    }
}

static void release_message(uint32_t offset)
{
    uint32_t payload = *(const volatile alias_u32 *)adv_record(offset);

    if (payload != 0) {
        r_ke_msg_free((void *)(uintptr_t)(payload - 12u));
        *(volatile alias_u32 *)adv_record(offset) = 0;
    }
}

static uint32_t clear_and_deregister(uint32_t offset, uint32_t index)
{
    *(volatile unsigned char *)(adv_record(offset) + 64u) = 0;
    r_bt_rtp_deregister_rule_cs_idx(index);
    r_bt_rma_deregister_rule_cs_idx(index);
    return (load_byte(adv_record(offset) + 64u) << 8) | index;
}

uint32_t r_llm_adv_set_release(uint32_t index)
{
    uint32_t offset = index * 68u;

    (void)r_ble_log_internal_x1(0x404e01c1u, index);

    release_tx_word(adv_record(offset), offset, 40u);
    release_tx_word(adv_record(offset), offset, 44u);
    release_tx_halfwords(offset, 50u);
    release_tx_halfwords(offset, 54u);
    release_message(offset);

    uint32_t linked_before = load_byte(adv_record(offset) + 61u);
    const void *opts = r_sdk_config_get_opts();

    if (linked_before < load_byte((uintptr_t)opts + 13u)) {
        uintptr_t table = adv_table();
        uint32_t linked = load_byte(table + offset + 61u);
        uint32_t linked_offset = linked * 68u;

        release_tx_word(table + linked_offset, linked_offset, 40u);
        release_tx_word(adv_record(linked_offset), linked_offset, 44u);
        release_message(linked_offset);

        uint32_t value = clear_and_deregister(linked_offset, linked);
        (void)r_ble_log_internal_x1(0x404e01c2u, value);
    }

    uint32_t value = clear_and_deregister(offset, index);
    return r_ble_log_internal_x1(0x404e01c3u, value);
}

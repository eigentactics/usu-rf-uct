/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern volatile uint8_t hci_tl_env[];
extern uint32_t r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern const uint8_t *r_sdk_config_get_hl_derived_opts(void);
extern void *r_ke_msg_alloc(uint32_t id, uint32_t dest, uint32_t src,
                            uint32_t size);
extern uint32_t r_ke_msg_send(void *msg);
extern uint32_t r_assert_param(uint32_t value0, uint32_t value1,
                              const void *site, uint32_t line);

/*
 * The listing identifies the assertion operand only as .LC0; it does not
 * include its contents. Export an alias named hci_acl_tx_assert_site for
 * that literal in hci_tl.o when linking this translation unit.
 */
extern const unsigned char hci_acl_tx_assert_site[] __asm__("w59_hci_tl_LC0");

/* The return value represents the raw RV32 a0 register at exit. */
uint32_t r_hci_acl_tx_data_received(uint32_t header, uint32_t length,
                                   uint32_t data)
{
    uint32_t log_result =
        r_ble_log_internal_x1(UINT32_C(0x20270223), (length << 16) | header);

    if (hci_tl_env[23] != 0) {
        hci_tl_env[23] = 0;
        return log_result;
    }

    const uint8_t *opts = r_sdk_config_get_hl_derived_opts();
    uint32_t handle = header & UINT32_C(0x0fff);

    if (handle >= opts[0])
        return r_assert_param(length, header, hci_acl_tx_assert_site, 1911);

    uint32_t dest = (uint16_t)((handle << 8) | UINT32_C(1));
    void *msg = r_ke_msg_alloc(UINT32_C(0x1106), dest, 0, 12);
    volatile uint16_t *fields = msg;

    fields[0] = (uint16_t)header;
    fields[1] = (uint16_t)length;
    fields[2] = length != 0 ? (uint16_t)data : 0;

    return r_ke_msg_send(msg);
}

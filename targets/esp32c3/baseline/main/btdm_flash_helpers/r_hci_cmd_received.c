/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

_Static_assert(sizeof(uintptr_t) == 4, "requires RV32 ILP32");

/*
 * The supplied disassembly does not include the bytes of .LC0.
 * Override this macro if the original assertion string differs.
 */
#ifndef HCI_TL_ASSERT_FILE
#define HCI_TL_ASSERT_FILE "hci_tl.c"
#endif

extern uint8_t hci_tl_env[];
extern uint8_t hci_env[];

extern const uint8_t *r_hci_look_for_cmd_desc(uint32_t opcode);
extern const uint8_t *r_sdk_config_get_hl_derived_opts(void);
extern void r_assert_err(uint32_t value, const char *file, uint32_t line);
extern uintptr_t r_assert_param(uint32_t value, uint32_t opcode,
                                const char *file, uint32_t line);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern uintptr_t r_hci_cmd_reject(const uint8_t *desc, uint32_t opcode,
                                  uint32_t status, const uint8_t *payload);
extern uintptr_t r_llc_hci_disconnected_dis(uint32_t handle, uint32_t reserved,
                                            uint32_t reason);
extern uint32_t r_co_util_unpack(void *out, const uint8_t *in,
                                 uint16_t *out_length, uint16_t in_length,
                                 const void *format);
extern void *r_ke_msg_alloc(uint32_t id, uint32_t dest, uint32_t src,
                            uint32_t length);
extern uintptr_t r_ke_msg_send(void *msg);

typedef uint32_t (*hci_unpack_fn)(void *, const uint8_t *, uint16_t *,
                                  uint16_t);

static uintptr_t hci_unpack_word(const uint8_t *desc)
{
    uintptr_t word;
    memcpy(&word, desc + 4, sizeof word);
    return word;
}

static uint32_t hci_unpack(const uint8_t *desc, uintptr_t word, void *out,
                           const uint8_t *in, uint16_t *out_length,
                           uint16_t in_length)
{
    if ((desc[2] & 0x40u) != 0) {
        hci_unpack_fn callback = (hci_unpack_fn)word;
        return (uint8_t)callback(out, in, out_length, in_length);
    }

    return r_co_util_unpack(out, in, out_length, in_length,
                            (const void *)word);
}

uintptr_t r_hci_cmd_received(uint32_t opcode, uint32_t length,
                             const uint8_t *payload)
{
    const uint8_t *desc = r_hci_look_for_cmd_desc(opcode);
    volatile uint8_t *const credit = &hci_tl_env[21];
    uint32_t dest;
    uint32_t status = 0;
    uint16_t out_length = 0;
    uintptr_t word;
    void *msg;

    if ((*credit & 0x80u) != 0)
        r_assert_err(0, HCI_TL_ASSERT_FILE, 1533);

    if (opcode != 0x0c35u)
        *credit = (uint8_t)(*credit - 1u);

    r_ble_log_internal_x1(0x20270222u,
                          ((uint32_t)*credit << 24) | (length << 16) | opcode);

    if (desc == NULL)
        return r_hci_cmd_reject(NULL, opcode, 1, NULL);

    if ((*credit & 0x80u) != 0)
        return r_hci_cmd_reject(desc, opcode, 7, NULL);

    switch (desc[2] & 0x0fu) {
    case 0:
    case 2:
        dest = 0;
        break;

    case 1:
    case 3:
        if (length > 1u) {
            uint32_t handle = (uint32_t)payload[1] << 8;
            handle |= payload[0];

            if (handle < r_sdk_config_get_hl_derived_opts()[0] &&
                hci_env[24u + handle] != 0) {
                dest = (uint16_t)((handle << 8) | 1u);
                break;
            }
        }

        if (opcode == 0x0406u) {
            uint32_t handle_low = payload[0];
            (void)r_hci_cmd_reject(desc, opcode, 0, payload);
            return r_llc_hci_disconnected_dis(handle_low, 0, payload[2]);
        }

        return r_hci_cmd_reject(desc, opcode, 2, payload);

    case 8:
        dest = 2;
        break;

    case 9:
        dest = 3;
        break;

    default:
        return r_assert_param(desc[2] & 0x0fu, opcode,
                              HCI_TL_ASSERT_FILE, 1681);
    }

    if (length != 0) {
        word = hci_unpack_word(desc);
        if (word == 0) {
            status = 4;
        } else {
            status = hci_unpack(desc, word, NULL, payload, &out_length,
                                (uint16_t)length);
            if (status == 1)
                return r_hci_cmd_reject(desc, opcode, 18, NULL);
        }
    }

    msg = r_ke_msg_alloc(0x1105u, dest, opcode, out_length);

    if (status != 0)
        (void)r_assert_param(status, opcode, HCI_TL_ASSERT_FILE, 1725);

    if (msg == NULL)
        return r_hci_cmd_reject(desc, opcode, 7, NULL);

    if (out_length != 0) {
        word = hci_unpack_word(desc);
        if (word != 0)
            status = hci_unpack(desc, word, msg, payload, &out_length,
                                (uint16_t)length);
    }

    if (status != 0)
        (void)r_assert_param(status, opcode, HCI_TL_ASSERT_FILE, 1749);

    return r_ke_msg_send(msg);
}

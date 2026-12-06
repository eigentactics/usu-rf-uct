/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_tl_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t hci_u16_alias __attribute__((__may_alias__));
typedef uint32_t hci_u32_alias __attribute__((__may_alias__));

typedef uint8_t *(*hci_builder_fn)(uint8_t *);
typedef void (*hci_warning_fn)(uint32_t, const char *, uint32_t);
typedef void (*hci_assert_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t (*hci_transport_fn)(uint32_t, uint8_t *, uint32_t, void *);

static void hci_tx_count_completion(uint32_t line)
{
    volatile uint8_t *const count = hci_tl_env + 21;
    uint8_t next = (uint8_t)(*count + 1u);

    *count = next;
    /* The original compares the incremented byte as a signed value. */
    if (next > 5u && next < 128u)
        ((hci_warning_fn)r_plf_funcs_p[2])(0, "hci_tl.c", line);
}

uint32_t r_hci_tx_start(void)
{
    volatile uint8_t *const env = hci_tl_env;
    uint32_t msg_addr = *(volatile hci_u32_alias *)(env + 0);
    uint8_t *packet = 0;
    uint32_t length = 0;
    uint32_t packet_type = 0;
    unsigned builder_slot;

    if (msg_addr == 0) {
        uint32_t ready = ((uint32_t (*)(void))r_ip_funcs_p[46])();

        if (ready == 0) {
            env[22] = 1;
            return ready;
        }

        msg_addr = *(volatile hci_u32_alias *)(env + 8);
        env[22] = 0;
        if (msg_addr == 0)
            return ready;
    }

    uint8_t *const msg = (uint8_t *)(uintptr_t)msg_addr;
    uint32_t id = *(const volatile hci_u16_alias *)(msg + 4);

    *(volatile hci_u32_alias *)(env + 16) = msg_addr;

    switch (id) {
    case 0x1101: {
        uint16_t opcode = *(const volatile hci_u16_alias *)(msg + 8);
        if (opcode != 0x0c03 && opcode != 0x0c35)
            hci_tx_count_completion(1064);
        builder_slot = 5;
        break;
    }
    case 0x1102:
        hci_tx_count_completion(1079);
        builder_slot = 6;
        break;
    case 0x1103:
        builder_slot = 8;
        break;
    case 0x1104:
        builder_slot = 9;
        break;
    case 0x1106: {
        packet = ((hci_builder_fn)r_ip_funcs_p[4])(msg);
        uint32_t hi = ((const volatile uint8_t *)packet)[3];
        uint32_t lo = ((const volatile uint8_t *)packet)[2];
        length = (uint16_t)(((hi << 8) | lo) + 4u);
        packet_type = 2;
        goto transmit;
    }
    default:
        ((hci_assert_fn)r_plf_funcs_p[3])(id, 0, "hci_tl.c", 1184);
        goto transmit;
    }

    packet = ((hci_builder_fn)r_ip_funcs_p[builder_slot])(msg);
    length = (uint32_t)((const volatile uint8_t *)packet)[1] + 2u;
    packet_type = 4;

transmit: {
        void **plf = r_plf_funcs_p;
        env[20] = 0;
        const volatile uint8_t *config =
            ((const uint8_t *(*)(void))plf[14])();

        if (config[23] == 1) {
            uint8_t *framed = (uint8_t *)((uintptr_t)packet - 1u);
            *(volatile uint8_t *)framed = (uint8_t)packet_type;
            ((void (*)(uint8_t *, uint32_t))r_plf_funcs_p[56])(
                framed, length + 1u);
            return ((uint32_t (*)(uint32_t))r_modules_funcs_p[66])(5);
        }

        void *done = r_ip_funcs_p[25];
        return ((hci_transport_fn)r_modules_funcs_p[34])(
            packet_type, packet, length, done);
    }
}

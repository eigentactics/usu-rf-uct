/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));

/* hci_tl_env: word 10 (byte offset 40) holds the received command buffer. */
extern uint8_t *hci_tl_env[];
extern void r_ke_event_clear(uint8_t event);
extern void r_assert_err(const char *condition, const char *file, int line);
/* .LC0 of hci_tl.o (assert file name), exported by the archive rewrite. */
extern const char hci_tl_file[] __asm__("w59_hci_tl_LC0");
extern void r_hci_cmd_received(uint16_t opcode, uint8_t length,
                               uint8_t *payload);

/* The original tail call passes the notifier's RV32 a0 result through. */
extern uintptr_t r_vhci_notify_host_send_available(void);

uintptr_t r_hci_tl_cmd_pld_rx_evt_handler(void)
{
    uint8_t *packet;
    uint16_t opcode;
    uint8_t length;

    packet = hci_tl_env[40 / sizeof(void *)];
    if (packet == NULL)
        r_assert_err(0, hci_tl_file, 1457);

    r_ke_event_clear(7);

    length = packet[3];
    /* Retail reads the opcode with one (unaligned) halfword load. */
    opcode = *(const alias_u16 *)(const void *)(packet + 1);
    r_hci_cmd_received(opcode, length, packet + 4);

    return r_vhci_notify_host_send_available();
}

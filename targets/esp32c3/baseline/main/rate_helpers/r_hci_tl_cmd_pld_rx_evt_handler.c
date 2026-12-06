/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_tl_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t env_word_t __attribute__((__may_alias__));

typedef uint8_t *(*get_packet_fn)(void);
typedef void (*assert_fn)(int, const char *, int);
typedef void (*clear_event_fn)(uint32_t);
typedef void (*receive_command_fn)(uint16_t, uint8_t, uint8_t *);
typedef uint32_t (*finish_receive_fn)(void);

uint32_t r_hci_tl_cmd_pld_rx_evt_handler(void)
{
    uint8_t *packet = ((get_packet_fn)r_ip_funcs_p[72 / 4])();

    if (*(const env_word_t *)(hci_tl_env + 40) == 0)
        ((assert_fn)r_plf_funcs_p[8 / 4])(0, "hci_tl.c", 1457);

    ((clear_event_fn)r_modules_funcs_p[236 / 4])(7);

    uint8_t length = packet[3];
    uint16_t opcode = (uint16_t)(packet[1] | ((uint16_t)packet[2] << 8));
    ((receive_command_fn)r_ip_funcs_p[44 / 4])(opcode, length, packet + 4);

    return ((finish_receive_fn)r_plf_funcs_p[220 / 4])();
}

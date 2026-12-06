/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef const uint8_t *(*vhci_state_fn)(void *, uint32_t);
typedef int32_t log_level_word __attribute__((__may_alias__));

uint32_t r_vhci_check_packet_allow(void *packet, uint32_t length)
{
    vhci_state_fn get_state = (vhci_state_fn)r_plf_funcs_p[14];
    const uint8_t *state = get_state(packet, length);
    const char *message;

    if (state[12] == 0) {
        message = "VHCI: Controller is not run\n";
    } else if (length <= 260u) {
        return 1u;
    } else {
        message = "VHCI: Packet length not supported\n";
    }

    if (*(const log_level_word *)(const void *)g_bt_plf_log_level > 2)
        ets_printf(message);

    return 0u;
}

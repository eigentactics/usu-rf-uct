/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind these references to the original timer storage and log format.
 * If those symbols are local to proxy_solic.c.o, expose them at link time.
 * The function disassembly does not include the bytes of .LC28.
 */
extern uint32_t solic_timer;

extern uint32_t bt_mesh_timer_remaining_get(uint32_t timer);
extern void bt_mesh_lib_log_debug(const char *format, ...);

uint32_t bt_mesh_proxy_server_get_solic_adv_remaining(void)
{
    uint32_t remaining = bt_mesh_timer_remaining_get(solic_timer);
    bt_mesh_lib_log_debug("ProxyServerGetSolicAdvRemaining, Remaining %ld", remaining);
    return remaining;
}

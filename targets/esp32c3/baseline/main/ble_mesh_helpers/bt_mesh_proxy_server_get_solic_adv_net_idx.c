/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Link against the original storage and format string. If either symbol
 * is local to proxy_solic.c.o, expose it to this translation unit at link
 * time. The disassembly does not include the bytes of .LC27.
 */
extern uint16_t solic_adv_net_idx;
extern void bt_mesh_lib_log_debug(const char *format, ...);

uint16_t bt_mesh_proxy_server_get_solic_adv_net_idx(void)
{
    const volatile uint16_t *const idx = &solic_adv_net_idx;
    const uint16_t before_log = *idx;

    bt_mesh_lib_log_debug("ProxyServerGetSolicAdvNetIdx, NetIdx 0x%04x", (int)before_log);
    return *idx;
}

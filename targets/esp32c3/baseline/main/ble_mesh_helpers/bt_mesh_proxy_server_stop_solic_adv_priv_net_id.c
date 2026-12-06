/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind these references to the original object's data. If the symbols are
 * local, expose them to the linker when integrating this translation unit.
 * The disassembly does not provide the contents of .LC29.
 */
extern volatile uint32_t solic_timer;
extern volatile uint16_t solic_adv_net_idx;

extern void bt_mesh_lib_log_debug(const char *format, ...);
extern uint32_t bt_mesh_timer_cancel(uint32_t timer);

uint32_t bt_mesh_proxy_server_stop_solic_adv_priv_net_id(void)
{
    bt_mesh_lib_log_debug("ProxyServerStopSolicAdvPrivNetID");

    /* The original returns with the timer cancellation's a0 unchanged. */
    uint32_t result = bt_mesh_timer_cancel(solic_timer);
    solic_adv_net_idx = UINT16_MAX;
    return result;
}

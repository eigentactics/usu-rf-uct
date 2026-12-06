/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly does not contain the bytes of .LC0. The replacement
 * must link against the original format string. If .LC0 or
 * solic_adv_net_idx is local to the original object, expose it to this
 * translation unit at link time, renaming the reference below if needed.
 */
extern uint16_t solic_adv_net_idx;

/* Model the RV32 value left in a0, regardless of the logger's source type. */
extern uintptr_t bt_mesh_lib_log_debug(const char *format, ...);

uintptr_t solic_timeout(void)
{
    const int net_idx = solic_adv_net_idx;
    const uintptr_t result = bt_mesh_lib_log_debug("SolicTimeout, NetIdx 0x%04x", net_idx);

    solic_adv_net_idx = UINT16_MAX;
    return result;
}

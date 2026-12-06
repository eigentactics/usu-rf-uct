/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

extern void bt_mesh_lib_log_debug(const char *fmt, ...);
extern const char *bt_hex(const void *buf, size_t len);

bool find_rpr_srv_with_condition_addr(const void *srv, const void *addr)
{
    if (srv == NULL || addr == NULL) {
        return false;
    }

    if (memcmp((const uint8_t *)srv + 84, addr, 6) == 0) {
        bt_mesh_lib_log_debug("FndRprSrvLnk:Adr:%s", bt_hex(addr, 6));
        return true;
    }

    return false;
}

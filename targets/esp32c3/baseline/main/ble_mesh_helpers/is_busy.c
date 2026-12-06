/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

bool is_busy(void *cli_ptr, uint32_t proc)
{
    const uint8_t *cli = (const uint8_t *)cli_ptr;
    uint8_t flags;

    const char *name;
    switch (proc) {
    case 0u: name = "Retrieve Capabilities procedure"; break;
    case 1u: name = "Transfer BLOB procedure"; break;
    case 2u: name = "Send Block sub-procedure"; break;
    case 3u: name = "Send Data sub-procedure"; break;
    case 4u: name = "Determine Block Status procedure"; break;
    case 5u: name = "Determine Transfer Status procedure"; break;
    default: name = "Cancel Transfer procedure"; break;
    }
    bt_mesh_lib_log_info("%s", name);

    if (proc == 0u) {
        if ((cli[79] & 0x01u) != 0u) {
            bt_mesh_lib_log_error("Busy in Retrieve Capabilities procedure");
            return true;
        }
        return false;
    }

    flags = cli[79];
    if (proc > 4u) {
        if ((flags & 0x02u) != 0u) {
            bt_mesh_lib_log_error("Busy in starting Transfer BLOB procedure");
            return true;
        }
        if ((flags & 0x20u) != 0u) {
            bt_mesh_lib_log_error("Busy in Determine Transfer Status procedure");
            return true;
        }
        if ((flags & 0x40u) != 0u) {
            bt_mesh_lib_log_error("Busy in Cancel Transfer procedure");
            return true;
        }
        return false;
    }

    if ((flags & 0x02u) != 0u) {
        bt_mesh_lib_log_error("Busy in starting Transfer BLOB procedure");
        return true;
    }
    if ((flags & 0x04u) != 0u) {
        bt_mesh_lib_log_error("Busy in starting Send Block sub-procedure");
        return true;
    }
    if ((flags & 0x08u) != 0u) {
        bt_mesh_lib_log_error("Busy in Send Data sub-procedure");
        return true;
    }
    if ((flags & 0x10u) != 0u) {
        bt_mesh_lib_log_error("Busy in Determine Block Status sub-procedure");
        return true;
    }
    if ((flags & 0x40u) != 0u) {
        bt_mesh_lib_log_error("Busy in Cancel Transfer procedure");
        return true;
    }
    return false;
}

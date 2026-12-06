/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char *prb_srv;
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly does not include the bytes at .LC22. The link must
 * expose the original format string and prb_srv under these symbols
 * if they are local to prb_srv.c.o.
 */

int bt_mesh_private_beacon_state_set(uint32_t state)
{
    if (state > 1u) {
        bt_mesh_lib_log_error("Invalid private_beacon state 0x%02x", state);
        return -1;
    }

    prb_srv[4] = (unsigned char)state;
    return 0;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly identifies the log string as .LC5 but does not include
 * its bytes. This declaration must bind to that exact string. When linking
 * this translation unit separately, export the string under a link-visible
 * alias and use that alias in place of ".LC5" below.
 */

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);

/*
 * These declarations model the RV32 calling convention at the call sites,
 * not the original C prototypes. Both exits forward the last callee's a0
 * unchanged; the disassembly does not establish whether it is a C result.
 */
extern uintptr_t prb_client_recv(void *model, void *ctx, void *status,
                                 unsigned int len);
extern uintptr_t bt_mesh_lib_log_error(const char *format, ...);

uintptr_t private_beacon_status(void *model, void *ctx, void *buf)
{
    uint8_t status[2] = {0, 0};

    status[0] = bt_mesh_ext_buf_simple_pull_u8(buf);
    if (status[0] > 1u) {
        return bt_mesh_lib_log_error("Invalid private_beacon 0x%02x",
                                     (int)status[0]);
    }

    status[1] = bt_mesh_ext_buf_simple_pull_u8(buf);
    return prb_client_recv(model, ctx, status, 2u);
}

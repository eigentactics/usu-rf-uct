/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/* uintptr_t preserves the RV32 a0 value returned by either final call. */
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uintptr_t prb_client_recv(void *model, void *ctx,
                                 uint8_t *status, size_t len);
extern uintptr_t bt_mesh_lib_log_error(const char *format, ...);

/* The disassembly does not include the literal's bytes. The original
   .LC4 must be made link-visible when linking this replacement. */

uintptr_t private_gatt_proxy_status(void *model, void *ctx, void *buf)
{
    uint8_t status = 0;

    status = bt_mesh_ext_buf_simple_pull_u8(buf);
    if (status > 2U)
        return bt_mesh_lib_log_error("Invalid private_gatt_proxy 0x%02x", (int)status);

    return prb_client_recv(model, ctx, &status, sizeof status);
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly identifies the log format only by its local ELF label,
 * .LC2. The link must provide subnet_bridge_status_log_format as an alias
 * for the original format string. Its bytes cannot be recovered from the
 * supplied disassembly.
 */
extern const char subnet_bridge_status_log_format[];

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);

/* Model the final callees' RV32 a0 values as 32-bit returns. */
extern uint32_t brc_client_recv(void *model, void *ctx, void *status,
                                uint32_t len);
extern uint32_t bt_mesh_lib_log_error(const char *format, ...);

uint32_t subnet_bridge_status(void *model, void *ctx, void *buf)
{
    uint8_t status = bt_mesh_ext_buf_simple_pull_u8(buf);

    if (status > 1u)
        return bt_mesh_lib_log_error("Invalid subnet_bridge 0x%02x",
                                     (int)status);

    return brc_client_recv(model, ctx, &status, 1u);
}

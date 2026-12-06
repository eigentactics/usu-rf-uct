/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint16_t bt_mesh_ext_msg_ctx_get_addr(void *ctx);
extern int bt_mesh_rpr_cli_handle_link_rsp(void *model, uint16_t addr,
                                         uint8_t status, uint8_t state,
                                         uint8_t reason);
extern int rpr_client_recv(void *model, void *ctx, void *data, size_t len);

/*
 * The disassembly does not include the bytes of .LC11. The link must
 * expose the original format string under this name.
 *
 * The log path returns with the logger's a0 unchanged. The int declaration
 * models that RV32 register result, not necessarily the logger's source type.
 */
extern int bt_mesh_lib_log_error(const char *format, ...);

int rpr_link_status(void *model, void *ctx, void *buf)
{
    _Alignas(4) uint8_t response[2] = {0, 0};

    response[0] = bt_mesh_ext_buf_simple_pull_u8(buf);
    uint8_t state = bt_mesh_ext_buf_simple_pull_u8(buf);
    response[1] = state;

    if (state > 4)
        return bt_mesh_lib_log_error("Invalid RP State 0x%02x", (int)state);

    uint16_t addr = bt_mesh_ext_msg_ctx_get_addr(ctx);
    int result = bt_mesh_rpr_cli_handle_link_rsp(model, addr, response[0],
                                                response[1], 0);
    if (result != 0)
        return result;

    return rpr_client_recv(model, ctx, response, sizeof response);
}

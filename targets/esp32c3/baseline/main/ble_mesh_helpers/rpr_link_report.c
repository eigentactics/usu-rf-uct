/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly supplies relocations to .LC10 and .LC11, but not the
 * strings themselves. To preserve the error logs, the final link must
 * provide these symbols with the original NUL-terminated bytes. If the
 * original symbols are object-local, export them or provide link-visible
 * aliases to those bytes.
 */

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint16_t bt_mesh_ext_msg_ctx_get_addr(void *ctx);
extern int bt_mesh_rpr_cli_handle_link_rsp(void *model, uint16_t addr,
                                          uint8_t status, uint8_t state,
                                          int is_report);
extern int rpr_client_recv(void *model, void *ctx, void *report,
                           unsigned int report_len);
extern int bt_mesh_lib_log_error(const char *format, ...);

static uint16_t rpr_buf_len(const void *buf)
{
    const unsigned char *p = buf;
    return (uint16_t)((unsigned int)p[4] | ((unsigned int)p[5] << 8));
}

int rpr_link_report(void *model, void *ctx, void *buf)
{
    uint16_t len = rpr_buf_len(buf);
    _Alignas(4) uint8_t report[4] = {0};
    uint16_t addr;
    int result;

    if (len != 2 && len != 3)
        return bt_mesh_lib_log_error("Invalid Link Report (len %d)", (int)len);

    report[0] = bt_mesh_ext_buf_simple_pull_u8(buf);
    report[1] = bt_mesh_ext_buf_simple_pull_u8(buf);

    if (report[1] > 4)
        return bt_mesh_lib_log_error("Invalid RP State 0x%02x", (int)report[1]);

    if (rpr_buf_len(buf) != 0) {
        report[2] = 1;
        report[3] = bt_mesh_ext_buf_simple_pull_u8(buf);
    }

    addr = bt_mesh_ext_msg_ctx_get_addr(ctx);
    result = bt_mesh_rpr_cli_handle_link_rsp(model, addr, report[0],
                                            report[1], 1);
    if (result != 0)
        return result;

    return rpr_client_recv(model, ctx, report, sizeof report);
}

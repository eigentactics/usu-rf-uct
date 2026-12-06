/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * Supply these five NUL-terminated arrays with the exact bytes referenced
 * by .LC0 through .LC4 in rpr_cli.c.o. The disassembly shows the relocations
 * but not the string contents, so those bytes cannot be recovered from it.
 */

extern uint16_t bt_mesh_ext_msg_ctx_get_addr(void *ctx);
extern void *bt_mesh_rpr_cli_find_link(void *model, uint16_t addr);
extern void *bt_mesh_ext_prov_link_get_pb_remote_data(void *link);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern int bt_mesh_ext_prov_pdu_check(uint8_t type, uint16_t len, int mode);
extern const void *bt_mesh_ext_funcs_get(void);

/* The error and warning paths forward the logger's a0 unchanged. */
extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern int bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

typedef int (*rpr_receive_fn)(void *link, uint8_t type, void *buf);

_Static_assert(sizeof(rpr_receive_fn) == 4, "requires RV32 function pointers");

static uint16_t rpr_buf_len(const void *buf)
{
    uint16_t len;
    memcpy(&len, (const unsigned char *)buf + 4, sizeof len);
    return len;
}

int rpr_pdu_report(void *model, void *ctx, void *buf)
{
    uint16_t addr = bt_mesh_ext_msg_ctx_get_addr(ctx);
    void *link = bt_mesh_rpr_cli_find_link(model, addr);
    if (link == NULL) {
        addr = bt_mesh_ext_msg_ctx_get_addr(ctx);
        return bt_mesh_lib_log_error("No PB-Remote Link exists, dst 0x%04x", (int)addr);
    }

    unsigned char *remote = bt_mesh_ext_prov_link_get_pb_remote_data(link);
    if (remote == NULL)
        return bt_mesh_lib_log_error("No PB-Remote client data provided");

    int number = bt_mesh_ext_buf_simple_pull_u8(buf);
    int expected = (int)remote[13] + 1;
    if (number != expected)
        return bt_mesh_lib_log_warn("Mismatch InboundPDUNumber %d, expected %d", number, expected);

    uint8_t type = bt_mesh_ext_buf_simple_pull_u8(buf);
    if (!bt_mesh_ext_prov_pdu_check(type, rpr_buf_len(buf), 0))
        return bt_mesh_lib_log_error("Invalid RP PDU Report, type 0x%02x, len %d",
                                     (int)type, (int)rpr_buf_len(buf));

    addr = bt_mesh_ext_msg_ctx_get_addr(ctx);
    bt_mesh_lib_log_info("Recv RP PDU Report from 0x%04x, InboundPDUNumber %d, type 0x%02x", (int)addr, number, (int)type);

    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    rpr_receive_fn receive;
    memcpy(&receive, funcs + 576, sizeof receive);

    int result = receive(link, type, buf);
    if (result == 0)
        remote[13] = (unsigned char)(remote[13] + 1);

    return result;
}

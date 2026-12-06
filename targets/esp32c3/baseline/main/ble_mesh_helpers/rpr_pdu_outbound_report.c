/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * The listing gives the relocations to these six format strings, but not
 * their bytes. To preserve the logging calls exactly, supply definitions
 * containing the original NUL-terminated strings from rpr_cli.c.o.
 */
static const char rpr_pdu_outbound_report_lc7[] = "Too small Outbound PDU Number %d, expected %d"; /* .LC7 */
static const char rpr_pdu_outbound_report_lc8[] = "Too large Outbound PDU Number %d, expected %d"; /* .LC8 */

/*
 * ABI-level declarations for RV32 ILP32. The listing does not establish
 * the source-level return type. uintptr_t preserves the word left in a0
 * on each exit, including exits through a logger or an indirect call.
 */
extern uint16_t bt_mesh_ext_msg_ctx_get_addr(void *ctx);
extern void *bt_mesh_rpr_cli_find_link(void *model, uint16_t addr);
extern void *bt_mesh_ext_prov_link_get_pb_remote_data(void *link);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern int bt_mesh_ext_prov_link_get_pub_key_type(void *link);
extern const void *bt_mesh_ext_funcs_get(void);

extern uintptr_t bt_mesh_lib_log_error(const char *format, ...);
extern uintptr_t bt_mesh_lib_log_warn(const char *format, ...);
extern uintptr_t bt_mesh_lib_log_info(const char *format, ...);

typedef uintptr_t (*report_callback_568)(void *link, int arg);
typedef uintptr_t (*report_callback_572)(void *link);

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4,
               "This implementation requires ILP32");
_Static_assert(sizeof(report_callback_568) == 4 &&
               sizeof(report_callback_572) == 4,
               "This implementation requires 32-bit function pointers");

uintptr_t rpr_pdu_outbound_report(void *model, void *ctx, void *buf)
{
    uint16_t addr = bt_mesh_ext_msg_ctx_get_addr(ctx);
    void *link = bt_mesh_rpr_cli_find_link(model, addr);

    if (link == NULL) {
        addr = bt_mesh_ext_msg_ctx_get_addr(ctx);
        return bt_mesh_lib_log_error("No PB-Remote Link exists, dst 0x%04x", (int)addr);
    }

    const unsigned char *remote =
        bt_mesh_ext_prov_link_get_pb_remote_data(link);
    if (remote == NULL) {
        return bt_mesh_lib_log_error("No PB-Remote client data provided");
    }

    unsigned int received = bt_mesh_ext_buf_simple_pull_u8(buf);
    addr = bt_mesh_ext_msg_ctx_get_addr(ctx);
    (void)bt_mesh_lib_log_info("Recv RP Outbound Report from 0x%04x, OutboundPDUNumber %d",
                              (int)addr, (int)received);

    unsigned int expected = remote[12];
    if (received != expected) {
        const char *format = received < expected
            ? rpr_pdu_outbound_report_lc7
            : rpr_pdu_outbound_report_lc8;
        return bt_mesh_lib_log_warn(format, (int)received, (int)expected);
    }

    uintptr_t result = bt_mesh_lib_log_info("RprCliSendType:%d",
                                            (int)remote[14]);
    unsigned int type = remote[14];

    if (type == 2) {
        const unsigned char *funcs = bt_mesh_ext_funcs_get();
        report_callback_568 callback;
        memcpy(&callback, funcs + 568, sizeof callback);
        return callback(link, 3);
    }

    if (type == 3) {
        int key_type = bt_mesh_ext_prov_link_get_pub_key_type(link);
        if (key_type == 1) {
            const unsigned char *funcs = bt_mesh_ext_funcs_get();
            report_callback_572 callback;
            memcpy(&callback, funcs + 572, sizeof callback);
            return callback(link);
        }
        return (uintptr_t)key_type;
    }

    return result;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct bt_mesh_model;
struct bt_mesh_msg_ctx;
struct net_buf_simple;

/*
 * The disassembly identifies .LC0 but does not include its bytes.
 * Define SAR_RECEIVER_STATUS_LC0 as the exact string literal, or link
 * sar_receiver_status_lc0 containing the original NUL-terminated bytes.
 */
#ifndef SAR_RECEIVER_STATUS_LC0
extern const char sar_receiver_status_lc0[];
#define SAR_RECEIVER_STATUS_LC0 sar_receiver_status_lc0
#endif

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct net_buf_simple *buf);

/*
 * The original returns with a0 unchanged after either final call.
 * These declarations model that RV32 register result; the disassembly
 * does not establish whether the original C interfaces were void.
 */
extern int bt_mesh_lib_log_error(const char *format, ...);
extern int sar_client_recv(struct bt_mesh_model *model,
                           struct bt_mesh_msg_ctx *ctx,
                           void *status, unsigned int len);

int sar_receiver_status(struct bt_mesh_model *model,
                        struct bt_mesh_msg_ctx *ctx,
                        struct net_buf_simple *buf)
{
    const unsigned char *bytes = (const unsigned char *)buf;
    const unsigned int len =
        (unsigned int)bytes[4] | ((unsigned int)bytes[5] << 8);
    _Alignas(4) uint8_t status[3] = {0, 0, 0};

    if (len != 3u)
        return bt_mesh_lib_log_error("Invalid SAR Receiver Status (len %d)", len);

    status[0] = bt_mesh_ext_buf_simple_pull_u8(buf);
    status[1] = bt_mesh_ext_buf_simple_pull_u8(buf);
    status[2] = (uint8_t)(bt_mesh_ext_buf_simple_pull_u8(buf) & 3u);

    return sar_client_recv(model, ctx, status, len);
}

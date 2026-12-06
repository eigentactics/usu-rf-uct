/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct bt_mesh_model;
struct bt_mesh_msg_ctx;
struct net_buf_simple;

/*
 * The disassembly identifies the error string as .LC3 but does not include
 * its bytes. The link must provide the original string under this symbol.
 * If .LC3 is local to sar_srv.c.o, export its data under a unique name and
 * change the assembler name below to match.
 */

extern unsigned char *bt_mesh_get_sar_transmitter(void);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct net_buf_simple *buf);

/* ABI-level declarations: forward the tail callee's RV32 a0 result. */
extern uintptr_t bt_mesh_lib_log_error(const char *format, ...);
extern uintptr_t send_sar_transmitter_status(struct bt_mesh_model *model,
                                            struct bt_mesh_msg_ctx *ctx);

uintptr_t sar_transmitter_set(struct bt_mesh_model *model,
                              struct bt_mesh_msg_ctx *ctx,
                              struct net_buf_simple *buf)
{
    unsigned char *sar = bt_mesh_get_sar_transmitter();
    const unsigned char *buf_bytes = (const unsigned char *)buf;
    uint16_t len = *(const uint16_t *)(buf_bytes + 4);

    if (len != 4)
        return bt_mesh_lib_log_error("Invalid SAR Transmitter Set (len %d)", (int)len);

    sar[0] = bt_mesh_ext_buf_simple_pull_u8(buf);
    sar[1] = bt_mesh_ext_buf_simple_pull_u8(buf);
    sar[2] = bt_mesh_ext_buf_simple_pull_u8(buf);

    uint8_t last = bt_mesh_ext_buf_simple_pull_u8(buf);
    sar[3] = (unsigned char)((sar[3] & 0xf0u) | (last & 0x0fu));

    return send_sar_transmitter_status(model, ctx);
}

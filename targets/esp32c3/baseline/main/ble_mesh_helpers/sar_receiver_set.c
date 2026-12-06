/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t *bt_mesh_get_sar_receiver(void);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern int send_sar_receiver_status(void *model, void *ctx);

/*
 * The disassembly identifies the log format as .LC1 but does not include
 * its bytes. The link must supply the original literal under this symbol;
 * if it is local in the archive member, it must be made link-visible.
 */

/* The error path tail-calls the logger, forwarding its ABI return in a0. */
extern int bt_mesh_lib_log_error(const char *format, ...);

int sar_receiver_set(void *model, void *ctx, void *buf)
{
    uint8_t *receiver = bt_mesh_get_sar_receiver();
    uint16_t len;

    memcpy(&len, (const unsigned char *)buf + 4, sizeof len);
    if (len != 3)
        return bt_mesh_lib_log_error("Invalid SAR Receiver Set (len %d)",
                                     (unsigned int)len);

    receiver[0] = bt_mesh_ext_buf_simple_pull_u8(buf);
    receiver[1] = bt_mesh_ext_buf_simple_pull_u8(buf);

    uint8_t last = bt_mesh_ext_buf_simple_pull_u8(buf);
    receiver[2] = (uint8_t)((receiver[2] & 0xfcu) | (last & 0x03u));

    return send_sar_receiver_status(model, ctx);
}

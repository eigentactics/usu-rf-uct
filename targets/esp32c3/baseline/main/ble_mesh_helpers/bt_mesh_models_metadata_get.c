/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_client_common;

struct metadata_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

struct metadata_frame {
    _Alignas(4) uint8_t storage[12];
    struct metadata_buf msg;
};

_Static_assert(sizeof(void *) == 4, "requires ILP32");
_Static_assert(offsetof(struct metadata_buf, len) == 4, "incorrect len offset");
_Static_assert(offsetof(struct metadata_buf, size) == 6, "incorrect size offset");
_Static_assert(offsetof(struct metadata_buf, __buf) == 8, "incorrect base offset");
_Static_assert(sizeof(struct metadata_buf) == 12, "incorrect buffer layout");
_Static_assert(offsetof(struct metadata_frame, msg) == 12, "incorrect message offset");

extern uint32_t bt_mesh_ext_client_common_get_opcode(
    struct bt_mesh_client_common *common);
extern void bt_mesh_ext_model_msg_init(struct metadata_buf *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(struct metadata_buf *msg, uint8_t value);
extern void bt_mesh_ext_buf_simple_add_le16(struct metadata_buf *msg, uint16_t value);

typedef void (*metadata_timeout_fn)(void);
extern void w60_lcd_cli_timeout_handler(void);
extern int bt_mesh_ext_client_send_msg(struct bt_mesh_client_common *common,
                                       struct metadata_buf *msg, _Bool ack,
                                       metadata_timeout_fn timeout);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly does not include the format bytes. When linking this
 * separately, expose the original .LC8 data under this assembler name.
 */

int bt_mesh_models_metadata_get(struct bt_mesh_client_common *common,
                                uint8_t page, uint16_t offset)
{
    struct metadata_frame frame;
    uint32_t opcode;

    frame.msg.data = frame.storage;
    frame.msg.len = 0;
    frame.msg.size = 0x90;
    frame.msg.__buf = frame.storage;

    if (common == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(&frame.msg, opcode);
    bt_mesh_ext_buf_simple_add_u8(&frame.msg, page);
    bt_mesh_ext_buf_simple_add_le16(&frame.msg, offset);
    return bt_mesh_ext_client_send_msg(common, &frame.msg, 1, w60_lcd_cli_timeout_handler);
}

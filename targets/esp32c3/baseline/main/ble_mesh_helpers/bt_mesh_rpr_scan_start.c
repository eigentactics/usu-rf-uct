/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct rpr_msg_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

_Static_assert(sizeof(struct rpr_msg_buf) == 12, "RV32 ILP32 buffer layout");
_Static_assert(offsetof(struct rpr_msg_buf, len) == 4, "buffer length offset");
_Static_assert(offsetof(struct rpr_msg_buf, size) == 6, "buffer capacity offset");
_Static_assert(offsetof(struct rpr_msg_buf, __buf) == 8, "buffer base offset");

extern void bt_mesh_ext_model_msg_init(struct rpr_msg_buf *, uint32_t);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct rpr_msg_buf *, uint8_t);
extern void *bt_mesh_ext_buf_simple_add_mem(struct rpr_msg_buf *,
                                            const void *, size_t);
extern int bt_mesh_ext_client_send_msg(void *, struct rpr_msg_buf *,
                                       int, void (*)(void));
extern void bt_mesh_lib_log_error(const char *, ...);

/*
 * The listing supplies relocation targets, not the callback body or the
 * diagnostic strings. When linking this replacement, make these original
 * symbols link-visible if they are local, and retain their definitions.
 * The callback is passed by address only; this TU does not invoke it.
 */
extern void w60_rpr_cli_timeout_handler(void);

int bt_mesh_rpr_scan_start(void *client, const void *parameters)
{
    uint8_t storage[24];
    struct rpr_msg_buf msg = { storage, 0, sizeof storage, storage };
    const uint8_t *params = parameters;

    if (client == NULL || params == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (params[1] == 0) {
        bt_mesh_lib_log_error("Invalid Scan Timeout 0x%02x", 0);
        return -22;
    }

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x8052));
    bt_mesh_ext_buf_simple_add_u8(&msg, params[0]);
    bt_mesh_ext_buf_simple_add_u8(&msg, params[1]);

    if (params[2] != 0) {
        bt_mesh_ext_buf_simple_add_mem(&msg, params + 3, 16);
    }

    return bt_mesh_ext_client_send_msg(client, &msg, 1, w60_rpr_cli_timeout_handler);
}

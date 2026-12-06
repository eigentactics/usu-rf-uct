/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/* RV32 ILP32 buffer layout expected by the mesh helpers. */
struct rpr_simple_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *storage;
};

_Static_assert(sizeof(void *) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct rpr_simple_buf, len) == 4, "buffer ABI");
_Static_assert(offsetof(struct rpr_simple_buf, size) == 6, "buffer ABI");
_Static_assert(offsetof(struct rpr_simple_buf, storage) == 8, "buffer ABI");
_Static_assert(sizeof(struct rpr_simple_buf) == 12, "buffer ABI");

struct k_work;
typedef void (*rpr_timeout_fn)(struct k_work *);

extern void bt_mesh_ext_model_msg_init(struct rpr_simple_buf *, uint32_t);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct rpr_simple_buf *, uint8_t);
extern void *bt_mesh_ext_buf_simple_add_mem(struct rpr_simple_buf *,
                                           const void *, size_t);
extern int bt_mesh_ext_client_send_msg(void *, struct rpr_simple_buf *,
                                       void *, rpr_timeout_fn);
extern void bt_mesh_lib_log_error(const char *, ...);

/* If this symbol is local in rpr_cli.c.o, expose it when linking this TU. */
extern void w60_rpr_cli_timeout_handler(struct k_work *);

int bt_mesh_rpr_ext_scan_start(void *ctx, const void *scan_params)
{
    const uint8_t *params = scan_params;
    uint8_t storage[40];
    struct rpr_simple_buf msg = { storage, 0, sizeof(storage), storage };

    /*
     * The disassembly does not include the original log strings.
     * These diagnostics are substitutes for rejected inputs only.
     */
    if (ctx == NULL || params == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (params[0] < 1 || params[0] > 16) {
        bt_mesh_lib_log_error("Invalid AD Type Filter Count 0x%02x", params[0]);
        return -22;
    }

    if (params[17] != 0 && (params[34] < 1 || params[34] > 21)) {
        bt_mesh_lib_log_error("Invalid Extended Scan Timeout 0x%02x", params[34]);
        return -22;
    }

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x8056));
    bt_mesh_ext_buf_simple_add_u8(&msg, params[0]);
    bt_mesh_ext_buf_simple_add_mem(&msg, params + 1, params[0]);

    if (params[17] != 0) {
        bt_mesh_ext_buf_simple_add_mem(&msg, params + 18, 16);
        bt_mesh_ext_buf_simple_add_u8(&msg, params[34]);
    }

    return bt_mesh_ext_client_send_msg(ctx, &msg, NULL, w60_rpr_cli_timeout_handler);
}

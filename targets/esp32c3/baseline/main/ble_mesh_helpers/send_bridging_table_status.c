/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct mesh_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *backing;
};

struct bt_mesh_model;
struct bt_mesh_msg_ctx;
struct bt_mesh_send_cb;

_Static_assert(offsetof(struct mesh_buf_simple, len) == 4, "RV32 buffer layout");
_Static_assert(offsetof(struct mesh_buf_simple, size) == 6, "RV32 buffer layout");
_Static_assert(offsetof(struct mesh_buf_simple, backing) == 8, "RV32 buffer layout");
_Static_assert(sizeof(struct mesh_buf_simple) == 12, "RV32 buffer layout");

extern void bt_mesh_ext_model_msg_init(struct mesh_buf_simple *, uint32_t);
extern void bt_mesh_ext_buf_simple_add_u8(struct mesh_buf_simple *, uint8_t);
extern void bt_mesh_ext_key_idx_pack(struct mesh_buf_simple *, uint16_t, uint16_t);
extern void bt_mesh_ext_buf_simple_add_le16(struct mesh_buf_simple *, uint16_t);
extern int bt_mesh_ext_model_send(struct bt_mesh_model *,
                                  struct bt_mesh_msg_ctx *,
                                  struct mesh_buf_simple *,
                                  const struct bt_mesh_send_cb *, void *);

/* The error path returns the RV32 a0 value left by the logger. */
extern int bt_mesh_lib_log_error(const char *, ...);

/*
 * The disassembly supplies the relocation but not the bytes at .LC10.
 * For a separate link, expose the original constant under this symbol;
 * a local label in the stock archive cannot resolve this reference.
 */

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof(value));
    return value;
}

int send_bridging_table_status(struct bt_mesh_model *model,
                               struct bt_mesh_msg_ctx *ctx,
                               uint8_t status, const void *entry)
{
    uint8_t storage[15];
    struct mesh_buf_simple msg = { storage, 0, sizeof(storage), storage };
    const uint8_t *fields = entry;

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x80b6));
    bt_mesh_ext_buf_simple_add_u8(&msg, status);
    bt_mesh_ext_buf_simple_add_u8(&msg, fields[0]);

    uint16_t key2 = load_u16(fields + 4);
    uint16_t key1 = load_u16(fields + 2);
    bt_mesh_ext_key_idx_pack(&msg, key1, key2);

    bt_mesh_ext_buf_simple_add_le16(&msg, load_u16(fields + 6));
    bt_mesh_ext_buf_simple_add_le16(&msg, load_u16(fields + 8));

    if (bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL) != 0)
        return bt_mesh_lib_log_error("Failed to send Bridging Table Status");

    return 0;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * RV32 ILP32 replacement. The listing gives relocation targets, not the
 * contents of the log strings or the body of the status helper. The link
 * must expose the original member's local symbols named by the __asm__
 * labels below (or exact aliases to them). Do not link a second definition
 * of opcodes_aggregator_sequence.
 *
 * The terminal calls are declared with a raw a0 result because every exit
 * in the listing leaves the last callee's a0 untouched.
 */

struct simple_buf {
    uint8_t *data;
    uint16_t len;
};

struct simple_buf_state {
    uint16_t offset;
    uint16_t len;
};

struct sequence_event {
    uint16_t addr;
    uint16_t reserved;
    void *buf;
};

typedef void (*sequence_callback)(uint8_t, void *, void *,
                                  struct sequence_event *, size_t);

struct ext_funcs {
    uint8_t reserved[680];
    sequence_callback sequence;
};

struct ext_config {
    uint8_t reserved[76];
    uint8_t event;
};

_Static_assert(sizeof(void *) == 4, "requires ILP32");
_Static_assert(offsetof(struct simple_buf, len) == 4, "buffer layout");
_Static_assert(sizeof(struct simple_buf_state) == 4, "saved state layout");
_Static_assert(offsetof(struct sequence_event, buf) == 4, "event layout");
_Static_assert(sizeof(struct sequence_event) == 8, "event size");
_Static_assert(offsetof(struct ext_funcs, sequence) == 680, "function table layout");
_Static_assert(offsetof(struct ext_config, event) == 76, "config layout");


extern uint32_t send_status(void *, void *, uint16_t)
    __asm__("send_opcodes_aggregator_status.constprop.0");

extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct simple_buf *);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern uint32_t bt_mesh_ext_elem_count(void);
extern uint32_t bt_mesh_agg_items_valid(struct simple_buf *, int);
extern void bt_mesh_ext_buf_simple_save(struct simple_buf *,
                                       struct simple_buf_state *);
extern size_t bt_mesh_get_agg_item_len_size(const uint8_t *);
extern void *bt_mesh_ext_buf_simple_pull_mem(struct simple_buf *, size_t);
extern int bt_mesh_ext_get_opcode(struct simple_buf *, uint32_t *, int);
extern uint32_t bt_mesh_agg_item_model_exist(uint16_t, uint32_t);
extern void bt_mesh_ext_buf_simple_restore(struct simple_buf *,
                                          const struct simple_buf_state *);
extern void *bt_mesh_ext_alloc_buf(size_t);
extern void *bt_mesh_ext_buf_simple_add_mem(void *, const void *, size_t);
extern const struct ext_funcs *bt_mesh_ext_funcs_get(void);
extern const struct ext_config *bt_mesh_ext_config_get(void);
extern uint32_t bt_mesh_ext_free_buf(void *);
extern const char *bt_hex(const void *, size_t);
extern uint32_t bt_mesh_lib_log_warn(const char *, ...);
extern uint32_t bt_mesh_lib_log_error(const char *, ...);

uint32_t opcodes_aggregator_sequence(void *model, void *ctx,
                                     struct simple_buf *buf)
{
    struct sequence_event event = {0};
    struct simple_buf_state saved = {0};
    uint32_t opcode = 0;

    event.addr = bt_mesh_ext_buf_simple_pull_le16(buf);
    if (event.addr == 0 || event.addr >= UINT16_C(0x8000))
        return bt_mesh_lib_log_error("Invalid element address 0x%04x", (int)event.addr);

    if (event.addr < bt_mesh_ext_primary_addr())
        goto nonlocal_address;

    uint32_t primary = bt_mesh_ext_primary_addr();
    uint32_t end = primary + bt_mesh_ext_elem_count();
    /* The add wraps at 32 bits; the subsequent comparison is signed. */
    if (end > INT32_MAX || event.addr >= end)
        goto nonlocal_address;

    if (!bt_mesh_agg_items_valid(buf, 1)) {
        return bt_mesh_lib_log_warn("Invalid Opcodes Aggregator Sequence: %s", bt_hex(buf->data, buf->len));
    }

    bt_mesh_ext_buf_simple_save(buf, &saved);
    size_t len_size = bt_mesh_get_agg_item_len_size(buf->data);
    bt_mesh_ext_buf_simple_pull_mem(buf, len_size);

    int err = bt_mesh_ext_get_opcode(buf, &opcode, 0);
    if (err != 0)
        return bt_mesh_lib_log_error("Opcodes Aggregator Server unable to decode opcode (err %d)", err);

    if (!bt_mesh_agg_item_model_exist(event.addr, opcode)) {
        bt_mesh_lib_log_warn("Model not exists, element addr 0x%04x, opcode 0x%04lx", (int)event.addr, opcode);
        return send_status(model, ctx, event.addr);
    }

    bt_mesh_ext_buf_simple_restore(buf, &saved);
    event.buf = bt_mesh_ext_alloc_buf(buf->len);
    if (event.buf == NULL)
        return bt_mesh_lib_log_error("%s, Out of memory", __func__);

    bt_mesh_ext_buf_simple_add_mem(event.buf, buf->data, buf->len);
    sequence_callback callback = bt_mesh_ext_funcs_get()->sequence;
    uint8_t event_id = bt_mesh_ext_config_get()->event;
    callback(event_id, model, ctx, &event, sizeof(event));
    return bt_mesh_ext_free_buf(event.buf);

nonlocal_address:
    bt_mesh_lib_log_warn("AggNdUnknown:%04x", (int)event.addr);
    return send_status(model, ctx, event.addr);
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * The disassembly does not include the bytes of .LC8, .LC10, or .LC11.
 * The link must supply these three arrays with the corresponding original
 * NUL-terminated strings from mbt_srv.c.o.
 */
static const char blob_information_get_lc8[] = "No BLOB Transfer Server state provided";

struct mesh_simple_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

_Static_assert(sizeof(void *) == 4, "requires RV32 ILP32");
_Static_assert(sizeof(struct mesh_simple_buf) == 12, "buffer ABI");
_Static_assert(offsetof(struct mesh_simple_buf, len) == 4, "length ABI");
_Static_assert(offsetof(struct mesh_simple_buf, size) == 6, "capacity ABI");
_Static_assert(offsetof(struct mesh_simple_buf, __buf) == 8, "storage ABI");

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint8_t ttl);
extern void bt_mesh_ext_model_msg_init(struct mesh_simple_buf *buf,
                                      uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(struct mesh_simple_buf *buf,
                                         uint8_t value);
extern void bt_mesh_ext_buf_simple_add_le16(struct mesh_simple_buf *buf,
                                           uint16_t value);
extern void bt_mesh_ext_buf_simple_add_le32(struct mesh_simple_buf *buf,
                                           uint32_t value);
extern int bt_mesh_ext_model_send(void *model, void *ctx,
                                  struct mesh_simple_buf *buf,
                                  void *cb, void *cb_data);
extern void bt_mesh_timer_submit(void *timer, uint32_t delay);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);

/* Word returns model the value left in a0, not a recovered source prototype. */
extern uintptr_t bt_mesh_lib_log_error(const char *format, ...);
typedef uintptr_t (*info_callback)(uint8_t, void *, void *);

_Static_assert(sizeof(info_callback) == 4, "callback ABI");

static uint8_t load_u8(const void *base, size_t offset)
{
    return ((const unsigned char *)base)[offset];
}

static uint16_t load_u16(const void *base, size_t offset)
{
    uint16_t value;
    memcpy(&value, (const unsigned char *)base + offset, sizeof(value));
    return value;
}

static uint32_t load_u32(const void *base, size_t offset)
{
    uint32_t value;
    memcpy(&value, (const unsigned char *)base + offset, sizeof(value));
    return value;
}

uintptr_t blob_information_get(void *model, void *ctx, const void *request)
{
    const uint16_t request_len = load_u16(request, 4);
    struct {
        struct mesh_simple_buf buf;
        uint8_t storage[19];
    } response;

    response.buf.data = response.storage;
    response.buf.len = 0;
    response.buf.size = sizeof(response.storage);
    response.buf.__buf = response.storage;

    if (request_len != 0)
        return bt_mesh_lib_log_error("Invalid BLOB Information Get (len %d)",
                                     (int)request_len);

    if (model == NULL)
        return bt_mesh_lib_log_error("No BLOB Transfer Server state provided");

    const void *state = bt_mesh_ext_model_get_user_data(model);
    if (state == NULL)
        return bt_mesh_lib_log_error(blob_information_get_lc8);

    if (load_u8(state, 100) != 0) {
        const uint32_t delay = ((uint32_t)load_u16(state, 80) + 1u) * 10000u;
        void *timer;
        memcpy(&timer, (const unsigned char *)state + 104, sizeof(timer));
        bt_mesh_timer_submit(timer, delay);
    }

    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, load_u8(state, 52));
    bt_mesh_ext_model_msg_init(&response.buf, 0x8307u);
    bt_mesh_ext_buf_simple_add_u8(&response.buf, load_u8(state, 84));
    bt_mesh_ext_buf_simple_add_u8(&response.buf, load_u8(state, 85));
    bt_mesh_ext_buf_simple_add_le16(&response.buf, load_u16(state, 86));
    bt_mesh_ext_buf_simple_add_le16(&response.buf, load_u16(state, 88));
    bt_mesh_ext_buf_simple_add_le32(&response.buf, load_u32(state, 92));
    bt_mesh_ext_buf_simple_add_le16(&response.buf, load_u16(state, 96));
    bt_mesh_ext_buf_simple_add_u8(&response.buf, load_u8(state, 98));

    const int err = bt_mesh_ext_model_send(model, ctx, &response.buf,
                                          NULL, NULL);
    if (err != 0)
        (void)bt_mesh_lib_log_error("Failed to send BLOB Information Status (err %d)", err);

    const void *config = bt_mesh_ext_config_get();
    const uint8_t selector = load_u8(config, 114);
    const void *funcs = bt_mesh_ext_funcs_get();
    info_callback callback;
    memcpy(&callback, (const unsigned char *)funcs + 740, sizeof(callback));
    return callback(selector, model, ctx);
}

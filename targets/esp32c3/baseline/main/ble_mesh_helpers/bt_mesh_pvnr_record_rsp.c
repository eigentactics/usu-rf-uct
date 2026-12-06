/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * The disassembly gives relocations to these literals, but not their bytes.
 * Supply the corresponding NUL-terminated strings from cbp.c.o under these
 * names. The original .LC symbols are local and cannot be linked by name
 * from a separate translation unit.
 */
static const char pvnr_rsp_lc4[] = "./core/cbp.c";
static const char pvnr_rsp_lc26[] = "base";

struct rsp_buf {
    uint8_t *data;
    uint16_t len;
};

/* Word returns preserve a0 on the original tail-call paths. */
typedef uintptr_t rsp_result;
typedef rsp_result (*rsp_complete_fn)(uint8_t, uint16_t, uint16_t,
                                     uint16_t, uint16_t, uint8_t *);

struct rsp_ext_funcs {
    uint32_t reserved_00[7];
    const void *(*get_base)(void);                     /* 28 */
    uint32_t reserved_32[2];
    rsp_result (*fail)(void *, uint8_t);               /* 40 */
    uint32_t reserved_44[2];
    rsp_complete_fn complete;                         /* 52 */
    uint32_t (*get_record_id)(void *);                 /* 56 */
    uint32_t reserved_60;
    uint32_t (*get_offset)(void *);                    /* 64 */
    void (*set_offset)(void *, uint16_t);              /* 68 */
    uint32_t (*get_request_param)(void *);             /* 72 */
    uint32_t reserved_76;
    uint8_t *(*get_record_data)(void *, uint16_t);     /* 80 */
    void (*alloc_record_data)(void *, uint16_t, uint16_t); /* 84 */
};

_Static_assert(sizeof(uintptr_t) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct rsp_buf, len) == 4, "buffer layout");
_Static_assert(offsetof(struct rsp_ext_funcs, complete) == 52, "table layout");
_Static_assert(offsetof(struct rsp_ext_funcs, alloc_record_data) == 84,
               "table layout");

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct rsp_buf *);
extern uint16_t bt_mesh_ext_buf_simple_pull_be16(struct rsp_buf *);
extern const struct rsp_ext_funcs *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_lib_log_warn(const char *, ...);
extern void bt_mesh_lib_log_info(const char *, ...);
extern rsp_result send_prov_record_req(void *);
extern _Noreturn void __assert_func(const char *, int, const char *,
                                   const char *);

rsp_result bt_mesh_pvnr_record_rsp(void *ctx, struct rsp_buf *buf)
{
    uint16_t initial_len = buf->len;
    if (initial_len <= 6) {
        bt_mesh_lib_log_error("Provisioning record response short header, %d", (int)initial_len);
        return bt_mesh_ext_funcs_get()->fail(ctx, 2);
    }

    uint8_t status = bt_mesh_ext_buf_simple_pull_u8(buf);
    uint16_t record_id = bt_mesh_ext_buf_simple_pull_be16(buf);
    if (record_id > 18) {
        bt_mesh_lib_log_error("Record id is RFU, 0x%02x", (int)record_id);
        return bt_mesh_ext_funcs_get()->fail(ctx, 2);
    }

    uint16_t offset = bt_mesh_ext_buf_simple_pull_be16(buf);
    uint32_t expected_offset = bt_mesh_ext_funcs_get()->get_offset(ctx);
    if (expected_offset != offset ||
        bt_mesh_ext_funcs_get()->get_record_id(ctx) != record_id) {
        bt_mesh_lib_log_error("The fragment record is not requested");
        return bt_mesh_ext_funcs_get()->fail(ctx, 2);
    }

    uint16_t total_len = bt_mesh_ext_buf_simple_pull_be16(buf);
    if ((uint32_t)total_len < expected_offset + buf->len) {
        bt_mesh_lib_log_error("The fragment out of bound");
        return bt_mesh_ext_funcs_get()->fail(ctx, 2);
    }

    if (status != 0) {
        bt_mesh_lib_log_warn("Provisioning record retrieval fail, status %d", (int)status);
    } else {
        if (bt_mesh_ext_funcs_get()->get_record_data(ctx, record_id) == NULL) {
            bt_mesh_ext_funcs_get()->alloc_record_data(ctx, record_id,
                                                       total_len);
            if (bt_mesh_ext_funcs_get()->get_record_data(ctx, record_id) ==
                NULL) {
                bt_mesh_lib_log_error("Out of memory for records");
                return bt_mesh_ext_funcs_get()->fail(ctx, 2);
            }
        }

        uint8_t *data = bt_mesh_ext_funcs_get()->get_record_data(ctx, record_id);
        memcpy(data + offset, buf->data, buf->len);

        if (expected_offset + buf->len < (uint32_t)total_len) {
            const struct rsp_ext_funcs *ext = bt_mesh_ext_funcs_get();
            ext->set_offset(ctx, (uint16_t)((uint32_t)offset + buf->len));

            uint32_t next_id = bt_mesh_ext_funcs_get()->get_record_id(ctx);
            uint32_t next_offset = bt_mesh_ext_funcs_get()->get_offset(ctx);
            uint32_t request_param =
                bt_mesh_ext_funcs_get()->get_request_param(ctx);
            bt_mesh_lib_log_info("record_id: 0x%04x, offset: 0x%04x, max_size: 0x%04x", next_id, next_offset,
                                 request_param);
            return send_prov_record_req(ctx);
        }
    }

    const void *base = bt_mesh_ext_funcs_get()->get_base();
    if (base == NULL)
        __assert_func(pvnr_rsp_lc4, 468, __func__, pvnr_rsp_lc26);

    rsp_complete_fn complete = bt_mesh_ext_funcs_get()->complete;
    uint8_t *data = bt_mesh_ext_funcs_get()->get_record_data(ctx, record_id);
    uint16_t ctx_offset = (uint16_t)((uintptr_t)ctx - (uintptr_t)base);
    return complete(status, ctx_offset, record_id, offset, total_len, data);
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *storage;
} rpr_buf_simple;

typedef int (*rpr_uuid_check_fn)(const uint8_t *);
typedef void (*rpr_timeout_fn)(void *);

typedef struct {
    uint8_t prefix[580];
    rpr_uuid_check_fn check_uuid;
} rpr_ext_funcs;

_Static_assert(sizeof(void *) == 4, "Requires RV32 ILP32");
_Static_assert(sizeof(rpr_buf_simple) == 12, "Unexpected buffer layout");
_Static_assert(offsetof(rpr_buf_simple, storage) == 8, "Unexpected buffer layout");
_Static_assert(offsetof(rpr_ext_funcs, check_uuid) == 580,
               "Unexpected extension table layout");

/*
 * The disassembly gives relocations, not the format-string contents or the
 * timeout handler body. When linking this replacement, expose these exact
 * symbols from rpr_cli.c.o and replace (or rename) its original link-open
 * entry point.
 */
extern void rpr_open_timeout(void *) __asm__("w60_rpr_cli_timeout_handler");

extern void bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_lib_log_warn(const char *, ...);

extern uint16_t bt_mesh_ext_client_common_get_addr(const void *);
extern void *bt_mesh_ext_client_common_get_model(const void *);
extern void *bt_mesh_ext_client_common_get_ctx(const void *);
extern void *bt_mesh_rpr_cli_find_link(void *, uint16_t);
extern const rpr_ext_funcs *bt_mesh_ext_funcs_get(void);
extern const uint8_t *bt_mesh_ext_prov_link_get_pb_remote_uuid(const void *);
extern const char *bt_hex(const void *, size_t);
extern int rpr_memcmp(const void *, const void *, size_t) __asm__("memcmp");

extern void bt_mesh_ext_model_msg_init(rpr_buf_simple *, uint32_t);
extern void *bt_mesh_ext_buf_simple_add_mem(rpr_buf_simple *, const void *, size_t);
extern void *bt_mesh_ext_buf_simple_add_u8(rpr_buf_simple *, uint8_t);
extern int bt_mesh_rpr_cli_alloc_link(void *, void *, const uint8_t *,
                                     uint8_t, uint8_t);
extern int bt_mesh_ext_client_send_msg(const void *, rpr_buf_simple *, int,
                                      rpr_timeout_fn);
extern void bt_mesh_rpr_cli_link_remove(void *, uint16_t);

int bt_mesh_rpr_link_open(const void *common, const void *open_params)
{
    uint8_t storage[24];
    rpr_buf_simple msg = { storage, 0, sizeof(storage), storage };
    const uint8_t *p = open_params;

    if (common == NULL || p == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (p[0] != 0) {
        if (p[17] != 0) {
            uint8_t timeout = p[18];
            if ((uint8_t)(timeout - 1) > 59) {
                bt_mesh_lib_log_error("Invalid Link Open Timeout 0x%02x", (int)timeout);
                return -22;
            }
        }
    } else {
        uint8_t procedure = p[19];
        if (procedure > 2) {
            bt_mesh_lib_log_error("Invalid NPPI Procedure 0x%02x", (int)procedure);
            return -22;
        }
    }

    uint16_t addr = bt_mesh_ext_client_common_get_addr(common);
    void *link = bt_mesh_rpr_cli_find_link(NULL, addr);
    if (p[0] != 0) {
        const rpr_ext_funcs *ext = bt_mesh_ext_funcs_get();
        if (ext->check_uuid(p + 1) != 0)
            return -22;

        if (link != NULL) {
            const uint8_t *uuid =
                bt_mesh_ext_prov_link_get_pb_remote_uuid(link);
            if (rpr_memcmp(p + 1, uuid, 16) != 0) {
                uuid = bt_mesh_ext_prov_link_get_pb_remote_uuid(link);
                bt_mesh_lib_log_warn("LinkBsy:%p:Uid:%s", link, bt_hex(uuid, 16));
                return -22;
            }
        }
    }

    bt_mesh_ext_model_msg_init(&msg, 0x8059);
    if (p[0] != 0) {
        bt_mesh_ext_buf_simple_add_mem(&msg, p + 1, 16);
        if (p[17] != 0)
            bt_mesh_ext_buf_simple_add_u8(&msg, p[18]);
    } else {
        bt_mesh_ext_buf_simple_add_u8(&msg, p[19]);
    }

    uint8_t timeout = p[17] != 0 ? p[18] : 10;
    void *model = bt_mesh_ext_client_common_get_model(common);
    void *ctx = bt_mesh_ext_client_common_get_ctx(common);
    const uint8_t *uuid = p[0] != 0 ? p + 1 : NULL;
    uint8_t procedure = p[19];

    int err = bt_mesh_rpr_cli_alloc_link(model, ctx, uuid, timeout, procedure);
    if (err != 0) {
        bt_mesh_lib_log_warn("alloc rpr cli link failed");
        return err;
    }

    err = bt_mesh_ext_client_send_msg(common, &msg, 1, rpr_open_timeout);
    if (err != 0) {
        model = bt_mesh_ext_client_common_get_model(common);
        addr = bt_mesh_ext_client_common_get_addr(common);
        bt_mesh_rpr_cli_link_remove(model, addr);
    }

    return err;
}

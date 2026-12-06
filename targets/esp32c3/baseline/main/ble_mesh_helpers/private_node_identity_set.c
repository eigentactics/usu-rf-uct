/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct mesh_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

typedef struct __attribute__((__may_alias__)) {
    uint32_t flags;
} mesh_config_prefix;

typedef struct __attribute__((__may_alias__)) {
    unsigned char reserved[148];
    uint32_t (*identity_conflict)(void);
    void (*identity_start)(void *subnet);
    void (*identity_stop)(void *subnet);
} mesh_funcs_layout;

_Static_assert(sizeof(void *) == 4, "requires the RV32 ILP32 ABI");
_Static_assert(sizeof(struct mesh_buf_simple) == 12, "buffer layout");
_Static_assert(offsetof(struct mesh_buf_simple, __buf) == 8, "buffer layout");
_Static_assert(offsetof(mesh_funcs_layout, identity_conflict) == 148,
               "callback table layout");
_Static_assert(offsetof(mesh_funcs_layout, identity_start) == 152,
               "callback table layout");
_Static_assert(offsetof(mesh_funcs_layout, identity_stop) == 156,
               "callback table layout");

/*
 * The disassembly omits the bytes of .LC0 through .LC4. Supply their exact
 * NUL-terminated contents under these aliases when linking this replacement.
 * The original object-local .LC symbols are not externally linkable.
 */

extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct mesh_buf_simple *);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct mesh_buf_simple *);
extern void bt_mesh_ext_model_msg_init(struct mesh_buf_simple *, uint32_t);
extern void *bt_mesh_ext_subnet_get(uint16_t);
extern const mesh_config_prefix *bt_mesh_ext_config_get(void);
extern const mesh_funcs_layout *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_buf_simple_add_u8(struct mesh_buf_simple *, uint8_t);
extern void bt_mesh_ext_buf_simple_add_le16(struct mesh_buf_simple *, uint16_t);
extern void bt_mesh_ext_adv_update(void);
extern int bt_mesh_ext_model_send(void *, void *, struct mesh_buf_simple *,
                                  const void *, void *);
extern void bt_mesh_lib_log_warn(const char *, ...);

/* Use the RV32 ABI return register: the original propagates the logger's a0. */
extern int bt_mesh_lib_log_error(const char *, ...);

int private_node_identity_set(void *model, void *ctx,
                              struct mesh_buf_simple *input)
{
    uint16_t net_idx = bt_mesh_ext_buf_simple_pull_le16(input);
    if (net_idx >= 0x1000u)
        return bt_mesh_lib_log_error("Invalid MPB NetKeyIndex 0x%04x",
                                     (unsigned int)net_idx);

    uint8_t identity = bt_mesh_ext_buf_simple_pull_u8(input);
    if (identity > 1u)
        return bt_mesh_lib_log_error("Invalid Private Node ID 0x%02x",
                                     (unsigned int)identity);

    _Alignas(4) uint8_t storage[10];
    struct mesh_buf_simple reply = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&reply, 0x8068u);
    void *subnet = bt_mesh_ext_subnet_get(net_idx);
    uint8_t status = 0;

    if (subnet == NULL) {
        bt_mesh_lib_log_warn("MPB subnet 0x%04x not exists",
                             (unsigned int)net_idx);
        status = 4;
    } else if ((bt_mesh_ext_config_get()->flags & 0x80u) != 0u) {
        uint32_t conflict = bt_mesh_ext_funcs_get()->identity_conflict();
        if ((conflict & identity) != 0u) {
            bt_mesh_lib_log_warn("Can not change, binding with the Node Identity state");
            status = 14;
        }
    }

    bt_mesh_ext_buf_simple_add_u8(&reply, status);
    bt_mesh_ext_buf_simple_add_le16(&reply, net_idx);
    bt_mesh_ext_buf_simple_add_u8(&reply, identity);

    if (status == 0u && (bt_mesh_ext_config_get()->flags & 0x80u) != 0u) {
        const mesh_funcs_layout *funcs = bt_mesh_ext_funcs_get();
        if (identity == 1u)
            funcs->identity_start(subnet);
        else
            funcs->identity_stop(subnet);
        bt_mesh_ext_adv_update();
    }

    if (bt_mesh_ext_model_send(model, ctx, &reply, NULL, NULL) != 0)
        return bt_mesh_lib_log_error("Unable to send Private Node Identity Status");

    return 0;
}

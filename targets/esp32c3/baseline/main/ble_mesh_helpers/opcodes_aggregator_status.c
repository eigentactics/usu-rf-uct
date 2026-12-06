/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct bt_mesh_model;
struct bt_mesh_msg_ctx;
struct bt_mesh_client_node;

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

struct aggregator_status {
    uint8_t status;
    uint8_t reserved;
    uint16_t element_addr;
    struct net_buf_simple *items;
};

typedef void (*status_callback_t)(uint32_t opcode, uint8_t selector,
                                  struct bt_mesh_model *model,
                                  struct bt_mesh_msg_ctx *ctx,
                                  const void *status, size_t status_len);

_Static_assert(offsetof(struct net_buf_simple, len) == 4, "buffer length offset");
_Static_assert(sizeof(struct net_buf_simple) == 12, "buffer size");
_Static_assert(offsetof(struct aggregator_status, element_addr) == 2,
               "element address offset");
_Static_assert(offsetof(struct aggregator_status, items) == 4, "items offset");
_Static_assert(sizeof(struct aggregator_status) == 8, "status size");
_Static_assert(sizeof(status_callback_t) == 4, "callback pointer size");

extern void *agg_client_lock;

/*
 * The disassembly identifies these format strings but does not contain their
 * bytes. Supply the original NUL-terminated strings from agg_cli.c.o under
 * these link-visible names so the logging calls retain their exact arguments.
 */

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct net_buf_simple *);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct net_buf_simple *);
extern bool bt_mesh_agg_items_valid(struct net_buf_simple *, bool);
extern struct net_buf_simple *bt_mesh_ext_alloc_buf(size_t);
extern void bt_mesh_ext_free_buf(struct net_buf_simple *);
extern void *bt_mesh_ext_buf_simple_add_mem(struct net_buf_simple *,
                                            const void *, size_t);
extern void bt_mesh_ext_buf_simple_init_with_data(struct net_buf_simple *,
                                                  void *, size_t);
extern const char *bt_hex(const void *, size_t);
extern void bt_mesh_lib_log_debug(const char *, ...);
extern void bt_mesh_lib_log_warn(const char *, ...);
extern void bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_ext_mutex_lock(void *);
extern void bt_mesh_ext_mutex_unlock(void *);
extern struct bt_mesh_client_node *bt_mesh_ext_is_client_recv_publish_msg(
    struct bt_mesh_model *, struct bt_mesh_msg_ctx *, struct net_buf_simple *,
    bool);
extern uint32_t bt_mesh_ext_client_node_get_opcode(struct bt_mesh_client_node *);
extern void *bt_mesh_ext_client_node_get_timer(struct bt_mesh_client_node *);
extern int bt_mesh_ext_timer_free(void *);
extern void bt_mesh_ext_client_free_node(struct bt_mesh_client_node *);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);

void opcodes_aggregator_status(struct bt_mesh_model *model,
                               struct bt_mesh_msg_ctx *ctx,
                               struct net_buf_simple *buf)
{
    struct aggregator_status status = {0};

    status.status = bt_mesh_ext_buf_simple_pull_u8(buf);
    status.element_addr = bt_mesh_ext_buf_simple_pull_le16(buf);

    if (buf->len != 0) {
        bool valid = bt_mesh_agg_items_valid(buf, false);
        uint16_t len = buf->len;

        if (!valid) {
            bt_mesh_lib_log_error("Invalid Opcodes Aggregator Status:%s", bt_hex(buf->data, len));
            return;
        }

        status.items = bt_mesh_ext_alloc_buf(len);
        if (status.items == NULL) {
            bt_mesh_lib_log_error("%s, Out of memory", __func__);
            return;
        }

        bt_mesh_lib_log_debug("OpAgItm:%s", bt_hex(buf->data, buf->len));
        bt_mesh_ext_buf_simple_add_mem(status.items, buf->data, buf->len);
    }

    struct net_buf_simple wrapped = {0};
    bt_mesh_ext_mutex_lock(agg_client_lock);
    bt_mesh_ext_buf_simple_init_with_data(&wrapped, &status, sizeof(status));

    struct bt_mesh_client_node *node =
        bt_mesh_ext_is_client_recv_publish_msg(model, ctx, &wrapped, true);

    if (node != NULL) {
        uint8_t selector = UINT8_MAX;

        if (bt_mesh_ext_client_node_get_opcode(node) == UINT32_C(0x8073)) {
            const unsigned char *config = bt_mesh_ext_config_get();
            selector = config[74];
        }

        void *timer = bt_mesh_ext_client_node_get_timer(node);
        if (bt_mesh_ext_timer_free(timer) != 0) {
            bt_mesh_lib_log_warn("NdTmrFre:%p", (void *)node);
        } else {
            uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
            bt_mesh_ext_client_free_node(node);

            const unsigned char *funcs = bt_mesh_ext_funcs_get();
            status_callback_t callback;
            memcpy(&callback, funcs + 676, sizeof(callback));
            callback(opcode, selector, model, ctx, &status, sizeof(status));
        }
    }

    bt_mesh_ext_mutex_unlock(agg_client_lock);
    bt_mesh_ext_free_buf(status.items);
}

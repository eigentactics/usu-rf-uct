/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * ESP32-C3 RV32IMC, little-endian ILP32.
 *
 * The disassembly does not include the log format bytes. Bind
 * bridging_table_get_lc2 through bridging_table_get_lc7 to the original
 * .LC2 through .LC7 data from brc_srv.c.o, respectively. These bindings
 * must be link-visible, as must brc_srv and brc_server_lock.
 *
 * The original returns with a0 left by the final log_error or free_buf
 * call. The word return types below model that register behavior, not
 * necessarily the original source-level prototypes.
 */

struct net_buf_simple;
struct bt_mesh_model;
struct bt_mesh_msg_ctx;
struct bt_mesh_subnet;
struct bt_mesh_send_cb;

struct __attribute__((__may_alias__)) brc_config_view {
    uint8_t reserved[20];
    uint16_t table_limit;
};

struct __attribute__((__may_alias__)) brc_server_view {
    uint8_t reserved[4];
    uint8_t list_enabled;
};

struct __attribute__((__may_alias__)) brc_entry_view {
    uint8_t directions;
    uint8_t keys[3];
    uint16_t addr1;
    uint16_t addr2;
};

typedef const struct brc_entry_view *(*brc_entry_get_fn)(
    const struct brc_server_view *, uint8_t);

struct __attribute__((__may_alias__)) brc_funcs_view {
    uint8_t reserved[668];
    brc_entry_get_fn entry_get;
};

_Static_assert(sizeof(void *) == 4 && sizeof(long) == 4, "ILP32 required");
_Static_assert(offsetof(struct brc_config_view, table_limit) == 20, "config layout");
_Static_assert(offsetof(struct brc_server_view, list_enabled) == 4, "server layout");
_Static_assert(offsetof(struct brc_entry_view, addr1) == 4, "entry layout");
_Static_assert(offsetof(struct brc_entry_view, addr2) == 6, "entry layout");
_Static_assert(offsetof(struct brc_funcs_view, entry_get) == 668, "function table layout");

extern const struct brc_server_view *brc_srv;
extern void *brc_server_lock;

extern const char bridging_table_get_lc2[];
static const char bridging_table_get_lc3[] = "bridging table entry match idx: %d";
extern const char bridging_table_get_lc7[];

extern void bt_mesh_ext_key_idx_unpack(struct net_buf_simple *,
                                      uint16_t *, uint16_t *);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct net_buf_simple *);
extern struct bt_mesh_subnet *bt_mesh_ext_subnet_get(uint16_t);
extern void bt_mesh_ext_mutex_lock(void *);
extern void bt_mesh_ext_mutex_unlock(void *);
extern const struct brc_config_view *bt_mesh_ext_config_get(void);
extern const struct brc_funcs_view *bt_mesh_ext_funcs_get(void);

extern void bt_mesh_lib_log_debug(const char *, ...);
extern void bt_mesh_lib_log_warn(const char *, ...);
extern uintptr_t bt_mesh_lib_log_error(const char *, ...);

extern struct net_buf_simple *bt_mesh_ext_alloc_buf(size_t);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *, uint32_t);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *, uint8_t);
extern void bt_mesh_ext_buf_simple_add_mem(struct net_buf_simple *,
                                          const void *, size_t);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *, uint16_t);
extern int bt_mesh_ext_model_send(const struct bt_mesh_model *,
                                  struct bt_mesh_msg_ctx *,
                                  struct net_buf_simple *,
                                  const struct bt_mesh_send_cb *, void *);
extern uintptr_t bt_mesh_ext_free_buf(struct net_buf_simple *);

uintptr_t bridging_table_get(const struct bt_mesh_model *model,
                             struct bt_mesh_msg_ctx *ctx,
                             struct net_buf_simple *request)
{
    uint16_t key1 = UINT16_MAX;
    uint16_t key2 = UINT16_MAX;
    uint8_t keys[3] = {0, 0, 0};
    uint8_t status = 0;
    uint16_t count = 0;
    uint16_t size = 12;
    int append_entries = 0;

    bt_mesh_ext_key_idx_unpack(request, &key1, &key2);
    keys[2] = (uint8_t)(key2 >> 4);
    keys[1] = (uint8_t)((((uint32_t)key2 << 12) | key1) >> 8);
    keys[0] = (uint8_t)key1;

    const uint16_t start = bt_mesh_ext_buf_simple_pull_le16(request);

    if (bt_mesh_ext_subnet_get(key1) == NULL ||
        bt_mesh_ext_subnet_get(key2) == NULL) {
        bt_mesh_lib_log_warn("Unknown bridge net_idx, idx1 0x%04x idx2 0x%04x", (int)key1, (int)key2);
        status = 4;
    } else {
        bt_mesh_ext_mutex_lock(brc_server_lock);

        for (uint16_t i = 0; i < bt_mesh_ext_config_get()->table_limit; ++i) {
            brc_entry_get_fn get = bt_mesh_ext_funcs_get()->entry_get;
            const struct brc_entry_view *entry = get(brc_srv, (uint8_t)i);

            if (entry->directions != 0 &&
                entry->keys[0] == keys[0] &&
                entry->keys[1] == keys[1] &&
                entry->keys[2] == keys[2]) {
                ++count;
                bt_mesh_lib_log_debug(bridging_table_get_lc3, (int)i);
            }
        }

        bt_mesh_ext_mutex_unlock(brc_server_lock);

        if (count != 0) {
            if (start >= count) {
                bt_mesh_lib_log_warn("Too large start index %d, entry count %d",
                                     (int)start, (int)count);
            } else {
                size = (uint16_t)(12u + 5u * (uint32_t)(count - start));
                append_entries = 1;
            }
        }

        bt_mesh_lib_log_debug("count: %d, start_idx: %d, msg_len: %d",
                              (int)count, (int)start, (int)size);
    }

    struct net_buf_simple *response = bt_mesh_ext_alloc_buf(size);
    if (response == NULL) {
        return bt_mesh_lib_log_error("%s, Out of memory", __func__);
    }

    bt_mesh_ext_model_msg_init(response, UINT32_C(0x80ba));
    bt_mesh_ext_buf_simple_add_u8(response, status);
    bt_mesh_ext_buf_simple_add_mem(response, keys, sizeof(keys));
    bt_mesh_ext_buf_simple_add_le16(response, start);

    if (append_entries) {
        const struct brc_server_view *server = brc_srv;
        if (server != NULL && server->list_enabled != 0) {
            uint16_t skipped = 0;
            bt_mesh_ext_mutex_lock(brc_server_lock);

            /* Unlike the counting pass, this pass does not filter directions. */
            for (uint32_t i = 0; i < bt_mesh_ext_config_get()->table_limit; ++i) {
                brc_entry_get_fn get = bt_mesh_ext_funcs_get()->entry_get;
                const struct brc_entry_view *entry = get(brc_srv, (uint8_t)i);

                if (entry->keys[0] != keys[0] ||
                    entry->keys[1] != keys[1] ||
                    entry->keys[2] != keys[2]) {
                    continue;
                }

                if (skipped < start) {
                    ++skipped;
                    continue;
                }

                bt_mesh_ext_buf_simple_add_le16(response, entry->addr1);
                bt_mesh_ext_buf_simple_add_le16(response, entry->addr2);
                bt_mesh_ext_buf_simple_add_u8(response, entry->directions);
            }

            bt_mesh_ext_mutex_unlock(brc_server_lock);
        }
    }

    if (bt_mesh_ext_model_send(model, ctx, response, NULL, NULL) != 0) {
        (void)bt_mesh_lib_log_error("Failed to send Bridging Table List");
    }

    return bt_mesh_ext_free_buf(response);
}

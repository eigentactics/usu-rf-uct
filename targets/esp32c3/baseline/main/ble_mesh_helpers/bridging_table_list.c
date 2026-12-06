/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct bt_mesh_model;
struct bt_mesh_msg_ctx;
struct net_buf_simple;

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct net_buf_simple *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct net_buf_simple *buf);
extern void bt_mesh_ext_key_idx_unpack(struct net_buf_simple *buf,
                                      uint16_t *key1, uint16_t *key2);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern void brc_client_recv(struct bt_mesh_model *model,
                            struct bt_mesh_msg_ctx *ctx,
                            void *data, size_t size);

/*
 * The relocations identify .LC5 and .LC6 but do not include their bytes.
 * Define these macros to the original literals for byte-exact diagnostics.
 */
#ifndef BRIDGING_TABLE_LIST_LC5
#define BRIDGING_TABLE_LIST_LC5 "Invalid bridging table list length"
#endif
#ifndef BRIDGING_TABLE_LIST_LC6
#define BRIDGING_TABLE_LIST_LC6 "%s: Out of memory"
#endif

struct bridging_table_entry {
    uint8_t directions;
    uint8_t reserved;
    uint16_t addr1;
    uint16_t addr2;
};

struct bridging_table_list_data {
    uint8_t status;
    uint8_t reserved0;
    uint16_t key1;
    uint16_t key2;
    uint16_t start_index;
    uint16_t count;
    uint16_t reserved1;
    struct bridging_table_entry *entries;
};

_Static_assert(sizeof(struct bridging_table_entry) == 6, "entry ABI");
_Static_assert(offsetof(struct bridging_table_entry, addr1) == 2, "addr1 ABI");
_Static_assert(offsetof(struct bridging_table_entry, addr2) == 4, "addr2 ABI");
_Static_assert(sizeof(struct bridging_table_list_data) == 16, "list ABI");
_Static_assert(offsetof(struct bridging_table_list_data, key1) == 2, "key1 ABI");
_Static_assert(offsetof(struct bridging_table_list_data, key2) == 4, "key2 ABI");
_Static_assert(offsetof(struct bridging_table_list_data, start_index) == 6,
               "start index ABI");
_Static_assert(offsetof(struct bridging_table_list_data, count) == 8, "count ABI");
_Static_assert(offsetof(struct bridging_table_list_data, entries) == 12,
               "entries ABI");

void bridging_table_list(struct bt_mesh_model *model,
                         struct bt_mesh_msg_ctx *ctx,
                         struct net_buf_simple *buf)
{
    struct bridging_table_list_data list = {0};
    uint16_t remaining;

    list.status = bt_mesh_ext_buf_simple_pull_u8(buf);
    bt_mesh_ext_key_idx_unpack(buf, &list.key1, &list.key2);
    list.start_index = bt_mesh_ext_buf_simple_pull_le16(buf);
    memcpy(&remaining, (const unsigned char *)buf + 4, sizeof remaining);

    if (remaining % 5u != 0u) {
        bt_mesh_lib_log_error("Invalid bridging table list (len %d)", remaining);
        return;
    }

    list.count = (uint16_t)(remaining / 5u);
    if (remaining >= 5u) {
        list.entries = bt_mesh_ext_calloc((size_t)list.count *
                                         sizeof *list.entries);
        if (list.entries == NULL) {
            bt_mesh_lib_log_error("%s, Out of memory", __func__);
            return;
        }

        /* The original increments and truncates the index to eight bits. */
        for (uint8_t i = 0; i < list.count; ++i) {
            struct bridging_table_entry *entry = &list.entries[i];

            entry->addr1 = bt_mesh_ext_buf_simple_pull_le16(buf);
            entry->addr2 = bt_mesh_ext_buf_simple_pull_le16(buf);
            entry->directions = bt_mesh_ext_buf_simple_pull_u8(buf);
        }
    }

    brc_client_recv(model, ctx, &list, sizeof list);
    bt_mesh_ext_free(list.entries);
}

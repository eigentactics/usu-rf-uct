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

extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct net_buf_simple *);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct net_buf_simple *);
extern void *bt_mesh_ext_calloc(size_t);
extern void bt_mesh_ext_free(void *);
extern void bt_mesh_ext_key_idx_unpack(struct net_buf_simple *,
                                       uint16_t *, uint16_t *);
extern void brc_client_recv(struct bt_mesh_model *, struct bt_mesh_msg_ctx *,
                            void *, size_t);
extern void bt_mesh_lib_log_error(const char *, ...);

/*
 * The disassembly gives the relocations but not the literal bytes.
 * Export the original .LC6 and .LC7 data under these names when linking
 * this replacement; the original local labels are not link-visible.
 */

struct subnet_pair {
    uint16_t first;
    uint16_t second;
};

struct subnet_list {
    uint16_t filter;
    uint8_t start_index;
    uint8_t count;
    struct subnet_pair *pairs;
};

_Static_assert(sizeof(struct subnet_pair) == 4, "unexpected pair layout");
_Static_assert(offsetof(struct subnet_list, start_index) == 2,
               "unexpected start-index offset");
_Static_assert(offsetof(struct subnet_list, count) == 3,
               "unexpected count offset");
_Static_assert(offsetof(struct subnet_list, pairs) == 4 &&
               sizeof(struct subnet_list) == 8,
               "expected RV32 ILP32 list layout");

void bridged_subnets_list(struct bt_mesh_model *model,
                          struct bt_mesh_msg_ctx *ctx,
                          struct net_buf_simple *buf)
{
    struct subnet_list list = {0};
    uint16_t packed = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint16_t remaining;

    list.filter = (uint16_t)(((packed >> 4) << 2) | (packed & 3u));
    list.start_index = bt_mesh_ext_buf_simple_pull_u8(buf);

    /* net_buf_simple.len is a little-endian uint16_t at offset 4. */
    memcpy(&remaining, (const unsigned char *)buf + 4, sizeof remaining);
    if (remaining % 3u != 0u) {
        bt_mesh_lib_log_error("Invalid bridged subnets list (len %d)", remaining);
        return;
    }

    list.count = (uint8_t)(remaining / 3u);
    if (list.count != 0u) {
        list.pairs = bt_mesh_ext_calloc((size_t)list.count * sizeof *list.pairs);
        if (list.pairs == NULL) {
            bt_mesh_lib_log_error("%s, Out of memory", __func__);
            return;
        }

        for (unsigned int i = 0; i < list.count; ++i) {
            bt_mesh_ext_key_idx_unpack(buf, &list.pairs[i].first,
                                       &list.pairs[i].second);
        }
    }

    brc_client_recv(model, ctx, &list, sizeof list);
    bt_mesh_ext_free(list.pairs);
}

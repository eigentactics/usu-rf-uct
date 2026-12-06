/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4 &&
               sizeof(int) == 4, "requires the RV32 ILP32 ABI");

struct net_buf_simple;
struct k_work;

extern bool bt_mesh_agg_items_valid(struct net_buf_simple *items, bool sequence);
extern struct net_buf_simple *bt_mesh_ext_alloc_buf(uint16_t size);
extern uint32_t bt_mesh_ext_client_common_get_opcode(void *common);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *buf, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf,
                                          uint16_t value);
extern void *bt_mesh_ext_buf_simple_add_mem(struct net_buf_simple *buf,
                                          const void *data, size_t len);
extern int bt_mesh_ext_client_send_msg(void *common, struct net_buf_simple *buf,
                                      bool need_ack,
                                      void (*handler)(struct k_work *));
extern void bt_mesh_ext_free_buf(struct net_buf_simple *buf);
extern const char *bt_hex(const void *data, size_t len);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly supplies relocation names, but not the format bytes or
 * the handler body. For exact equivalence, the link must expose the original
 * w60_agg_cli_timeout_handler and provide these arrays with the original literal bytes.
 */
extern void w60_agg_cli_timeout_handler(struct k_work *work);
static const char bt_mesh_agg_sequence_lc12[] = "%s, Invalid parameter";

static struct net_buf_simple *load_items(const void *sequence)
{
    struct net_buf_simple *items;
    memcpy(&items, (const unsigned char *)sequence + 4, sizeof items);
    return items;
}

static uint16_t load_u16(const void *base, size_t offset)
{
    uint16_t value;
    memcpy(&value, (const unsigned char *)base + offset, sizeof value);
    return value;
}

static const void *load_data(const struct net_buf_simple *items)
{
    const void *data;
    memcpy(&data, items, sizeof data);
    return data;
}

int bt_mesh_agg_sequence(void *common, const void *sequence)
{
    struct net_buf_simple *items;

    if (common == NULL || sequence == NULL ||
        (items = load_items(sequence)) == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    uint16_t element = load_u16(sequence, 0);
    if (element == 0 || element >= 0x8000u) {
        bt_mesh_lib_log_error(bt_mesh_agg_sequence_lc12, __func__);
        return -22;
    }

    bool valid = bt_mesh_agg_items_valid(items, true);
    items = load_items(sequence);
    uint16_t len = load_u16(items, 4);

    if (!valid) {
        bt_mesh_lib_log_error("Invalid aggregator items:%s", bt_hex(load_data(items), len));
        return -22;
    }

    struct net_buf_simple *buf = bt_mesh_ext_alloc_buf((uint16_t)(len + 8u));
    if (buf == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    uint32_t opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(buf, opcode);
    bt_mesh_ext_buf_simple_add_le16(buf, load_u16(sequence, 0));

    items = load_items(sequence);
    len = load_u16(items, 4);
    bt_mesh_ext_buf_simple_add_mem(buf, load_data(items), len);

    int result = bt_mesh_ext_client_send_msg(common, buf, true, w60_agg_cli_timeout_handler);
    bt_mesh_ext_free_buf(buf);
    return result;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

struct k_work;

/* The link must expose the original callback if it is local to brc_cli.c.o. */
extern void w60_brc_cli_timeout_handler(struct k_work *work);

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *buf,
                                      uint32_t opcode);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf,
                                             uint8_t value);
extern void bt_mesh_ext_key_idx_pack(struct net_buf_simple *buf,
                                     uint16_t first, uint16_t second);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf,
                                           uint16_t value);
extern int bt_mesh_ext_client_send_msg(void *client,
                                      struct net_buf_simple *buf,
                                      bool need_ack,
                                      void (*handler)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *format, ...);

_Static_assert(sizeof(struct net_buf_simple) == 12, "Expected RV32 ILP32");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "Unexpected len offset");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "Unexpected size offset");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "Unexpected buffer offset");

static uint16_t load_le16(const uint8_t *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

/*
 * The listing omits the .LC string contents. Rejected inputs retain the
 * logging call and argument order, but use replacement diagnostic strings.
 */
int bt_mesh_bridging_table_add(void *client, const void *entry)
{
    const uint8_t *p = entry;

    if (client == NULL || p == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    const uint8_t directions = p[0];
    if (directions != 1 && directions != 2) {
        bt_mesh_lib_log_error("Invalid bridge direction 0x%02x", directions);
        return -22;
    }

    const uint16_t net_idx1 = load_le16(p + 2);
    const uint16_t net_idx2 = load_le16(p + 4);
    if (net_idx1 == net_idx2) {
        bt_mesh_lib_log_error("Values of bridge net_idx or address shall be different!");
        return -22;
    }

    const uint16_t addr1 = load_le16(p + 6);
    const uint16_t addr2 = load_le16(p + 8);
    if (addr1 == addr2) {
        bt_mesh_lib_log_error("Values of bridge net_idx or address shall be different!");
        return -22;
    }

    if ((net_idx1 | net_idx2) >= 0x1000u) {
        bt_mesh_lib_log_error("Invalid Bridge NetKeyIndex");
        return -22;
    }

    if (addr1 == 0 || addr1 >= 0x8000u) {
        bt_mesh_lib_log_error("The address1 shall be a unicast address");
        return -22;
    }

    if (directions == 1) {
        if (addr2 == 0 || addr2 == 0xffffu) {
            bt_mesh_lib_log_error("Invalid address 0x%04x when direction is 0x01",
                                  (unsigned int)addr2);
            return -22;
        }
    } else if (addr2 == 0 || addr2 >= 0x8000u) {
        bt_mesh_lib_log_error("Invalid address 0x%04x when direction is 0x02",
                              (unsigned int)addr2);
        return -22;
    }

    struct {
        struct net_buf_simple buf;
        uint8_t data[14];
    } msg;

    msg.buf.data = msg.data;
    msg.buf.len = 0;
    msg.buf.size = sizeof msg.data;
    msg.buf.__buf = msg.data;

    bt_mesh_ext_model_msg_init(&msg.buf, 0x80b4u);
    bt_mesh_ext_buf_simple_add_u8(&msg.buf, p[0]);
    bt_mesh_ext_key_idx_pack(&msg.buf, load_le16(p + 2), load_le16(p + 4));
    bt_mesh_ext_buf_simple_add_le16(&msg.buf, load_le16(p + 6));
    bt_mesh_ext_buf_simple_add_le16(&msg.buf, load_le16(p + 8));

    return bt_mesh_ext_client_send_msg(client, &msg.buf, true, w60_brc_cli_timeout_handler);
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct mesh_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *storage;
};

_Static_assert(sizeof(void *) == 4, "requires ILP32");
_Static_assert(offsetof(struct mesh_buf_simple, len) == 4, "buffer ABI");
_Static_assert(offsetof(struct mesh_buf_simple, size) == 6, "buffer ABI");
_Static_assert(offsetof(struct mesh_buf_simple, storage) == 8, "buffer ABI");
_Static_assert(sizeof(struct mesh_buf_simple) == 12, "buffer ABI");

struct k_work;

extern void bt_mesh_ext_model_msg_init(struct mesh_buf_simple *, uint32_t);
extern void bt_mesh_ext_key_idx_pack(struct mesh_buf_simple *, uint16_t,
                                    uint16_t);
extern void bt_mesh_ext_buf_simple_add_le16(struct mesh_buf_simple *, uint16_t);
extern int bt_mesh_ext_client_send_msg(void *, struct mesh_buf_simple *, bool,
                                       void (*)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *, ...);

/*
 * Expose these symbols from brc_cli.c.o when linking the replacement.
 * The supplied disassembly gives the relocation targets, but not the
 * diagnostic strings or the implementation of the timeout callback.
 */
extern void w60_brc_cli_timeout_handler(struct k_work *);

static uint16_t load_halfword(const unsigned char *src)
{
    uint16_t value;
    memcpy(&value, src, sizeof(value));
    return value;
}

int bt_mesh_bridging_table_remove(void *client, const void *params)
{
    if (client == NULL || params == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    const unsigned char *p = params;
    uint16_t key1 = load_halfword(p);
    uint16_t key2 = load_halfword(p + 2);

    if (key1 == key2) {
        bt_mesh_lib_log_error("Values of bridge net_idx or address shall be different!");
        return -22;
    }

    uint16_t addr1 = load_halfword(p + 4);
    uint16_t addr2 = load_halfword(p + 6);

    if (addr1 == addr2) {
        bt_mesh_lib_log_error("Values of bridge net_idx or address shall be different!");
        return -22;
    }
    if ((key1 | key2) >= 0x1000) {
        bt_mesh_lib_log_error("Invalid Bridge NetKeyIndex");
        return -22;
    }
    if (addr1 >= 0x8000) {
        bt_mesh_lib_log_error("Invalid Bridge Address1 0x%04x", (int)addr1);
        return -22;
    }
    if (addr2 == UINT16_MAX) {
        bt_mesh_lib_log_error("Invalid Bridge Address2 0x%04x", addr2);
        return -22;
    }

    _Alignas(16) uint8_t storage[13];
    struct mesh_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .storage = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, 0x80b5);
    key2 = load_halfword(p + 2);
    key1 = load_halfword(p);
    bt_mesh_ext_key_idx_pack(&msg, key1, key2);
    bt_mesh_ext_buf_simple_add_le16(&msg, load_halfword(p + 4));
    bt_mesh_ext_buf_simple_add_le16(&msg, load_halfword(p + 6));
    return bt_mesh_ext_client_send_msg(client, &msg, true, w60_brc_cli_timeout_handler);
}

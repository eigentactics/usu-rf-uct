/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * RV32 ILP32 ABI declarations. If brc_server_lock or brc_srv is local
 * to the archive member, the replacement must be linked against the
 * original storage exposed under these names.
 */
extern void *brc_server_lock;
extern void *brc_srv;

extern void bt_mesh_ext_mutex_lock(void *lock);
extern void bt_mesh_ext_mutex_unlock(void *lock);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_net_rx_get_sub(void *rx);
extern uint32_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern uint32_t bt_mesh_ext_net_rx_get_addr(void *rx);
extern uint32_t bt_mesh_ext_net_rx_get_recv_dst(void *rx);
extern void bt_mesh_lib_log_debug(const char *format, ...);

/*
 * The disassembly identifies the format by relocation but does not
 * include its bytes. Expose the original .LC36 under this name when
 * linking; a guessed format would not preserve the logging call.
 */

typedef unsigned char *(*bridge_entry_get_fn)(void *server, uint8_t index);
typedef void (*bridge_match_fn)(void *sub, uint16_t other_net_idx);

static uint16_t load_u16(const void *base, size_t offset)
{
    uint16_t value;
    memcpy(&value, (const unsigned char *)base + offset, sizeof value);
    return value;
}

static int addresses_match(void *rx, const unsigned char *entry,
                           size_t src_offset, size_t dst_offset)
{
    uint32_t src = bt_mesh_ext_net_rx_get_addr(rx);
    if (src != load_u16(entry, src_offset))
        return 0;

    uint32_t dst = bt_mesh_ext_net_rx_get_recv_dst(rx);
    return dst == load_u16(entry, dst_offset);
}

void *bt_mesh_find_bridge_table_entry(void *rx)
{
    unsigned char *result = NULL;

    bt_mesh_ext_mutex_lock(brc_server_lock);

    for (unsigned int i = 0;
         i < load_u16(bt_mesh_ext_config_get(), 20);
         ++i) {
        const unsigned char *funcs = bt_mesh_ext_funcs_get();
        bridge_entry_get_fn get_entry;
        memcpy(&get_entry, funcs + 668, sizeof get_entry);

        unsigned char *entry = get_entry(brc_srv, (uint8_t)i);
        if (entry[0] == 0)
            continue;

        unsigned int middle = entry[2];
        uint16_t net1 = (uint16_t)(entry[1] | ((middle & 0x0fu) << 8));
        uint16_t net2 = (uint16_t)((middle | ((unsigned int)entry[3] << 8)) >> 4);
        void *sub = bt_mesh_ext_net_rx_get_sub(rx);
        uint16_t other_net_idx;

        /* Test reverse first; a failed reverse test retries the net-index getter. */
        if (entry[0] == 2 &&
            bt_mesh_ext_sub_get_net_idx(sub) == net2 &&
            addresses_match(rx, entry, 6, 4)) {
            other_net_idx = net1;
        } else if (bt_mesh_ext_sub_get_net_idx(sub) == net1 &&
                   addresses_match(rx, entry, 4, 6)) {
            other_net_idx = net2;
        } else {
            continue;
        }

        funcs = bt_mesh_ext_funcs_get();
        bridge_match_fn on_match;
        memcpy(&on_match, funcs + 664, sizeof on_match);
        on_match(sub, other_net_idx);
        bt_mesh_lib_log_debug("Find the entry %d need change key in the bridge table", i);

        result = entry;
        break;
    }

    bt_mesh_ext_mutex_unlock(brc_server_lock);
    return result;
}

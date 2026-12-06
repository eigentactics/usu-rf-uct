/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

typedef const void *(*bridge_row_get_fn)(void *handle, uint8_t index);

/* Access the pinned SDK layouts without assuming their C struct types. */
typedef uint16_t abi_u16 __attribute__((__may_alias__));
typedef bridge_row_get_fn abi_row_get_fn __attribute__((__may_alias__));

extern void *volatile brc_srv;
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_get_directed_forwarding_state(uint16_t net_idx);

static uint16_t bridge_row_limit(void)
{
    const unsigned char *config = bt_mesh_ext_config_get();
    return *(const volatile abi_u16 *)(config + 20);
}

bool bt_mesh_subnet_bridge_unicast_match(uint16_t unused_net_idx,
                                        uint16_t src, uint16_t dst,
                                        bool *out)
{
    (void)unused_net_idx;

    uint32_t index = 0;
    uint16_t limit = bridge_row_limit();

    while (index < limit) {
        const unsigned char *funcs = bt_mesh_ext_funcs_get();
        bridge_row_get_fn get_row =
            *(const volatile abi_row_get_fn *)(funcs + 668);
        void *handle = brc_srv;
        const volatile unsigned char *row = get_row(handle, (uint8_t)index);

        switch (row[0]) {
        case 0:
            goto next_row;
        case 1:
            if (*(const volatile abi_u16 *)(row + 4) != src)
                goto next_row;
            if (*(const volatile abi_u16 *)(row + 6) != dst)
                goto next_row;
            break;
        case 2: {
            uint16_t left = *(const volatile abi_u16 *)(row + 4);
            uint16_t right = *(const volatile abi_u16 *)(row + 6);
            if (!((left == src && right == dst) ||
                  (left == dst && right == src)))
                goto next_row;
            break;
        }
        default:
            break;
        }

        uint16_t middle = row[2];
        uint16_t low = row[1];
        uint16_t high = row[3];
        uint16_t net_idx1 = (uint16_t)(((middle & 0x0fu) << 8) | low);
        uint16_t net_idx2 = (uint16_t)(((high << 8) | middle) >> 4);

        if (bt_mesh_get_directed_forwarding_state(net_idx1) != 0 ||
            bt_mesh_get_directed_forwarding_state(net_idx2) != 0) {
            if (out != 0)
                *out = false;
            return true;
        }

    next_row:
        limit = bridge_row_limit();
        ++index;
    }

    return false;
}

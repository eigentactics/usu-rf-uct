/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly does not include the contents of .LC2 or .LC3.
 * Define PRB_LC2 and PRB_LC3 as the original string literals, or make
 * the original constants available to this object under those labels.
 */
#ifndef PRB_LC2
static const char prb_lc2[] = "Invalid MPB NetKeyIndex 0x%04x";
#define PRB_LC2 prb_lc2
#endif

#ifndef PRB_LC3
static const char prb_lc3[] = "Invalid private_node_id 0x%02x";
#define PRB_LC3 prb_lc3
#endif

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);

/* Machine-level declarations: each exit forwards the final callee's a0. */
extern uintptr_t prb_client_recv(void *model, void *ctx, void *status,
                                 unsigned int len);
extern uintptr_t bt_mesh_lib_log_error(const char *format, ...);

uintptr_t private_node_identity_status(void *model, void *ctx, void *buf)
{
    _Alignas(4) uint8_t status[6] = {0};
    uint16_t net_idx;
    uint8_t identity;

    status[0] = bt_mesh_ext_buf_simple_pull_u8(buf);
    net_idx = bt_mesh_ext_buf_simple_pull_le16(buf);
    status[2] = (uint8_t)net_idx;
    status[3] = (uint8_t)(net_idx >> 8);

    if (net_idx >= 0x1000u)
        return bt_mesh_lib_log_error("Invalid MPB NetKeyIndex 0x%04x", (int)net_idx);

    identity = bt_mesh_ext_buf_simple_pull_u8(buf);
    status[4] = identity;

    if (identity > 2u)
        return bt_mesh_lib_log_error("Invalid private_node_id 0x%02x", (int)identity);

    return prb_client_recv(model, ctx, status, sizeof status);
}

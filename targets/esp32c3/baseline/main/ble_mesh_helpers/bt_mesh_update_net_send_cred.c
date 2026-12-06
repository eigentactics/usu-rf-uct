/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly does not include the contents of .LC0, .LC1, or .LC2.
 * For exact logging behavior, supply these three symbols with the original
 * NUL-terminated strings from net.c.o. The original .LC labels are local to
 * that object and cannot be linked by name from this translation unit.
 */

/* Use full RV32 register values where the routine forwards or returns a0. */
extern uint32_t bt_mesh_ext_net_tx_get_addr(void *tx);
extern uint32_t bt_mesh_ext_net_tx_get_src(void *tx);
extern void *bt_mesh_ext_net_tx_get_sub(void *tx);
extern uint32_t bt_mesh_ext_net_tx_get_send_tag(void *tx);
extern uintptr_t bt_mesh_tag_immutable_cred(uint32_t tag);
extern uintptr_t bt_mesh_tag_use_directed(uint32_t tag);
extern const void *bt_mesh_ext_funcs_get(void);
extern const unsigned char *bt_mesh_find_forwarding_table_entry(
    void *sub, uint32_t src, uint32_t dst, uint32_t arg3,
    uint32_t arg4, unsigned char *alternate);
extern uintptr_t bt_mesh_ext_net_tx_set_send_cred(void *tx, uint32_t cred);
extern void bt_mesh_lib_log_info(const char *format, ...);
extern void bt_mesh_lib_log_warn(const char *format, ...);

typedef uintptr_t (*sub_callback_t)(void *sub);
typedef sub_callback_t alias_callback_t __attribute__((__may_alias__));
typedef uint16_t alias_u16_t __attribute__((__may_alias__));

uintptr_t bt_mesh_update_net_send_cred(void *tx, unsigned char *out)
{
    unsigned char alternate = 0;
    uint32_t dst = bt_mesh_ext_net_tx_get_addr(tx);
    uint32_t src = bt_mesh_ext_net_tx_get_src(tx);
    void *sub = bt_mesh_ext_net_tx_get_sub(tx);

    uintptr_t result =
        bt_mesh_tag_immutable_cred(bt_mesh_ext_net_tx_get_send_tag(tx));
    if (result != 0)
        return result;

    result = bt_mesh_tag_use_directed(bt_mesh_ext_net_tx_get_send_tag(tx));
    if (result == 0)
        return result;

    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    sub_callback_t callback = *(const alias_callback_t *)(funcs + 360);
    result = callback(sub);
    if (result != 1)
        return result;

    const unsigned char *entry =
        bt_mesh_find_forwarding_table_entry(sub, src, dst, 1, 0, &alternate);
    if (entry == 0)
        return 0;

    uint32_t dst_low = dst & UINT32_C(0xffff);
    if ((dst_low == 0 || dst_low >= UINT32_C(0x8000)) &&
        (entry[16] & 4u) != 0)
        return (uintptr_t)entry;

    bt_mesh_lib_log_info("Path from 0x%04x to 0x%04x exists", src, dst);

    unsigned int bits =
        *(const alias_u16_t *)(entry + (alternate ? 54 : 52)) & 3u;
    *out = (unsigned char)bits;

    if (bits == 0) {
        bt_mesh_lib_log_warn("No bearer found for directed forwarding");
        return bt_mesh_ext_net_tx_set_send_cred(tx, 0);
    }

    bt_mesh_lib_log_info("Use bearer 0x%02x for directed forwarding", (int)bits);
    return bt_mesh_ext_net_tx_set_send_cred(tx, 2);
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * ESP32-C3 RV32 ILP32 ABI. Scalar results are declared as 32-bit words
 * to preserve the value in a0 at every exit, including the tail calls.
 * These declarations describe the binary interface, not SDK prototypes.
 */
typedef uint32_t rv_word;
typedef rv_word (*directed_check_slot)(void *)
    __attribute__((__may_alias__));
typedef uint16_t entry_halfword __attribute__((__may_alias__));

extern const void *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_net_tx_get_sub(void *tx);
extern rv_word bt_mesh_ext_net_tx_get_send_cred(void *tx);
extern rv_word bt_mesh_ext_net_tx_get_addr(void *tx);
extern rv_word bt_mesh_ext_net_tx_get_send_ttl(void *tx);
extern rv_word bt_mesh_ext_net_tx_get_send_tag(void *tx);
extern rv_word bt_mesh_ext_net_tx_get_src(void *tx);
extern rv_word bt_mesh_ext_net_tx_set_send_tag(void *tx, rv_word tag);
extern rv_word bt_mesh_tag_use_directed(rv_word tag);

extern void *bt_mesh_find_path_origin_fsm(void *sub, rv_word dst);
extern rv_word bt_mesh_path_origin_fsm_path_needed(void *fsm);
extern const void *bt_mesh_find_forwarding_table_entry(
    void *sub, rv_word src, rv_word dst, rv_word directed, rv_word flags,
    void *out_fixed);
extern rv_word bt_mesh_create_path_origin_fsm(
    void *sub, rv_word dst, rv_word arg2, rv_word arg3);

extern rv_word bt_mesh_lib_log_info(const char *format, ...);
extern rv_word bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly gives relocations to .LC2, .LC3, and .LC4, but not
 * their bytes. Exact logging requires definitions of these three arrays
 * containing the corresponding original NUL-terminated strings.
 */

rv_word bt_mesh_is_directed_path_needed(void *tx)
{
    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    directed_check_slot check =
        *(const volatile directed_check_slot *)(funcs + 360);
    void *sub = bt_mesh_ext_net_tx_get_sub(tx);
    rv_word result = check(sub);
    if (result != 1u)
        return result;

    result = bt_mesh_ext_net_tx_get_send_cred(tx);
    if (result == 1u)
        return result;

    result = bt_mesh_ext_net_tx_get_addr(tx);
    if (result == 0xffffu)
        return result;

    result = bt_mesh_ext_net_tx_get_addr(tx);
    if (result == 0xfffeu)
        return result;

    result = bt_mesh_ext_net_tx_get_send_ttl(tx);
    if (result <= 1u)
        return result;

    rv_word tag = bt_mesh_ext_net_tx_get_send_tag(tx);
    result = bt_mesh_tag_use_directed(tag);
    if (result == 0u)
        return result;

    tag = bt_mesh_ext_net_tx_get_send_tag(tx);
    rv_word dst = bt_mesh_ext_net_tx_get_addr(tx);
    rv_word src = bt_mesh_ext_net_tx_get_src(tx);
    sub = bt_mesh_ext_net_tx_get_sub(tx);

    void *fsm = bt_mesh_find_path_origin_fsm(sub, dst);
    if (fsm != 0) {
        bt_mesh_lib_log_info("Path Origin State Machine exists, dst 0x%04x", (unsigned int)dst);
        return bt_mesh_path_origin_fsm_path_needed(fsm);
    }

    const unsigned char *entry =
        bt_mesh_find_forwarding_table_entry(sub, src, dst, 1u, 0u, (void *)0);
    if (entry != 0) {
        unsigned int field36 = *(const volatile entry_halfword *)(entry + 36);
        unsigned int field24 = *(const volatile entry_halfword *)(entry + 24);
        return bt_mesh_lib_log_info("Forward table entry exists, origin 0x%04x, target 0x%04x", field24, field36);
    }

    result = bt_mesh_create_path_origin_fsm(sub, dst, 0u, 0u);
    if (result == 0u)
        return result;

    bt_mesh_lib_log_error("Failed to create path origin fsm, src 0x%04x, dst 0x%04x",
                          (unsigned int)src, (unsigned int)dst);
    return bt_mesh_ext_net_tx_set_send_tag(tx, (tag | 2u) & 0xffu);
}

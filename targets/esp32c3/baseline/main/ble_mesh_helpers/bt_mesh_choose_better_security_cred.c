/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * This translation unit models the RV32 ABI. The word-sized return type
 * preserves a0 on every exit, including exits through a tail-called setter.
 */
_Static_assert(sizeof(void *) == 4 && sizeof(uintptr_t) == 4,
               "This implementation requires RV32 ILP32");

extern uint32_t bt_mesh_ext_net_tx_get_send_cred(void *tx);
extern uint32_t bt_mesh_ext_net_tx_get_send_tag(void *tx);
extern uint32_t bt_mesh_ext_net_tx_get_net_idx(void *tx);
extern uint32_t bt_mesh_ext_net_tx_get_addr(void *tx);
extern uint32_t bt_mesh_tag_immutable_cred(uint32_t tag);
extern uint32_t use_friend_cred(uint32_t net_idx, uint32_t addr);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_net_tx_set_send_cred(void *tx, uint32_t cred);
extern uint32_t bt_mesh_ext_net_tx_set_send_tag(void *tx, uint8_t tag);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

/*
 * Bind these symbols to the NUL-terminated bytes at .LC0 and .LC1 in
 * access.c.o, respectively. The supplied disassembly identifies those
 * constants but does not contain their bytes.
 */

typedef uint32_t config_word_t __attribute__((__may_alias__));
typedef uint32_t (*friend_check_t)(uint32_t, uint32_t)
    __attribute__((__may_alias__));
typedef uint32_t (*addr_getter_t)(void)
    __attribute__((__may_alias__));

static uint32_t read_config_word(const void *cfg)
{
    return *(const volatile config_word_t *)cfg;
}

uint32_t bt_mesh_choose_better_security_cred(void *tx)
{
    const uint32_t cred = bt_mesh_ext_net_tx_get_send_cred(tx);
    const uint32_t tag = bt_mesh_ext_net_tx_get_send_tag(tx);
    const uint32_t net_idx = bt_mesh_ext_net_tx_get_net_idx(tx);
    const uint32_t addr = bt_mesh_ext_net_tx_get_addr(tx);

    uint32_t result = bt_mesh_tag_immutable_cred(tag);
    if (result != 0)
        return result;

    if (cred > 2) {
        bt_mesh_lib_log_info("Use managed flooding security credentials");
        return bt_mesh_ext_net_tx_set_send_cred(tx, 0);
    }

    if (cred == 1) {
        result = use_friend_cred(net_idx, addr);
        if (result != 0)
            return result;

        bt_mesh_lib_log_info("Use managed flooding security credentials");
        bt_mesh_ext_net_tx_set_send_cred(tx, 0);
        return bt_mesh_ext_net_tx_set_send_tag(tx, (uint8_t)(tag | 2u));
    }

    const void *cfg = bt_mesh_ext_config_get();
    uint32_t flags = read_config_word(cfg);
    const uint32_t addr_low = addr & UINT32_C(0xffff);
    const int positive_addr = addr_low != 0 && addr_low < UINT32_C(0x8000);

    if (flags & (UINT32_C(1) << 14)) {
        if (!positive_addr) {
            cfg = bt_mesh_ext_config_get();
            result = (uint32_t)(uintptr_t)cfg;
            goto fallback;
        }

        const unsigned char *funcs = bt_mesh_ext_funcs_get();
        const friend_check_t check = *(const friend_check_t *)(funcs + 256);
        result = check(net_idx, addr);
        if (result != 0) {
            bt_mesh_lib_log_info("Use friendship security credentials");
            bt_mesh_ext_net_tx_set_send_cred(tx, 1);
            return bt_mesh_ext_net_tx_set_send_tag(tx, (uint8_t)(tag | 2u));
        }

        cfg = bt_mesh_ext_config_get();
        result = (uint32_t)(uintptr_t)cfg;
        flags = read_config_word(cfg);
        if (!(flags & (UINT32_C(1) << 15)))
            goto fallback;
    } else {
        cfg = bt_mesh_ext_config_get();
        result = (uint32_t)(uintptr_t)cfg;
        flags = read_config_word(cfg);
        if (!positive_addr || !(flags & (UINT32_C(1) << 15)))
            goto fallback;
    }

    {
        const unsigned char *funcs = bt_mesh_ext_funcs_get();
        const addr_getter_t get_addr = *(const addr_getter_t *)(funcs + 276);
        result = get_addr();
        if (result != addr)
            goto fallback;

        const uint32_t current_tag = bt_mesh_ext_net_tx_get_send_tag(tx);
        result = bt_mesh_tag_immutable_cred(current_tag);
        if (result != 0)
            goto fallback;

        bt_mesh_ext_net_tx_set_send_cred(tx, 1);
        return bt_mesh_ext_net_tx_set_send_tag(tx, (uint8_t)(tag | 2u));
    }

fallback:
    if (cred != 2)
        return result;

    cfg = bt_mesh_ext_config_get();
    flags = read_config_word(cfg);
    if (flags & (UINT32_C(1) << 21))
        return (uint32_t)(uintptr_t)cfg;

    bt_mesh_lib_log_info("Use managed flooding security credentials");
    bt_mesh_ext_net_tx_set_send_cred(tx, 0);
    return bt_mesh_ext_net_tx_set_send_tag(tx, (uint8_t)(tag | cred));
}

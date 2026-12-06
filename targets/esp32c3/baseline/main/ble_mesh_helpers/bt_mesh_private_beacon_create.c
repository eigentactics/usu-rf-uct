/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t __attribute__((__may_alias__)) alias_u16;

extern uint32_t bt_mesh_ext_net_flags(void *sub);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(void *buf, uint32_t val);
extern uint32_t bt_mesh_ext_sub_get_kr_flag(void *sub);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_private_beacon_update_random(void *sub);
extern uint8_t *bt_mesh_ext_buf_simple_add_mem(void *buf, const void *mem, uint32_t len);
extern uint32_t bt_mesh_ext_net_get_iv_index(void);
extern void bt_mesh_ext_buf_simple_add_be32(void *buf, uint32_t val);
extern int bt_mesh_private_beacon_obfuscate(uint8_t *payload, const void *key);
extern uint32_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern uint32_t bt_mesh_update_interval_state_get(void);
extern const char *bt_hex(const void *buf, size_t len);
extern int bt_mesh_lib_log_debug(const char *fmt, ...);
extern int bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_private_beacon_create(void *sub, uint8_t *buf)
{
    uint32_t flags = bt_mesh_ext_net_flags(sub);
    uint32_t kr;
    const void *key;
    const void *rand_ptr;
    uint8_t *payload;
    uint32_t iv_index;
    uint32_t net_idx;
    const uint8_t *funcs;
    uint32_t (*get_flags)(void *);
    uint32_t (*get_iv_parity)(void *);
    const void *(*get_key)(void *, uint32_t);
    const void *(*get_random)(void *);
    void (*set_flags)(void *, uint32_t);
    void (*set_iv_parity)(void *, uint32_t);

    bt_mesh_ext_buf_simple_add_u8(buf, 2u);
    kr = bt_mesh_ext_sub_get_kr_flag(sub);
    funcs = bt_mesh_ext_funcs_get();
    get_key = *(const void *(* const *)(void *, uint32_t))(funcs + 656);
    key = get_key(sub, kr ? 1u : 0u);

    funcs = bt_mesh_ext_funcs_get();
    get_flags = *(uint32_t (* const *)(void *))(funcs + 632);
    if (get_flags(sub) != flags) {
        bt_mesh_private_beacon_update_random(sub);
    } else {
        uint32_t parity = bt_mesh_ext_net_get_iv_index() & 1u;
        funcs = bt_mesh_ext_funcs_get();
        get_iv_parity = *(uint32_t (* const *)(void *))(funcs + 640);
        if (get_iv_parity(sub) != parity || bt_mesh_update_interval_state_get() == 0u) {
            bt_mesh_private_beacon_update_random(sub);
        }
    }

    funcs = bt_mesh_ext_funcs_get();
    get_random = *(const void *(* const *)(void *))(funcs + 648);
    rand_ptr = get_random(sub);
    payload = bt_mesh_ext_buf_simple_add_mem(buf, rand_ptr, 13u);
    bt_mesh_ext_buf_simple_add_u8(buf, flags);
    iv_index = bt_mesh_ext_net_get_iv_index();
    bt_mesh_ext_buf_simple_add_be32(buf, iv_index);

    if (bt_mesh_private_beacon_obfuscate(payload, key) != 0) {
        return bt_mesh_lib_log_error("Failed to generate private beacon");
    }

    *(alias_u16 *)(buf + 4) = (uint16_t)(*(alias_u16 *)(buf + 4) + 8u);

    funcs = bt_mesh_ext_funcs_get();
    set_flags = *(void (* const *)(void *, uint32_t))(funcs + 636);
    set_flags(sub, flags);

    funcs = bt_mesh_ext_funcs_get();
    set_iv_parity = *(void (* const *)(void *, uint32_t))(funcs + 644);
    iv_index = bt_mesh_ext_net_get_iv_index();
    set_iv_parity(sub, iv_index & 1u);

    net_idx = bt_mesh_ext_sub_get_net_idx(sub);
    iv_index = bt_mesh_ext_net_get_iv_index();
    bt_mesh_lib_log_debug("MPB: net_idx 0x%03x iv_index 0x%08lx flags 0x%02x", net_idx, iv_index, flags);
    return bt_mesh_lib_log_debug("MPB: Authentication tag %s", bt_hex(payload + 18, 8u));
}

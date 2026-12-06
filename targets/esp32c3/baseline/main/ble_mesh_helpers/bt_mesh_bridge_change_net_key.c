/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef uint16_t mesh_u16_alias __attribute__((__may_alias__));
typedef uint32_t mesh_u32_alias __attribute__((__may_alias__));

typedef const uint8_t *(*mesh_key_fn)(void *subnet, uint32_t kr_flag);
typedef uint8_t (*mesh_nid_fn)(void *subnet, uint32_t kr_flag);

struct __attribute__((__may_alias__)) mesh_ext_funcs_layout {
    unsigned char reserved[348];
    mesh_nid_fn nid;
    mesh_key_fn enc;
    mesh_key_fn privacy;
};

_Static_assert(sizeof(void *) == 4, "Requires RV32 ILP32");
_Static_assert(offsetof(struct mesh_ext_funcs_layout, nid) == 348, "NID slot");
_Static_assert(offsetof(struct mesh_ext_funcs_layout, enc) == 352, "Encryption slot");
_Static_assert(offsetof(struct mesh_ext_funcs_layout, privacy) == 356, "Privacy slot");

extern const void *bt_mesh_find_bridge_table_entry(void *rx);
extern uint16_t bt_mesh_ext_net_rx_get_addr(void *rx);
extern void *bt_mesh_ext_subnet_get(uint16_t net_idx);
extern const void *bt_mesh_ext_config_get(void);
extern uint16_t bt_mesh_ext_sub_get_net_idx(void *subnet);
extern uint32_t bt_mesh_get_directed_forwarding_state(uint16_t net_idx);
extern uint32_t bt_mesh_ext_sub_get_kr_flag(void *subnet);
extern const uint8_t *bt_mesh_ext_sub_get_keys_enc(void *subnet, uint32_t kr_flag);
extern const uint8_t *bt_mesh_ext_sub_get_keys_privacy(void *subnet, uint32_t kr_flag);
extern uint8_t bt_mesh_ext_sub_get_keys_nid(void *subnet, uint32_t kr_flag);
extern const volatile struct mesh_ext_funcs_layout *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly gives only a relocation to .LC37, not the string bytes.
 * Supply this symbol at link time with the exact NUL-terminated .LC37
 * contents from brc_srv.c.o.
 */

bool bt_mesh_bridge_change_net_key(void *rx,
                                  const uint8_t **enc,
                                  const uint8_t **privacy,
                                  uint8_t *nid,
                                  uint32_t mode)
{
    const volatile unsigned char *entry = bt_mesh_find_bridge_table_entry(rx);
    if (entry == NULL)
        return false;

    const uint32_t byte2 = entry[2];
    const uint32_t byte3 = entry[3];
    const uint32_t byte1 = entry[1];
    const uint16_t rx_addr = bt_mesh_ext_net_rx_get_addr(rx);
    const uint16_t entry_addr = *(const volatile mesh_u16_alias *)(entry + 4);
    const uint16_t net_idx = entry_addr == rx_addr
        ? (uint16_t)(((byte3 << 8) | byte2) >> 4)
        : (uint16_t)(((byte2 << 8) | byte1) & UINT32_C(0xfff));

    void *subnet = bt_mesh_ext_subnet_get(net_idx);
    if (subnet == NULL) {
        bt_mesh_lib_log_error("Subnet 0x%04x not exists", (int)net_idx);
        return false;
    }

    const volatile mesh_u32_alias *config = bt_mesh_ext_config_get();
    if ((*config & (UINT32_C(1) << 21)) != 0) {
        const uint16_t subnet_idx = bt_mesh_ext_sub_get_net_idx(subnet);
        const uint32_t state = bt_mesh_get_directed_forwarding_state(subnet_idx);
        if (state == 1 && mode == 2) {
            mesh_key_fn get_enc = bt_mesh_ext_funcs_get()->enc;
            uint32_t kr_flag = bt_mesh_ext_sub_get_kr_flag(subnet);
            *enc = get_enc(subnet, kr_flag);

            mesh_key_fn get_privacy = bt_mesh_ext_funcs_get()->privacy;
            kr_flag = bt_mesh_ext_sub_get_kr_flag(subnet);
            *privacy = get_privacy(subnet, kr_flag);

            mesh_nid_fn get_nid = bt_mesh_ext_funcs_get()->nid;
            kr_flag = bt_mesh_ext_sub_get_kr_flag(subnet);
            *nid = get_nid(subnet, kr_flag);
            return true;
        }
    }

    uint32_t kr_flag = bt_mesh_ext_sub_get_kr_flag(subnet);
    *enc = bt_mesh_ext_sub_get_keys_enc(subnet, kr_flag);

    kr_flag = bt_mesh_ext_sub_get_kr_flag(subnet);
    *privacy = bt_mesh_ext_sub_get_keys_privacy(subnet, kr_flag);

    kr_flag = bt_mesh_ext_sub_get_kr_flag(subnet);
    *nid = bt_mesh_ext_sub_get_keys_nid(subnet, kr_flag);

    return true;
}

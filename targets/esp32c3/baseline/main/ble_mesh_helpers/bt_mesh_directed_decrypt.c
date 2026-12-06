/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The listing does not contain the bytes of .LC3. To preserve the debug
 * call, make the original format string available at link time. If the
 * local symbol is exported under a different name, define
 * BT_MESH_DIRECTED_DECRYPT_LOG_LABEL to that assembler name as a string.
 */
#ifndef BT_MESH_DIRECTED_DECRYPT_LOG_LABEL
#define BT_MESH_DIRECTED_DECRYPT_LOG_LABEL ".LC3"
#endif

extern const char directed_decrypt_log_format[]
    __asm__(BT_MESH_DIRECTED_DECRYPT_LOG_LABEL);

/* Types at the RV32 ABI boundary; uintptr_t carries opaque register values. */
typedef uintptr_t (*directed_getter_t)(void *sub, unsigned key_slot);

struct __attribute__((__may_alias__)) directed_ext_funcs {
    unsigned char reserved[348];
    directed_getter_t nid;
    directed_getter_t encryption_key;
    directed_getter_t privacy_key;
};

_Static_assert(sizeof(uintptr_t) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct directed_ext_funcs, nid) == 348,
               "incorrect NID callback offset");
_Static_assert(offsetof(struct directed_ext_funcs, encryption_key) == 352,
               "incorrect encryption key callback offset");
_Static_assert(offsetof(struct directed_ext_funcs, privacy_key) == 356,
               "incorrect privacy key callback offset");

extern uintptr_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern uintptr_t bt_mesh_ext_sub_get_kr_phase(void *sub);
extern void bt_mesh_lib_log_debug(const char *format, ...);
extern const struct directed_ext_funcs *bt_mesh_ext_funcs_get(void);
extern int bt_mesh_ext_net_pdu_decrypt(void *sub, uintptr_t encryption_key,
                                      uintptr_t privacy_key,
                                      const unsigned char *pdu,
                                      uintptr_t arg2, void *rx,
                                      uintptr_t arg4);
extern void bt_mesh_ext_net_rx_set_new_key(void *rx, unsigned new_key);

static int decrypt_with_slot(void *sub, const unsigned char *pdu,
                             uintptr_t arg2, void *rx, uintptr_t arg4,
                             unsigned slot)
{
    uintptr_t encryption_key =
        bt_mesh_ext_funcs_get()->encryption_key(sub, slot);
    uintptr_t privacy_key =
        bt_mesh_ext_funcs_get()->privacy_key(sub, slot);

    return bt_mesh_ext_net_pdu_decrypt(sub, encryption_key, privacy_key,
                                       pdu, arg2, rx, arg4);
}

int bt_mesh_directed_decrypt(void *sub, const unsigned char *pdu,
                             uintptr_t arg2, void *rx, uintptr_t arg4)
{
    const volatile unsigned char *first_byte = pdu;
    unsigned nid = *first_byte & 0x7fu;
    uintptr_t net_idx = bt_mesh_ext_sub_get_net_idx(sub);

    bt_mesh_lib_log_debug("NID 0x%02x net_idx 0x%04x", nid, net_idx);

    nid = *first_byte & 0x7fu;
    if (bt_mesh_ext_funcs_get()->nid(sub, 0) == nid &&
        decrypt_with_slot(sub, pdu, arg2, rx, arg4, 0) == 0) {
        return 0;
    }

    if (bt_mesh_ext_sub_get_kr_phase(sub) == 0) {
        return -2;
    }

    nid = *first_byte & 0x7fu;
    if (bt_mesh_ext_funcs_get()->nid(sub, 1) != nid ||
        decrypt_with_slot(sub, pdu, arg2, rx, arg4, 1) != 0) {
        return -2;
    }

    bt_mesh_ext_net_rx_set_new_key(rx, 1);
    return 0;
}

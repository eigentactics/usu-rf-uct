/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef void *(*bridge_entry_at_fn)(void *table, uint8_t index);

typedef uint16_t config_count_t __attribute__((__may_alias__));
typedef bridge_entry_at_fn entry_slot_t __attribute__((__may_alias__));

extern void *volatile brc_server_lock;
extern void *volatile brc_srv;

extern void bt_mesh_ext_mutex_lock(void *lock);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_debug(const char *format, ...);

/*
 * The disassembly does not include the bytes of .LC24. The link must
 * resolve this reference to the original literal, exposing it if local.
 */
static const char bridge_delete_log_format[] = "Deleted the subnet bridge entry %d";

/* Model the final tail call by forwarding the RV32 a0 result unchanged. */
extern uintptr_t bt_mesh_ext_mutex_unlock(void *lock);

_Static_assert(sizeof(void *) == 4 && sizeof(bridge_entry_at_fn) == 4,
               "Requires the RV32 ILP32 ABI");

uintptr_t bt_mesh_delete_netkey_in_bridge_table(uint32_t netkey)
{
    bt_mesh_ext_mutex_lock(brc_server_lock);

    for (uint32_t i = 0; ; ++i) {
        const unsigned char *config = bt_mesh_ext_config_get();
        uint16_t count = *(const volatile config_count_t *)(config + 20);

        if (i >= count)
            break;

        const unsigned char *funcs = bt_mesh_ext_funcs_get();
        bridge_entry_at_fn entry_at =
            *(const volatile entry_slot_t *)(funcs + 668);
        volatile unsigned char *entry = entry_at(brc_srv, (uint8_t)i);

        if (entry[0] != 0) {
            uint32_t b2 = entry[2];
            uint32_t b3 = entry[3];
            uint32_t b1 = entry[1];
            uint32_t first = b1 | ((b2 & 0x0fu) << 8);
            uint32_t second = (b2 | (b3 << 8)) >> 4;

            if (first == netkey || second == netkey) {
                bt_mesh_lib_log_debug(bridge_delete_log_format, i);
                for (size_t j = 0; j < 8; ++j)
                    entry[j] = 0;
            }
        }
    }

    return bt_mesh_ext_mutex_unlock(brc_server_lock);
}

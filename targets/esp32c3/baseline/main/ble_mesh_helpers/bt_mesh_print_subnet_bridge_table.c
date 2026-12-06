/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly identifies the format strings but does not contain their
 * bytes. Bind .LC38 through .LC45 to the original strings in brc_srv.c.o.
 * If those labels or the two data symbols are local, expose them when
 * integrating this replacement. The declarations below do not supply them.
 */
static const char lc39[] = "* Bridge Table Entry: %d              *";
static const char lc40[] = "*        direction:   0x%02x          *";
static const char lc41[] = "*        netkey_idx1: 0x%04x          *";

extern void bt_mesh_lib_log_info(const char *format, ...);
extern void bt_mesh_ext_mutex_lock(void *lock);
extern void bt_mesh_ext_mutex_unlock(void *lock);
extern const unsigned char *bt_mesh_ext_config_get(void);
extern const unsigned char *bt_mesh_ext_funcs_get(void);

extern void *volatile brc_server_lock;
extern void *volatile brc_srv;

typedef uint16_t abi_u16 __attribute__((__may_alias__));
typedef const volatile unsigned char *(*entry_get_fn)(void *, uint8_t);
typedef entry_get_fn abi_entry_get_fn __attribute__((__may_alias__));

static inline uint16_t load_u16(const volatile unsigned char *p)
{
    return *(const volatile abi_u16 *)p;
}

int bt_mesh_print_subnet_bridge_table(void)
{
    bt_mesh_lib_log_info("*************Bridge Table*************");
    bt_mesh_ext_mutex_lock(brc_server_lock);

    unsigned int i = 0;
    unsigned int count = load_u16(bt_mesh_ext_config_get() + 20);

    while (i < count) {
        const unsigned char *funcs = bt_mesh_ext_funcs_get();
        entry_get_fn get_entry =
            *(const volatile abi_entry_get_fn *)(funcs + 668);
        const volatile unsigned char *entry = get_entry(brc_srv, (uint8_t)i);

        if (entry[0] != 0) {
            unsigned int b2 = entry[2];
            unsigned int b3 = entry[3];
            unsigned int b1 = entry[1];
            int net_idx1 = (int)(((b2 & 0x0fU) << 8) | b1);
            int net_idx2 = (int)(((b3 << 8) | b2) >> 4);

            bt_mesh_lib_log_info(lc39, i);
            bt_mesh_lib_log_info(lc40, (int)entry[0]);
            bt_mesh_lib_log_info(lc41, net_idx1);
            bt_mesh_lib_log_info("*        netkey_idx2: 0x%04x          *", net_idx2);
            bt_mesh_lib_log_info("*        address 1:   0x%04x          *", (int)load_u16(entry + 4));
            bt_mesh_lib_log_info("*        address 2:   0x%04x          *", (int)load_u16(entry + 6));
        }

        count = load_u16(bt_mesh_ext_config_get() + 20);
        ++i;
    }

    bt_mesh_ext_mutex_unlock(brc_server_lock);
    bt_mesh_lib_log_info("**************************************");
    return 0;
}

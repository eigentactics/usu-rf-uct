/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * RV32 ILP32 ABI reconstruction. The symbol declarations below describe
 * the arguments and results used at the machine-code call sites.
 *
 * The listing gives relocations for the log strings, but not their bytes.
 * At link time, bind the brc_remove_LC* symbols to the first byte of the
 * corresponding original strings. If any referenced object symbols are
 * local to the archive member, expose them to this translation unit as
 * well.
 *
 * The original leaves a0 from the final call unchanged on each path.
 * The int32_t results below preserve those register bits; they do not
 * imply that the original functions had an int32_t source-level result.
 */

static const char brc_remove_LC24[] = "Deleted the subnet bridge entry %d";

extern void *brc_server_lock;
extern void *brc_srv;

extern void bt_mesh_ext_key_idx_unpack(void *, uint16_t *, uint16_t *);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *);
extern void *bt_mesh_ext_subnet_get(uint16_t);
extern void bt_mesh_ext_mutex_lock(void *);
extern void bt_mesh_ext_mutex_unlock(void *);
extern const unsigned char *bt_mesh_ext_funcs_get(void);
extern const unsigned char *bt_mesh_ext_config_get(void);
extern int32_t bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_lib_log_warn(const char *, ...);
extern void bt_mesh_lib_log_debug(const char *, ...);
extern int32_t send_bridging_table_status(void *, void *, uint32_t, void *);

typedef unsigned char *(*entry_get_fn)(void *, uint8_t);
typedef int32_t (*notify_fn)(uint8_t, void *, void *, void *, uint32_t);

struct remove_status {
    uint16_t reserved;
    uint16_t net_idx1;
    uint16_t net_idx2;
    uint16_t addr1;
    uint16_t addr2;
};

struct remove_event {
    uint16_t net_idx1;
    uint16_t net_idx2;
    uint16_t addr1;
    uint16_t addr2;
    uint16_t reserved;
};

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4, "requires ILP32");
_Static_assert(sizeof(entry_get_fn) == 4 && sizeof(notify_fn) == 4,
               "requires 32-bit function pointers");
_Static_assert(sizeof(struct remove_status) == 10, "status layout");
_Static_assert(sizeof(struct remove_event) == 10, "event layout");

static uint16_t load_le16(const unsigned char *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

int32_t bridging_table_remove(void *model, void *ctx, void *buf)
{
    uint16_t net_idx1 = UINT16_MAX;
    uint16_t net_idx2 = UINT16_MAX;
    struct remove_status status = {0};
    struct remove_event event = {0};

    bt_mesh_ext_key_idx_unpack(buf, &net_idx1, &net_idx2);
    const uint16_t addr1 = bt_mesh_ext_buf_simple_pull_le16(buf);
    const uint16_t addr2 = bt_mesh_ext_buf_simple_pull_le16(buf);
    const uint16_t key1 = net_idx1;
    const uint16_t key2 = net_idx2;

    if (key1 == key2)
        return bt_mesh_lib_log_error("Values of bridge net_idx or address shall be different!");
    if (addr1 != 0 && addr1 == addr2)
        return bt_mesh_lib_log_error("Values of bridge address shall be different, except unassigned address");
    if ((addr1 & 0x8000u) != 0)
        return bt_mesh_lib_log_error("Invalid bridge address1 0x%04x", addr1);
    if (addr2 == UINT16_MAX)
        return bt_mesh_lib_log_error("Invalid bridge address2 0x%04x", addr2);

    status.net_idx1 = key1;
    status.net_idx2 = key2;
    status.addr1 = addr1;
    status.addr2 = addr2;

    if (!bt_mesh_ext_subnet_get(key1) ||
        !bt_mesh_ext_subnet_get(net_idx2)) {
        bt_mesh_lib_log_warn("Unknown bridge net_idx, idx1 0x%04x idx2 0x%04x", net_idx1, net_idx2);
        return send_bridging_table_status(model, ctx, 4, &status);
    }

    bt_mesh_ext_mutex_lock(brc_server_lock);

    for (uint16_t i = 0;
         i < load_le16(bt_mesh_ext_config_get() + 20);
         ++i) {
        const unsigned char *slot = bt_mesh_ext_funcs_get() + 668;
        entry_get_fn get_entry;
        unsigned char *repr = (unsigned char *)&get_entry;
        for (unsigned int j = 0; j < sizeof get_entry; ++j)
            repr[j] = slot[j];

        unsigned char *entry = get_entry(brc_srv, (uint8_t)i);
        if (entry[0] == 0)
            continue;

        const unsigned int b2 = entry[2];
        const unsigned int b3 = entry[3];
        const unsigned int b1 = entry[1];
        if ((b1 | ((b2 & 0x0fu) << 8)) != key1 ||
            ((b2 | (b3 << 8)) >> 4) != key2)
            continue;
        if (addr1 != 0 && load_le16(entry + 4) != addr1)
            continue;
        if (addr2 != 0 && load_le16(entry + 6) != addr2)
            continue;

        bt_mesh_lib_log_debug(brc_remove_LC24, i);
        volatile unsigned char *bytes = entry;
        for (unsigned int j = 0; j < 8; ++j)
            bytes[j] = 0;
    }

    bt_mesh_ext_mutex_unlock(brc_server_lock);
    (void)send_bridging_table_status(model, ctx, 0, &status);

    event.net_idx1 = net_idx1;
    event.net_idx2 = net_idx2;
    event.addr1 = addr1;
    event.addr2 = addr2;

    const unsigned char *slot = bt_mesh_ext_funcs_get() + 688;
    notify_fn notify;
    unsigned char *repr = (unsigned char *)&notify;
    for (unsigned int j = 0; j < sizeof notify; ++j)
        repr[j] = slot[j];

    const uint8_t event_id = bt_mesh_ext_config_get()[80];
    return notify(event_id, model, ctx, &event, 10);
}

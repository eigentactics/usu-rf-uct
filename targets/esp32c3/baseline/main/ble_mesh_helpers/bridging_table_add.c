/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * The listing identifies the original log strings but does not include their
 * contents. Link against those data symbols, exporting them from brc_srv.c.o
 * if they are local. The same applies to the server globals and status helper.
 * When linking the original member, omit its definition of bridging_table_add.
 */

static const char alloc_func_name[] = "df_bridge_node_solicitation";

extern unsigned char lock_storage[]   __asm__("brc_server_lock");
extern unsigned char server_storage[] __asm__("brc_srv");

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern void bt_mesh_ext_key_idx_unpack(void *buf, uint16_t *, uint16_t *);
extern void *bt_mesh_ext_subnet_get(uint16_t net_idx);
extern void bt_mesh_ext_mutex_lock(void *lock);
extern void bt_mesh_ext_mutex_unlock(void *lock);
extern const unsigned char *bt_mesh_ext_config_get(void);
extern const unsigned char *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern int bt_mesh_get_directed_forwarding_state(uint16_t net_idx);
extern int bt_mesh_dst_in_forwarding_table_entry(void *subnet, uint16_t dst);
extern int bt_mesh_start_directed_forwarding_solic(void *subnet,
                                                   uint16_t *dsts,
                                                   unsigned int count);

extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);

struct bridge_status_entry {
    uint8_t direction;
    uint8_t reserved;
    uint16_t net_idx1;
    uint16_t net_idx2;
    uint16_t addr1;
    uint16_t addr2;
};

extern void send_bridging_table_status(void *model, void *ctx,
                                      uint8_t status,
                                      struct bridge_status_entry *entry);

typedef unsigned char *(*slot_fn)(void *server, uint8_t index);
typedef void (*notify_fn)(uint8_t event, void *model, void *ctx,
                          struct bridge_status_entry *entry, size_t size);

_Static_assert(sizeof(void *) == 4, "requires RV32 ILP32");
_Static_assert(sizeof(slot_fn) == 4 && sizeof(notify_fn) == 4,
               "requires 32-bit function pointers");
_Static_assert(sizeof(struct bridge_status_entry) == 10 &&
               offsetof(struct bridge_status_entry, net_idx1) == 2 &&
               offsetof(struct bridge_status_entry, net_idx2) == 4 &&
               offsetof(struct bridge_status_entry, addr1) == 6 &&
               offsetof(struct bridge_status_entry, addr2) == 8,
               "unexpected bridge status entry layout");

static void *load_pointer(const unsigned char *p)
{
    void *value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint16_t load_u16(const unsigned char *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint32_t load_u32(const unsigned char *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_u16(unsigned char *p, uint16_t value)
{
    memcpy(p, &value, sizeof value);
}

static uint16_t table_capacity(void)
{
    return load_u16(bt_mesh_ext_config_get() + 20);
}

static unsigned char *table_slot(unsigned int index)
{
    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    slot_fn fn;
    memcpy(&fn, funcs + 668, sizeof fn);
    return fn(load_pointer(server_storage), (uint8_t)index);
}

static uint16_t slot_key1(const unsigned char *slot)
{
    return (uint16_t)(slot[1] | ((slot[2] & 0x0fU) << 8));
}

static uint16_t slot_key2(const unsigned char *slot)
{
    return (uint16_t)((slot[2] >> 4) | ((unsigned int)slot[3] << 4));
}

static void solicit_forwarding(uint16_t source)
{
    const unsigned int capacity = table_capacity();
    uint16_t *dsts = bt_mesh_ext_calloc(capacity * sizeof *dsts);
    unsigned int count = 0;
    uint16_t net_idx = 0;

    if (dsts == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", alloc_func_name);
        return;
    }

    for (unsigned int i = 0; i < capacity; ++i) {
        const unsigned char *slot = table_slot(i);
        uint16_t key1, key2, first, second, dst;

        if (slot[0] == 0)
            continue;

        key1 = slot_key1(slot);
        key2 = slot_key2(slot);
        if (!bt_mesh_get_directed_forwarding_state(key1))
            continue;

        first = load_u16(slot + 4);
        second = load_u16(slot + 6);
        if (source == first) {
            net_idx = key1;
            if (second == source)
                continue;
            net_idx = key2;
            dst = second;
        } else {
            if (source != second || slot[0] == 1)
                continue;
            net_idx = key1;
            dst = first;
        }

        if ((uint16_t)(dst - 0x8000U) < 0x7f00U ||
            (uint16_t)(dst + 4U) < 2U) {
            void *subnet = bt_mesh_ext_subnet_get(net_idx);
            if (!bt_mesh_dst_in_forwarding_table_entry(subnet, dst))
                dsts[count++] = dst;
        }
    }

    /* The solicitation uses the final selected key, not a key per destination. */
    if (count != 0) {
        void *subnet = bt_mesh_ext_subnet_get(net_idx);
        if (bt_mesh_start_directed_forwarding_solic(subnet, dsts, count))
            bt_mesh_lib_log_error("Directed forwarding node failed to start solicitation");
    }

    bt_mesh_ext_free(dsts);
}

void bridging_table_add(void *model, void *ctx, void *buf)
{
    uint16_t keys[2] = { UINT16_MAX, UINT16_MAX };
    struct bridge_status_entry status_entry = { 0 };
    struct bridge_status_entry notify_entry = { 0 };
    uint8_t direction = bt_mesh_ext_buf_simple_pull_u8(buf);
    uint16_t addr1, addr2, key1, key2;

    if (direction != 1 && direction != 2) {
        bt_mesh_lib_log_error("Invalid bridge direction 0x%02x", (int)direction);
        return;
    }

    bt_mesh_ext_key_idx_unpack(buf, &keys[0], &keys[1]);
    addr1 = bt_mesh_ext_buf_simple_pull_le16(buf);
    addr2 = bt_mesh_ext_buf_simple_pull_le16(buf);

    if (addr1 == 0 || addr1 > 0x7fffU) {
        bt_mesh_lib_log_error("Invalid bridge address 0x%04x", (int)addr1);
        return;
    }

    key1 = keys[0];
    key2 = keys[1];

    if (key1 == key2) {
        bt_mesh_lib_log_error("Values of bridge net_idx or address shall be different!");
        return;
    }
    if (addr1 == addr2) {
        bt_mesh_lib_log_error("Values of bridge address shall be different!");
        return;
    }
    if (direction == 1) {
        if (addr2 == 0 || addr2 == UINT16_MAX) {
            bt_mesh_lib_log_error("Invalid address 0x%04x when direction is 0x01", (int)addr2);
            return;
        }
    } else if (addr2 == 0 || addr2 > 0x7fffU) {
        bt_mesh_lib_log_error("Invalid address 0x%04x when direction is 0x02", (int)addr2);
        return;
    }

    status_entry.direction = direction;
    status_entry.net_idx1 = key1;
    status_entry.net_idx2 = key2;
    status_entry.addr1 = addr1;
    status_entry.addr2 = addr2;

    if (bt_mesh_ext_subnet_get(key1) == NULL ||
        bt_mesh_ext_subnet_get(keys[1]) == NULL) {
        bt_mesh_lib_log_warn("Unknown bridge net_idx, idx1 0x%04x idx2 0x%04x", (int)keys[0], (int)keys[1]);
        send_bridging_table_status(model, ctx, 4, &status_entry);
        return;
    }

    bt_mesh_ext_mutex_lock(load_pointer(lock_storage));
    for (unsigned int i = 0; i < table_capacity(); ++i) {
        unsigned char *slot = table_slot(i);

        if (slot[0] != 0 &&
            slot_key1(slot) == key1 && slot_key2(slot) == key2 &&
            load_u16(slot + 4) == addr1 && load_u16(slot + 6) == addr2) {
            bt_mesh_lib_log_debug("Find the subnet bridge entry %d successfully!", i);
            bt_mesh_ext_mutex_unlock(load_pointer(lock_storage));
            slot[0] = direction;
            goto success;
        }
    }

    bt_mesh_ext_mutex_unlock(load_pointer(lock_storage));
    bt_mesh_ext_mutex_lock(load_pointer(lock_storage));

    for (unsigned int i = 0; i < table_capacity(); ++i) {
        unsigned char *slot = table_slot(i);

        if (slot[0] == 0) {
            uint32_t packed;
            void *lock;

            bt_mesh_lib_log_debug("Add subnet bridge table entry %d successfully!", i);
            packed = ((uint32_t)key2 << 12) | key1;
            lock = load_pointer(lock_storage);
            slot[0] = direction;
            slot[1] = (uint8_t)key1;
            store_u16(slot + 4, addr1);
            store_u16(slot + 6, addr2);
            slot[2] = (uint8_t)(packed >> 8);
            slot[3] = (uint8_t)(key2 >> 4);
            bt_mesh_ext_mutex_unlock(lock);
            goto success;
        }
    }

    bt_mesh_ext_mutex_unlock(load_pointer(lock_storage));
    bt_mesh_lib_log_error("Bridge Table is full.");
    bt_mesh_lib_log_warn("No memory to add a bridge table entry");
    send_bridging_table_status(model, ctx, 5, &status_entry);
    return;

success:
    if (load_u32(bt_mesh_ext_config_get()) & (UINT32_C(1) << 21))
        solicit_forwarding(addr1);

    send_bridging_table_status(model, ctx, 0, &status_entry);

    notify_entry.direction = direction;
    notify_entry.net_idx1 = keys[0];
    notify_entry.net_idx2 = keys[1];
    notify_entry.addr1 = addr1;
    notify_entry.addr2 = addr2;

    {
        const unsigned char *funcs = bt_mesh_ext_funcs_get();
        notify_fn fn;
        uint8_t event;

        memcpy(&fn, funcs + 688, sizeof fn);
        event = bt_mesh_ext_config_get()[80];
        fn(event, model, ctx, &notify_entry, sizeof notify_entry);
    }
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

/*
 * Bind these five arrays to the NUL-terminated strings from settings.c.o.
 * The supplied disassembly names the relocations but does not include the
 * string bytes. In particular, LC0 and LC5 must match the original bytes
 * for the storage calls to use the original keys.
 */
static const char mesh_settings_lc0[] = "mesh/dft/%04x";
static const char mesh_settings_lc5[] = "mesh/dft";

extern const void *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_subnet_get(uint16_t net_idx);
extern void bt_mesh_remove_forwarding_table_entry(void *subnet, unsigned int selector);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

typedef unsigned char byte;
typedef byte *alias_node __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef int (*check_fn)(const char *, uint16_t)
    __attribute__((__may_alias__));
typedef int (*store_fn)(const char *, const void *, size_t)
    __attribute__((__may_alias__));
typedef uint16_t (*subnet_value_fn)(void *)
    __attribute__((__may_alias__));
typedef void *(*subnet_ptr_fn)(void *)
    __attribute__((__may_alias__));

_Static_assert(sizeof(void *) == 4 && sizeof(store_fn) == 4,
               "Requires the RV32 ILP32 ABI");

#define SLOT(type, offset) \
    (*(const type *)((const byte *)bt_mesh_ext_funcs_get() + (offset)))

static byte *load_node(const void *at)
{
    return *(const alias_node *)at;
}

static uint32_t count_nodes(byte *node, uint32_t count)
{
    while (node != NULL) {
        node = load_node(node);
        ++count;
    }
    return count;
}

static void put_le16(byte *dst, uint32_t value)
{
    dst[0] = (byte)value;
    dst[1] = (byte)(value >> 8);
}

static void add_list_count(byte *dst, byte *node)
{
    if (node != NULL) {
        uint32_t count = (uint32_t)dst[0] | ((uint32_t)dst[1] << 8);
        put_le16(dst, count_nodes(node, count));
    }
}

static byte *append_list(byte *dst, byte *node)
{
    while (node != NULL) {
        byte b2 = node[6];
        byte b0 = node[4];
        byte b1 = node[5];
        dst[2] = b2;
        dst[0] = b0;
        dst[1] = b1;
        dst[3] = node[7];
        dst += 4;
        node = load_node(node);
    }
    return dst;
}

void bt_mesh_store_directed_forwarding_table_data(uint16_t net_idx)
{
    char key[16] = {0};
    uint16_t present = 0;
    uint16_t len = 4;

    if (SLOT(check_fn, 324)(mesh_settings_lc5, net_idx) != 0) {
        bt_mesh_lib_log_error("Failed to add df table, netidx: 0x%04x", (int)net_idx);
        return;
    }

    void *subnet = bt_mesh_ext_subnet_get(net_idx);
    bt_mesh_remove_forwarding_table_entry(subnet, 0);

    bt_mesh_ext_r_mutex_lock(SLOT(subnet_ptr_fn, 536)(subnet));
    byte *entry = load_node(SLOT(subnet_ptr_fn, 540)(subnet));
    if (entry != NULL) {
        bt_mesh_ext_r_mutex_lock(entry + 20);
        uint32_t count = count_nodes(load_node(entry + 28), 0);
        count = count_nodes(load_node(entry + 40), count);
        bt_mesh_ext_r_mutex_unlock(entry + 20);
        len = (uint16_t)(22u + 4u * count);
        present = 1;
    }
    bt_mesh_ext_r_mutex_unlock(SLOT(subnet_ptr_fn, 536)(subnet));

    byte *data = bt_mesh_ext_calloc(len);
    if (data == NULL) {
        bt_mesh_lib_log_error("Out of memory", (int)net_idx);
        return;
    }

    put_le16(data, present);
    uint16_t subnet_value = SLOT(subnet_value_fn, 524)(subnet);
    data[3] = (byte)(subnet_value >> 8);
    data[2] = (byte)subnet_value;

    bt_mesh_ext_r_mutex_lock(SLOT(subnet_ptr_fn, 536)(subnet));
    entry = load_node(SLOT(subnet_ptr_fn, 540)(subnet));
    if (entry != NULL) {
        uint32_t flags = *(const alias_u32 *)(entry + 16);
        data[4] = (byte)((data[4] & 0xf8u) | (flags & 7u));

        data[5] = entry[24];
        data[6] = entry[25];
        data[7] = entry[26];
        data[10] = entry[36];
        data[11] = entry[37];
        data[12] = entry[38];
        put_le16(data + 15, *(const alias_u16 *)(entry + 48));
        data[17] = entry[50];
        data[18] = entry[52];
        data[19] = entry[53];
        put_le16(data + 20, *(const alias_u16 *)(entry + 54));

        bt_mesh_ext_r_mutex_lock(entry + 20);
        add_list_count(data + 8, load_node(entry + 28));
        add_list_count(data + 13, load_node(entry + 40));
        bt_mesh_ext_r_mutex_unlock(entry + 20);

        bt_mesh_ext_r_mutex_lock(entry + 20);
        byte *dst = append_list(data + 22, load_node(entry + 28));
        append_list(dst, load_node(entry + 40));
        bt_mesh_ext_r_mutex_unlock(entry + 20);
    }
    bt_mesh_ext_r_mutex_unlock(SLOT(subnet_ptr_fn, 536)(subnet));

    sprintf(key, mesh_settings_lc0, (int)net_idx);
    if (SLOT(store_fn, 332)(key, data, len) != 0)
        bt_mesh_lib_log_error("Failed to save df table, netidx: 0x%04x", (int)net_idx);

    bt_mesh_ext_free(data);
}

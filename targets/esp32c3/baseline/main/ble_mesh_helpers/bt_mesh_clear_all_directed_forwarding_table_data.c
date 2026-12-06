/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

/*
 * The disassembly identifies these literals by relocation, but does not
 * include their bytes. To link this translation unit, expose the original
 * literals under the names below, or supply byte-identical definitions.
 */
static const char df_entry_key_format[] = "mesh/dft/%04x";
static const char df_index_key[] = "mesh/dft";

struct net_buf_simple;

extern const void *bt_mesh_ext_funcs_get(void);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct net_buf_simple *buf);
extern void bt_mesh_lib_log_debug(const char *format, ...);
extern void bt_mesh_lib_log_info(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);

typedef struct net_buf_simple *(*df_load_fn)(const char *key);
typedef int (*df_delete_fn)(const char *key);

_Static_assert(sizeof(df_load_fn) == 4 && sizeof(df_delete_fn) == 4,
               "ESP32-C3 RV32 ABI required");

static uint16_t df_remaining(const struct net_buf_simple *buf)
{
    uint16_t len;
    memcpy(&len, (const unsigned char *)buf + 4, sizeof len);
    return len;
}

static int df_delete(const char *key)
{
    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    df_delete_fn remove_key;
    memcpy(&remove_key, funcs + 336, sizeof remove_key);
    return remove_key(key);
}

int bt_mesh_clear_all_directed_forwarding_table_data(void)
{
    _Alignas(4) char key[16] = {0};

    bt_mesh_lib_log_debug("Directed forwarding table clear 0x%04x", 0xffff);

    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    df_load_fn load;
    memcpy(&load, funcs + 316, sizeof load);

    struct net_buf_simple *buf = load(df_index_key);
    if (buf == NULL)
        return 0;

    while (df_remaining(buf) != 0) {
        uint16_t id = bt_mesh_ext_buf_simple_pull_le16(buf);
        sprintf(key, df_entry_key_format, (unsigned int)id);
        (void)df_delete(key);
        bt_mesh_lib_log_info("Clear %s Success", key);
    }

    if (df_delete(df_index_key) != 0) {
        bt_mesh_lib_log_error("Failed to erase mesh/dft");
        return -1;
    }

    return 0;
}

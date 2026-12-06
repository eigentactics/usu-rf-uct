/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern const void *bt_mesh_ext_funcs_get(void);
extern int bt_mesh_directed_update_dependent_node(void *, uint32_t,
                                                 uint32_t, uint32_t);
extern uint32_t bt_mesh_uar_valid(uintptr_t);
extern uint32_t bt_mesh_uar_range_start(uintptr_t);
extern uint32_t bt_mesh_uar_elem_count(uintptr_t);
extern void bt_mesh_lib_log_warn(const char *, ...);
extern void bt_mesh_lib_log_error(const char *, ...);

/*
 * The disassembly shows the relocations but not the format-string bytes.
 * To preserve the logging calls exactly, link these arrays with the original
 * NUL-terminated contents of .LC0, .LC1, and .LC2 from df_proxy.c.o.
 */

typedef uint32_t (*word_callback)(void *);
typedef uint32_t (*indexed_callback)(void *, uint32_t);
typedef uintptr_t (*uar_callback)(void *);

_Static_assert(sizeof(word_callback) == 4 &&
               sizeof(indexed_callback) == 4 &&
               sizeof(uar_callback) == 4,
               "Requires the ESP32-C3 RV32 ILP32 ABI");

static uint32_t call_word_slot(unsigned offset, void *arg)
{
    const unsigned char *table = bt_mesh_ext_funcs_get();
    word_callback callback;
    memcpy(&callback, table + offset, sizeof callback);
    return callback(arg);
}

static uint32_t call_indexed_slot(unsigned offset, void *arg, uint32_t index)
{
    const unsigned char *table = bt_mesh_ext_funcs_get();
    indexed_callback callback;
    memcpy(&callback, table + offset, sizeof callback);
    return callback(arg, index & UINT32_C(0xff));
}

static uintptr_t get_uar(void *arg)
{
    const unsigned char *table = bt_mesh_ext_funcs_get();
    uar_callback callback;
    memcpy(&callback, table + 408, sizeof callback);
    return callback(arg);
}

int directed_proxy_server_dependent_update(void *proxy, void *server,
                                           uint32_t update_arg)
{
    if (proxy == NULL || server == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter",
                              __func__);
        return -22;
    }

    uint32_t type = call_word_slot(180, proxy);

    if (type == 2) {
        if (bt_mesh_uar_valid(get_uar(server)) == 0) {
            uint32_t first = call_word_slot(420, server);
            uint32_t second = call_word_slot(428, server);
            bt_mesh_lib_log_error("Invalid proxy client unicast address range (0x%04x, %d)",
                                  first, second);
            return -22;
        }

        uint32_t start = bt_mesh_uar_range_start(get_uar(server));
        uint32_t count = bt_mesh_uar_elem_count(get_uar(server));
        return bt_mesh_directed_update_dependent_node(
            server, update_arg, start, count & UINT32_C(0xff));
    }

    if (type == 8) {
        for (uint32_t i = 0; i < call_word_slot(164, proxy); ++i) {
            uint32_t value = call_indexed_slot(172, proxy, i);
            uint32_t low = value & UINT32_C(0xffff);

            /* Test the low halfword as signed; forward the full word. */
            if (low != 0 && low < UINT32_C(0x8000) &&
                call_indexed_slot(176, proxy, i) != 0) {
                int rc = bt_mesh_directed_update_dependent_node(
                    server, update_arg, value, 1);
                if (rc != 0)
                    return rc;
            }
        }
        return 0;
    }

    bt_mesh_lib_log_warn("Mismatch proxy client type 0x%02x", type);
    return 0;
}

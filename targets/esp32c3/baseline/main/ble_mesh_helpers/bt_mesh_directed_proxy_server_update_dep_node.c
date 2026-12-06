/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const void *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_net_get_sub_count(void);
extern void *bt_mesh_ext_net_get_sub(uint8_t index);
extern int directed_proxy_server_dependent_update(void *client, void *subnet,
                                                  uintptr_t update_arg);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern _Noreturn void __assert_func(const char *file, int line,
                                   const char *function, const char *expression);

typedef void *(*get_client_fn)(uint8_t index);
typedef uint32_t (*get_client_count_fn)(void);

/* Copy the callback representation without assuming an effective type
 * for the rest of the extension table. */
static void load_callback(void *out, const void *table, unsigned offset,
                          unsigned size)
{
    unsigned char *dst = out;
    const unsigned char *src = (const unsigned char *)table + offset;

    for (unsigned i = 0; i < size; ++i)
        dst[i] = src[i];
}

/* The listing does not include the bytes of .LC0, .LC7, or .LC8.
 * These fallback strings are used only on invalid-input or assertion paths. */
#ifndef DF_PROXY_LC0
#define DF_PROXY_LC0 "%s: subnet and client are both null"
#endif
#ifndef DF_PROXY_LC7
#define DF_PROXY_LC7 "client != NULL"
#endif
#ifndef DF_PROXY_LC8
#define DF_PROXY_LC8 "df_proxy.c"
#endif

/* The third argument is forwarded unchanged as one RV32 ABI word. */
int bt_mesh_directed_proxy_server_update_dep_node(void *subnet, void *client,
                                                  uintptr_t update_arg)
{
    if (subnet && client)
        return directed_proxy_server_dependent_update(client, subnet, update_arg);

    if (!subnet && !client) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (client) {
        for (uint32_t i = 0; i < bt_mesh_ext_net_get_sub_count(); ++i) {
            void *sub = bt_mesh_ext_net_get_sub((uint8_t)i);
            int rc = directed_proxy_server_dependent_update(client, sub,
                                                            update_arg);
            if (rc != 0)
                return rc;
        }
    } else {
        for (uint32_t i = 0; ; ++i) {
            get_client_count_fn get_count;
            load_callback(&get_count, bt_mesh_ext_funcs_get(), 140,
                          sizeof get_count);
            if (i >= get_count())
                break;

            get_client_fn get_client;
            load_callback(&get_client, bt_mesh_ext_funcs_get(), 136,
                          sizeof get_client);
            void *current = get_client((uint8_t)i);
            if (!current)
                __assert_func(DF_PROXY_LC8, 549, __func__, DF_PROXY_LC7);

            int rc = directed_proxy_server_dependent_update(current, subnet,
                                                            update_arg);
            if (rc != 0)
                return rc;
        }
    }

    return 0;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern const void *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_directed_proxy_server_directed_proxy_caps_status_send(
    void *connection, void *server);
extern void bt_mesh_lib_log_info(const char *format, ...);
extern uint32_t bt_mesh_lib_log_error(const char *format, ...);
extern _Noreturn void __assert_func(const char *file, int line,
                                  const char *function, const char *expression);

/*
 * Bind these names to the original NUL-terminated strings from df_proxy.c.o.
 * The disassembly identifies the relocations but does not give the string
 * bytes. In particular, LC9 is needed on the valid reset-and-send path.
 */
static const char df_proxy_lc7[] = "item"; /* .LC7 */
static const char df_proxy_lc8[] = "./core/df_proxy.c"; /* .LC8 */
static const char df_proxy_lc9[] = "clr pxy cli uar of conn %p"; /* .LC9 */

#define LOAD_CALLBACK(callback, offset)                                  \
    do {                                                                 \
        const unsigned char *table = bt_mesh_ext_funcs_get();            \
        memcpy(&(callback), table + (offset), sizeof(callback));         \
    } while (0)

/* Return the final a0 value, as on the original RV32 exit path. */
uint32_t bt_mesh_directed_proxy_server_directed_proxy_caps_send(
    void *server, uint32_t reset)
{
    static const char function_name[] =
        "bt_mesh_directed_proxy_server_directed_proxy_caps_send";

    if (server == NULL)
        return bt_mesh_lib_log_error("%s, Invalid parameter", function_name);

    for (uint32_t i = 0; ; ++i) {
        uint32_t (*get_count)(void);
        LOAD_CALLBACK(get_count, 140);
        uint32_t count = get_count();
        if (i >= count)
            return count;

        void *(*get_entry)(uint8_t);
        LOAD_CALLBACK(get_entry, 136);
        void *entry = get_entry((uint8_t)i);
        if (entry == NULL)
            __assert_func(df_proxy_lc8, 194, function_name, df_proxy_lc7);

        uint32_t (*get_kind)(void *);
        LOAD_CALLBACK(get_kind, 180);
        uint32_t kind = get_kind(entry);

        void *(*get_connection)(void *);
        LOAD_CALLBACK(get_connection, 188);
        void *connection = get_connection(entry);

        if (connection == NULL || (uint8_t)(kind - 1u) > 1u)
            continue;

        if (reset != 0) {
            void (*set_state)(void *, uint32_t);
            LOAD_CALLBACK(set_state, 404);
            set_state(server, 0);

            void *(*get_state_bytes)(void *);
            LOAD_CALLBACK(get_state_bytes, 408);
            volatile unsigned char *bytes = get_state_bytes(server);
            bytes[0] = 0;
            bytes[1] = 0;
            bytes[2] = 0;
            bytes[3] = 0;

            bt_mesh_lib_log_info(df_proxy_lc9, connection);
        }

        bt_mesh_directed_proxy_server_directed_proxy_caps_status_send(
            connection, server);
    }
}

#undef LOAD_CALLBACK

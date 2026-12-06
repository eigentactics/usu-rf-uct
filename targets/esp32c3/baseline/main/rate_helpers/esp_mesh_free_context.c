/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern void mesh_free(void *ptr, const char *func, int line);

typedef void (*mesh_log_write_fn)(int level, const char *tag,
                                  const char *format, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef uint32_t context_word __attribute__((__may_alias__));

uint32_t esp_mesh_free_context(uint32_t context)
{
    static const char func[] = "esp_mesh_free_context";

    if (context == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                mesh_log_write_fn log_write = (mesh_log_write_fn)osi[83];
                if (log_write != 0) {
                    static const char tag[] = "mesh";
                    mesh_log_timestamp_fn timestamp =
                        (mesh_log_timestamp_fn)osi[85];
                    uint32_t now = timestamp();

                    log_write(3, tag, "I (%d) %s: %s %u null args\n",
                              (int)now, tag, "mesh_utilities.c", 61u);
                }
            }
        }
        return UINT32_C(0x4008);
    }

    context_word *slot = (context_word *)(uintptr_t)context;
    uint32_t payload = *slot;

    if (payload != 0) {
        mesh_free((void *)(uintptr_t)payload, func, 69);
        *slot = 0;
    }

    mesh_free(slot, func, 72);
    return 0;
}

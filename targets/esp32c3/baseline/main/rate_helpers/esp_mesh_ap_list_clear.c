/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern void mesh_free(void *ptr, const char *function, unsigned line);

/* Keep the original external call even when the compiler inlines memset. */
extern void *mesh_clear_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t mesh_word_t __attribute__((__may_alias__));
typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

uint32_t esp_mesh_ap_list_clear(uint32_t list_addr)
{
    static const char function[] = "esp_mesh_ap_list_clear";
    static const char tag[] = "mesh";
    static const char file[] = "mesh_common.c";
    static const char format[] = "I (%d) %s: %s %u null args\n";

    if (list_addr == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_write_fn write_log = (mesh_log_write_fn)osi[83];
                if (write_log != NULL) {
                    uint32_t timestamp = ((mesh_log_timestamp_fn)osi[85])();
                    write_log(3, tag, format, (int32_t)timestamp, tag, file, 41u);
                }
            }
        }
        return UINT32_C(0x4008);
    }

    mesh_word_t *list = (mesh_word_t *)(uintptr_t)list_addr;
    uint32_t node_addr = list[0];
    mesh_clear_memset(list, 0, 8);

    while (node_addr != 0) {
        mesh_word_t *node = (mesh_word_t *)(uintptr_t)node_addr;
        uint32_t allocation = node[23]; /* byte offset 92 */
        uint32_t next = node[28];       /* byte offset 112 */

        if (allocation != 0) {
            mesh_free((void *)(uintptr_t)allocation, function, 53u);
            node[23] = 0;
        }

        allocation = node[24];         /* byte offset 96 */
        if (allocation != 0) {
            mesh_free((void *)(uintptr_t)allocation, function, 57u);
            node[24] = 0;
        }

        mesh_free(node, function, 60u);
        node_addr = next;
    }

    return 0;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

/* A separate C name keeps this comparison an external memcmp call. */
extern int mesh_ap_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

typedef uint32_t mesh_ap_word __attribute__((__may_alias__));
typedef uint32_t (*mesh_ap_timestamp_fn)(void);
typedef void (*mesh_ap_log_fn)(int, const char *, const char *, ...);

static uint32_t __attribute__((__used__, __noinline__))
mesh_ap_list_clear_expire_impl(uint32_t list, const unsigned char *bssid)
{
    if (list == 0 || bssid == NULL) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_ap_log_fn log = (mesh_ap_log_fn)osi[332 / 4];
                if (log != NULL) {
                    mesh_ap_timestamp_fn timestamp =
                        (mesh_ap_timestamp_fn)osi[340 / 4];
                    int now = (int)timestamp();
                    log(3, "mesh", "I (%d) %s: %s %u null args\n",
                        now, "mesh", "mesh_common.c", list == 0 ? 84u : 85u);
                }
            }
        }
        return 0x4008u;
    }

    uint32_t node_addr = *(const mesh_ap_word *)(uintptr_t)list;
    while (node_addr != 0) {
        unsigned char *node = (unsigned char *)(uintptr_t)node_addr;
        if (node[108] == 0 && mesh_ap_memcmp(node, bssid, 6) == 0) {
            node[108] = 1;
            break;
        }
        node_addr = *(const mesh_ap_word *)(node + 112);
    }
    return 0;
}

/* The retail entry reads the BSSID pointer from a1 despite the prototype. */
uint32_t __attribute__((__naked__))
esp_mesh_ap_list_clear_expire(uint32_t list __attribute__((__unused__)))
{
    __asm__("tail mesh_ap_list_clear_expire_impl");
}

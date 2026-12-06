/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern int mesh_compare_bytes(const void *, const void *, size_t)
    __asm__("memcmp");

uint32_t esp_mesh_ap_list_clear_invalid(uint32_t);

/*
 * The RV32 entry point also consumes a BSSID pointer in a1. Bind the
 * two-argument implementation to the requested external symbol so the
 * compiler preserves both incoming arguments.
 */
uint32_t mesh_ap_list_clear_invalid_impl(uint32_t, const uint8_t *)
    __asm__("esp_mesh_ap_list_clear_invalid");

typedef uint32_t mesh_word_t __attribute__((__may_alias__));
typedef uint32_t (*mesh_log_timestamp_t)(void);
typedef void (*mesh_log_write_t)(unsigned, const char *, const char *, ...);

uint32_t mesh_ap_list_clear_invalid_impl(uint32_t list, const uint8_t *bssid)
{
    if (list == 0 || bssid == NULL) {
        if (g_log_level > 2) {
            void **ops = g_osi_funcs_p;
            if (ops != NULL) {
                mesh_log_write_t log_write = (mesh_log_write_t)ops[83];
                if (log_write != NULL) {
                    mesh_log_timestamp_t timestamp =
                        (mesh_log_timestamp_t)ops[85];
                    uint32_t now = timestamp();
                    static const char tag[] = "mesh";

                    log_write(3, tag, "I (%d) %s: %s %u null args\n",
                              (int32_t)now, tag, "mesh_common.c",
                              list == 0 ? 179u : 180u);
                }
            }
        }
        return 0x4008u;
    }

    uint32_t current = *(const mesh_word_t *)(uintptr_t)list;
    while (current != 0) {
        uint8_t *entry = (uint8_t *)(uintptr_t)current;

        if (entry[108] == 0 && mesh_compare_bytes(entry, bssid, 6) == 0) {
            entry[108] = 1;
            break;
        }

        current = *(const mesh_word_t *)(entry + 112);
    }

    return 0;
}

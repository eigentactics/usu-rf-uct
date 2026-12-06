/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_ap_list_find_invalid(uint32_t, uint32_t,
                                              void *, uint32_t);
extern void esp_mesh_ap_enqueue(uint32_t, void *);

/* Keep both library calls rather than allowing builtin expansion. */
extern void *rc_memset(void *, int, size_t) __asm__("memset");
extern void *rc_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef void (*rc_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*rc_timestamp_fn)(void);

static const char rc_tag[] = "mesh";
static const char rc_file[] = "mesh_parent.c";
static const char rc_null_fmt[] = "I (%d) %s: %s %u null args\n";
static const char rc_added_fmt[] =
    "I (%d) %s: %d, add invalid rc %02x:%02x:%02x:%02x:%02x:%02x, "
    "map.outdate_count:%d,  invalid_list->count:%d\n";

uint32_t mesh_add_invalid_rc(uint32_t, uint32_t);

/* The retail entry point also consumes the incoming RV32 a2 register. */
uint32_t mesh_add_invalid_rc_entry(uint32_t list, uint32_t addr,
                                   uint32_t outdate_count)
    __asm__("mesh_add_invalid_rc");

uint32_t mesh_add_invalid_rc_entry(uint32_t list, uint32_t addr,
                                   uint32_t outdate_count)
{
    if (addr == 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                rc_log_fn log = (rc_log_fn)osi[83];
                if (log != NULL) {
                    uint32_t now = ((rc_timestamp_fn)osi[85])();
                    log(3u, rc_tag, rc_null_fmt, now, rc_tag, rc_file, 0x19dbu);
                }
            }
        }
        return 0x4008u;
    }

    const uint8_t *mac = (const uint8_t *)(uintptr_t)addr;
    uint32_t entry[27];

    rc_memset((unsigned char *)&entry + 4, 0, 104);
    rc_memcpy(entry, mac, 6);

    if (esp_mesh_ap_list_find_invalid(2u, list, entry, outdate_count) != 0)
        return 0;

    entry[26] = outdate_count;
    esp_mesh_ap_enqueue(list, entry);

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            rc_log_fn log = (rc_log_fn)osi[83];
            if (log != NULL) {
                uint32_t now = ((rc_timestamp_fn)osi[85])();
                const uint8_t *list_bytes = (const uint8_t *)(uintptr_t)list;
                log(3u, rc_tag, rc_added_fmt, now, rc_tag, 0x19e4,
                    (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
                    (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5],
                    (int32_t)entry[26], (int)list_bytes[4]);
            }
        }
    }

    return 0;
}

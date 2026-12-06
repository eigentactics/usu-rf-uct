/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_ap_list_find(void *, void *, uint32_t);
extern void esp_mesh_ap_enqueue(void *, void *);

extern int candidate_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");
extern void *candidate_memcpy(void *, const void *, size_t)
    __asm__("memcpy");
extern size_t candidate_strnlen(const char *, size_t)
    __asm__("strnlen");

typedef const unsigned char *candidate_ie_ptr __attribute__((__may_alias__));
typedef uint32_t (*candidate_log_clock)(uint32_t);
typedef void (*candidate_log_write)(uint32_t, const char *, const char *, ...);

static void candidate_log_null(uint32_t line)
{
    static const char tag[] = "mesh";
    static const char file[] = "mesh_parent.c";
    static const char format[] = "I (%d) %s: %s %u null args\n";

    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL || osi[83] == NULL)
        return;

    candidate_log_write write_log = (candidate_log_write)osi[83];
    candidate_log_clock clock_log = (candidate_log_clock)osi[85];
    uint32_t timestamp = clock_log(0x4008u);

    write_log(3u, tag, format, (int)timestamp, tag, file, line);
}

uint32_t mesh_parent_insert_candidate(void *records, void *count_arg,
                                      void *list, void *unused)
{
    (void)unused;

    if (records == NULL) {
        candidate_log_null(0x18d6u);
        return 0x4008u;
    }
    if (list == NULL) {
        candidate_log_null(0x18d7u);
        return 0x4008u;
    }

    uintptr_t count = (uintptr_t)count_arg;
    unsigned char *record = records;

    for (uint16_t i = 0; (uintptr_t)i != count; ++i, record += 108) {
        const unsigned char *ie =
            *(const candidate_ie_ptr *)(record + 92);
        unsigned char *ssid = record + 6;
        const unsigned char *configured_ssid = g_mesh_ext_cfg + 12;

        if (ie != NULL) {
            if (candidate_memcmp(ie + 8, g_mesh_ext_cfg + 6, 6) != 0)
                continue;
        } else if (ssid[0] != 0) {
            size_t len = candidate_strnlen((const char *)ssid, 32);
            if (candidate_memcmp(configured_ssid, ssid, len) != 0)
                continue;
        } else if ((g_mesh_ext_cfg[196] & 1u) != 0) {
            if (candidate_memcmp(g_mesh_ext_cfg + 190, record, 6) != 0)
                continue;

            size_t len =
                candidate_strnlen((const char *)configured_ssid, 32);
            candidate_memcpy(ssid, configured_ssid, len);
        }

        if (esp_mesh_ap_list_find(list, record, 1u) == 0)
            esp_mesh_ap_enqueue(list, record);
    }

    return 0;
}

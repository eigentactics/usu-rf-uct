/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void esp_mesh_set_parent_candidate(void *, void *, void *);
extern void *copy_parent_record(void *, const void *, size_t)
    __asm__("memcpy");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

uint32_t esp_mesh_set_parent_candidate_config(void *config, void *unused,
                                              uint32_t unused2,
                                              uint32_t unused3)
{
    _Alignas(4) uint8_t record[92];
    const char *tag = "mesh";
    uint8_t *src = config;
    uint8_t *ie;
    uintptr_t ie_addr;
    int layer = 0;

    (void)unused;
    (void)unused2;
    (void)unused3;

    if (src == NULL)
        return 0;

    copy_parent_record(record, src, sizeof record);

    ie_addr = (uintptr_t)src[92]
            | ((uintptr_t)src[93] << 8)
            | ((uintptr_t)src[94] << 16)
            | ((uintptr_t)src[95] << 24);
    ie = (uint8_t *)ie_addr;

    if (ie != NULL) {
        if (g_mesh_topology == 0)
            layer = ie[15];
        else
            layer = src[102] | ((int)src[103] << 8);
    }

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            if (log != NULL) {
                uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
                log(3, tag,
                    "I (%d) %s: %d[monitor]candidate:%s, rssi:%d, "
                    "%02x:%02x:%02x:%02x:%02x:%02x[layer:%d]\n",
                    (int32_t)timestamp, tag, 1024, (char *)(record + 6),
                    (int)(int8_t)record[44],
                    (unsigned)record[0], (unsigned)record[1],
                    (unsigned)record[2], (unsigned)record[3],
                    (unsigned)record[4], (unsigned)record[5], layer);
            }
        }
    }

    esp_mesh_set_parent_candidate(record, ie, src + 100);
    return UINT32_C(0x4034);
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_cfg_attemps[16];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern const char *nwk_event_id2str(uint32_t event_id);
extern int esp_mesh_send_event_internal(uint32_t event_id, void *data,
                                        uint32_t size);

typedef uint32_t (*osi_query_fn)(void);
typedef void (*osi_log_fn)(unsigned level, const char *tag,
                           const char *format, ...);

uint32_t mesh_nwk_check_no_parent_found(uint32_t event_id,
                                       uint32_t scan_count,
                                       uint32_t event_addr)
{
    if (scan_count == 0)
        return UINT32_MAX;

    uint32_t interval_bits;
    __builtin_memcpy(&interval_bits, g_mesh_cfg_attemps + 8,
                     sizeof interval_bits);
    int32_t interval = (int32_t)interval_bits;
    int32_t scans = (int32_t)scan_count;

    /* RV32 REM returns the dividend for a zero divisor, and zero for -1. */
    if (interval == 0 || (interval != -1 && scans % interval != 0))
        return UINT32_MAX;

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            osi_log_fn log = (osi_log_fn)osi[332 / 4];
            if (log != 0) {
                static const char tag[] = "mesh";
                static const char format[] =
                    "I (%d) %s: <%s>no parent found, set ROOTLESS, "
                    "scan times:%d, heap:%d\n";

                uint32_t timestamp = ((osi_query_fn)osi[340 / 4])();
                const char *name = nwk_event_id2str(event_id);
                uint32_t heap = ((osi_query_fn)g_osi_funcs_p[184 / 4])();
                log(3, tag, format, (int32_t)timestamp, tag, name,
                    scans, (int32_t)heap);
            }
        }
    }

    if (event_addr != 0) {
        uint8_t *event = (uint8_t *)(uintptr_t)event_addr;
        const uint32_t no_parent_event = 9;
        __builtin_memcpy(event, &no_parent_event, sizeof no_parent_event);
        __builtin_memcpy(event + 4, &scan_count, sizeof scan_count);
        esp_mesh_send_event_internal(no_parent_event, event + 4, 4);
    }

    return 0;
}

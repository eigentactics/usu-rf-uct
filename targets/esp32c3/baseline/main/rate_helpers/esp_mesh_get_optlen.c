/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef void (*mesh_log_write_fn)(unsigned level, const char *tag,
                                  const char *format, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);

uint32_t esp_mesh_get_optlen(uint32_t packet_addr)
{
    if (packet_addr != 0) {
        const uint32_t offset = g_mesh_topology == 0 ? 28u : 33u;
        const volatile uint8_t *p =
            (const volatile uint8_t *)(uintptr_t)(packet_addr + offset);
        const uint32_t low = p[1];
        const uint32_t high = p[2];

        return low | (high << 8);
    }

    if (g_log_level > 2u) {
        void **const osi = g_osi_funcs_p;

        if (osi != 0) {
            mesh_log_write_fn const log_write = (mesh_log_write_fn)osi[83];

            if (log_write != 0) {
                static const char tag[] = "mesh";
                mesh_log_timestamp_fn const log_timestamp =
                    (mesh_log_timestamp_fn)osi[85];
                const uint32_t timestamp = log_timestamp();

                log_write(3u, tag, "I (%d) %s: %s %u null args\n",
                          (int)timestamp, tag, "mesh_main.c", 285u);
            }
        }
    }

    return UINT32_C(0x4008);
}

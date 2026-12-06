/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_is_nwk_inited(void);
extern uint32_t esp_mesh_is_nwk_running(void *);
extern uint32_t mesh_set_router(uint32_t router);
extern uint32_t mesh_set_io_process(uint32_t *request);

typedef void (*osi_hook_fn)(void);
typedef uint32_t (*osi_timestamp_fn)(void);
typedef void (*osi_log_fn)(unsigned level, const char *tag,
                           const char *format, ...);

uint32_t esp_mesh_set_router(uint32_t router)
{
    if (router == 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;

            if (osi != 0) {
                osi_log_fn log = (osi_log_fn)osi[332 / 4];

                if (log != 0) {
                    static const char log_strings[] =
                        "mesh\0\0\0\0"
                        "I (%d) %s: mesh is not started\n\0"
                        "mesh.c\0\0"
                        "I (%d) %s: %s %u null args\n";
                    uint32_t timestamp = ((osi_timestamp_fn)osi[340 / 4])();

                    log(3u, log_strings, log_strings + 0x30,
                        (int)timestamp, log_strings, log_strings + 0x28,
                        1674u);
                }
            }
        }
        return 0x4008u;
    }

    uint32_t request[5] = {0};

    if (esp_mesh_is_nwk_inited() != 0) {
        void *task = ((void *(*)(void))g_osi_funcs_p[164 / 4])();

        if (esp_mesh_is_nwk_running(task) == 0) {
            request[0] = 9u;
            request[1] = router;
            return mesh_set_io_process(request);
        }
    }

    return mesh_set_router(router);
}

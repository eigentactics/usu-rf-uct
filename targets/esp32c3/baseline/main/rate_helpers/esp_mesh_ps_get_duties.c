/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern int esp_mesh_is_nwk_running(void *);
extern uint32_t mesh_ps_get_duties(void *duties);
extern uint32_t mesh_set_io_process(void *request);

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef void (*mesh_osi_hook_fn)(void);

static const char mesh_log_strings[] =
    "mesh\0\0\0\0"
    "I (%d) %s: mesh is not started\n\0"
    "mesh.c\0\0"
    "I (%d) %s: %s %u null args\n";

static uint32_t mesh_duties_error(uint32_t status)
{
    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;

        if (osi != 0) {
            mesh_log_fn log = (mesh_log_fn)osi[332 / 4];

            if (log != 0) {
                mesh_timestamp_fn timestamp =
                    (mesh_timestamp_fn)osi[340 / 4];
                int tick = (int)timestamp();

                if (status == 0x4004u) {
                    log(3u, mesh_log_strings, mesh_log_strings + 8,
                        tick, mesh_log_strings);
                } else {
                    log(3u, mesh_log_strings, mesh_log_strings + 48,
                        tick, mesh_log_strings, mesh_log_strings + 40,
                        0xc28u);
                }
            }
        }
    }

    return status;
}

/*
 * The disassembly consumes the incoming a0 as an output pointer.
 * Model that argument explicitly while exporting the requested symbol.
 */
uint32_t esp_mesh_ps_get_duties_impl(void *duties)
    __asm__("esp_mesh_ps_get_duties");

uint32_t esp_mesh_ps_get_duties_impl(void *duties)
{
    if (g_is_mesh_started == 0)
        return mesh_duties_error(0x4004u);

    if (duties == 0)
        return mesh_duties_error(0x4008u);

    void *task = ((void *(*)(void))g_osi_funcs_p[164 / 4])();

    if (esp_mesh_is_nwk_running(task) != 0)
        return mesh_ps_get_duties(duties);

    struct {
        uint32_t operation;
        void *duties;
    } request = {12u, duties};

    return mesh_set_io_process(&request);
}

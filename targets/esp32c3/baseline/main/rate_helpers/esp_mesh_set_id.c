/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_inited;
extern uint8_t g_is_mesh_started;
extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_is_nwk_inited(void);
extern uint32_t esp_mesh_is_nwk_running(void *task);
extern uint32_t mesh_set_id(void *id);
extern uint32_t mesh_set_io_process(void *request);

/* Keep these as external calls even when compiling with built-ins enabled. */
extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *mesh_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void *(*mesh_current_task_fn)(void);

static uint32_t mesh_id_error(uint32_t error)
{
    static const char tag[] = "mesh";

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_fn log_write = (mesh_log_fn)osi[332 / 4];
            if (log_write != NULL) {
                uint32_t timestamp =
                    ((mesh_log_timestamp_fn)osi[340 / 4])();

                if (error == 0x4002u) {
                    log_write(3u, tag, "I (%d) %s: mesh is not inited\n",
                              timestamp, tag);
                } else {
                    log_write(3u, tag, "I (%d) %s: %s %u null args\n",
                              timestamp, tag, "mesh.c", 1714u);
                }
            }
        }
    }

    return error;
}

uint32_t esp_mesh_set_id(void *id, void *unused1,
                         uint32_t unused2, uint32_t unused3)
{
    (void)unused1;
    (void)unused2;
    (void)unused3;

    if (g_is_mesh_inited == 0)
        return mesh_id_error(0x4002u);

    if (id == NULL)
        return mesh_id_error(0x4008u);

    uint8_t *configured_id = g_mesh_ext_cfg + 6;
    if (mesh_memcmp(configured_id, id, 6) == 0)
        return 0;

    if (g_is_mesh_started == 0) {
        mesh_memcpy(configured_id, id, 6);
        return 0;
    }

    uint32_t request[5] = {0};

    if (esp_mesh_is_nwk_inited() == 0)
        return mesh_set_id(id);

    void *task = ((mesh_current_task_fn)g_osi_funcs_p[164 / 4])();
    if (esp_mesh_is_nwk_running(task) != 0)
        return mesh_set_id(id);

    request[0] = 1;
    mesh_memcpy(&request[1], id, 6);
    return mesh_set_io_process(request);
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t mesh_myself_mbox[12];
extern uint32_t s_mesh_io_error;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void mesh_mutex_lock(void *, const char *, unsigned);
extern void mesh_mutex_unlock(void *, const char *, unsigned);
extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);
extern void esp_mesh_io_sem_wait(void);

/* Keep these as external calls rather than compiler builtins. */
extern void *io_memset(void *, int, size_t) __asm__("memset");
extern void *io_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*timestamp_fn)(void);
typedef void (*log_fn)(unsigned, const char *, const char *, ...);

static void *load_mbox_mutex(void)
{
    const uint8_t *p = mesh_myself_mbox + 4;
    uint32_t bits = (uint32_t)p[0]
                  | ((uint32_t)p[1] << 8)
                  | ((uint32_t)p[2] << 16)
                  | ((uint32_t)p[3] << 24);
    return (void *)(uintptr_t)bits;
}

uint32_t mesh_set_io_process(uint32_t arg)
{
    static const char function_name[] = "mesh_set_io_process";
    static const char tag[] = "mesh";
    struct {
        uint32_t opcode;
        uint8_t args[20];
        uint8_t tail[160];
    } request;

    if (arg == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                log_fn log = (log_fn)osi[83];
                if (log != NULL) {
                    uint32_t timestamp = ((timestamp_fn)osi[85])();
                    log(3, tag, "I (%d) %s: %s %u null args\n",
                        (int32_t)timestamp, tag, "mesh_io.c", 67u);
                }
            }
        }
        return UINT32_C(0x4008);
    }

    mesh_mutex_lock(load_mbox_mutex(), function_name, 70);
    io_memset(request.tail, 0, sizeof request.tail);
    request.opcode = 39;
    io_memcpy(request.args, (const void *)(uintptr_t)arg, sizeof request.args);

    uint32_t result = esp_mesh_push_to_nwk_queue(&request, 0);
    if (result == 0) {
        esp_mesh_io_sem_wait();
        result = s_mesh_io_error;
    }

    mesh_mutex_unlock(load_mbox_mutex(), function_name, 79);
    return result;
}

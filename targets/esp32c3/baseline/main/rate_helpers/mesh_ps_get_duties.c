/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t mesh_ps_control[80];
extern uint8_t g_mesh_conn[712];

/* Keep the call to the external symbol even for a fixed six-byte copy. */
extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

uint32_t mesh_ps_get_duties(void *duties, void *unused1, void *unused2,
                            void *unused3)
{
    (void)unused1;
    (void)unused2;
    (void)unused3;

    if (!g_is_mesh_started || duties == NULL) {
        uint32_t status = !g_is_mesh_started ? UINT32_C(0x4004)
                                            : UINT32_C(0x4008);

        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_write_fn log_write = (mesh_log_write_fn)osi[83];
                if (log_write != NULL) {
                    static const char tag[] = "mesh";
                    uint32_t timestamp = ((mesh_log_timestamp_fn)osi[85])();

                    if (status == UINT32_C(0x4004)) {
                        log_write(3u, tag, "I (%d) %s: mesh is not started\n",
                                  (int)timestamp, tag);
                    } else {
                        log_write(3u, tag, "I (%d) %s: %s %u null args\n",
                                  (int)timestamp, tag, "mesh_parent.c", 0x221au);
                    }
                }
            }
        }
        return status;
    }

    uint8_t *out = duties;
    out[0] = mesh_ps_control[32];
    out[1] = mesh_ps_control[26];

    uint8_t *payload = out + 4;
    for (size_t i = 0; i < 10; ++i) {
        size_t offset = 36 + 4 * i;

        /* Bit 8 of the little-endian control word. */
        if ((mesh_ps_control[offset + 1] & 1u) != 0) {
            payload[-2] = 1;
            payload[-1] = mesh_ps_control[offset];
            payload = mesh_copy(payload, g_mesh_conn + 64 * i, 6);
        } else {
            payload[-2] = 0;
        }

        if (i != 9)
            payload += 8;
    }

    return 0;
}

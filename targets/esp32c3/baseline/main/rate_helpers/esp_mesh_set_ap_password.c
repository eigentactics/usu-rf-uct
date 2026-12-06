/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_ext_cfg[208];

/* Use separate C names so the compiler retains both external calls. */
extern void *mesh_password_clear(void *, int, size_t) __asm__("memset");
extern void *mesh_password_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t mesh_cfg_word __attribute__((__may_alias__));
typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

static const char mesh_tag[] = "mesh";
static const char mesh_file[] = "mesh.c";
static const char mesh_null_args_fmt[] = "I (%d) %s: %s %u null args\n";
static const char mesh_authmode_fmt[] =
    "I (%d) %s: [CONFIG]modify authmode for the device softAP mode\n";

static uint32_t __attribute__((__used__, __noinline__))
mesh_set_ap_password_impl(uint32_t password, uint32_t length)
{
    if (password != 0) {
        if (length - 1u > 63u)
            return 0x4008u;

        if (*(const mesh_cfg_word *)(g_mesh_ext_cfg + 200) != 0) {
            void *dest = mesh_password_clear(g_mesh_ext_cfg + 116, 0, 64);
            mesh_password_copy(dest, (const void *)(uintptr_t)password, length);
            return 0;
        }
    }

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_write_fn log_write = (mesh_log_write_fn)osi[83];
            if (log_write != NULL) {
                uint32_t timestamp = ((mesh_log_timestamp_fn)osi[85])();
                if (password == 0)
                    log_write(3, mesh_tag, mesh_null_args_fmt,
                              timestamp, mesh_tag, mesh_file, 1803u);
                else
                    log_write(3, mesh_tag, mesh_authmode_fmt,
                              timestamp, mesh_tag);
            }
        }
    }

    return 0x4008u;
}

/* The original entry reads the length from a1 despite the supplied prototype. */
uint32_t __attribute__((__naked__))
esp_mesh_set_ap_password(uint32_t password __attribute__((__unused__)))
{
    __asm__("tail mesh_set_ap_password_impl");
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_ps_duty[16];
extern uint8_t esp_mesh_remain_nwk_duty[15];
extern uint32_t g_mesh_is_root;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");
extern uint32_t mesh_nwk_duty_check_duration_expire(uint32_t, uint32_t,
                                                   uint32_t);
extern uint32_t mesh_nwk_duty_process_remaining(void *, uint32_t, uint32_t);
extern void mesh_nwk_duty_clr_master_identity(void *);

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static uint32_t read_le32(uintptr_t address)
{
    const volatile unsigned char *p =
        (const volatile unsigned char *)address;
    uint32_t b0 = p[0];
    uint32_t b1 = p[1];
    uint32_t b2 = p[2];
    uint32_t b3 = p[3];

    return b0 | (b1 << 8) | (b2 << 16) | (b3 << 24);
}

uint32_t esp_mesh_ps_duty_cycle_get_process(void *duty_out, void *full_out,
                                            uint32_t unused2, uint32_t unused3)
{
    unsigned char *out = duty_out;

    (void)unused2;
    (void)unused3;

    if (full_out != NULL) {
        mesh_copy(full_out, esp_mesh_ps_duty, 16);
        return 0;
    }

    if (out == NULL) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                if (log != NULL) {
                    static const char tag[] = "mesh";
                    mesh_timestamp_fn timestamp = (mesh_timestamp_fn)osi[85];
                    uint32_t now = timestamp();

                    log(3u, tag, "I (%d) %s: %s %u null args\n",
                        (int32_t)now, tag, "mesh_quick.c", 3971u);
                }
            }
        }
        return 0x4008u;
    }

    if (*(const unsigned char *)&g_mesh_is_root != 0) {
        *out = 100;
        return 0;
    }

    uintptr_t base = (uintptr_t)esp_mesh_ps_duty;
    uint32_t duration = read_le32(base + 3u);
    /* The binary reads these packed words beyond the 16-byte copy region. */
    uint32_t arg1 = read_le32(base + 17u);
    uint32_t arg2 = read_le32(base + 21u);

    if ((esp_mesh_ps_duty[0] & 4u) != 0)
        *out = esp_mesh_ps_duty[1];
    else if ((duration & UINT32_C(0x80000000)) != 0)
        *out = esp_mesh_ps_duty[2];

    if (mesh_nwk_duty_check_duration_expire(duration, arg1, arg2) == 0) {
        if (*out == 0)
            *out = esp_mesh_ps_duty[2];
    } else {
        uint32_t remaining =
            mesh_nwk_duty_process_remaining(esp_mesh_remain_nwk_duty, 0, 0);

        if (remaining != 0)
            mesh_nwk_duty_clr_master_identity(esp_mesh_ps_duty);

        if (*out == 0)
            *out = remaining != 0 ? esp_mesh_ps_duty[14]
                                  : esp_mesh_remain_nwk_duty[1];
    }

    return 0;
}

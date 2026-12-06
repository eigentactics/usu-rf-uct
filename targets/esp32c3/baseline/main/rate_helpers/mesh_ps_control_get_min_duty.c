/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_ps_control[80];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef uint16_t mesh_u16_alias __attribute__((__may_alias__));
typedef uint32_t mesh_u32_alias __attribute__((__may_alias__));

typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

static uint32_t mesh_ps_entry_flags(const volatile uint8_t *entry)
{
    return *(const volatile mesh_u32_alias *)(const volatile void *)entry;
}

uint32_t mesh_ps_control_get_min_duty(void *mask_ptr, void *duty_out,
                                     void *index_out, void *unused)
{
    volatile mesh_u16_alias *mask = mask_ptr;
    const volatile uint8_t *control = mesh_ps_control;
    const uint8_t duty11 = control[32];
    const uint8_t duty12 = control[26];
    uint8_t duty = 255;
    int index = -1;

    (void)unused;

    if (control[4] != 0) {
        for (unsigned i = 0; i < 10; ++i) {
            const volatile uint8_t *entry = control + 36 + 4 * i;

            if ((mesh_ps_entry_flags(entry) & (1u << 10)) != 0 &&
                (*mask & (1u << i)) == 0) {
                const uint8_t candidate = entry[0];
                if (candidate <= duty) {
                    duty = candidate;
                    index = (int)i;
                }
            }
        }
    }

    const uint16_t selected = *mask;
    if ((selected & (1u << 11)) == 0 && duty11 <= duty) {
        duty = duty11;
        index = 11;
    }
    if ((selected & (1u << 12)) == 0 && duty12 <= duty) {
        duty = duty12;
        index = 12;
    }
    if (index != -1)
        *mask = (uint16_t)(selected | (1u << index));

    for (unsigned i = 0; i < 10; ++i) {
        const volatile uint8_t *entry = control + 36 + 4 * i;

        if ((mesh_ps_entry_flags(entry) & (1u << 10)) != 0 &&
            entry[0] == duty)
            *mask = (uint16_t)(*mask | (1u << i));
    }
    if (duty == duty11)
        *mask = (uint16_t)(*mask | (1u << 11));
    if (duty == duty12)
        *mask = (uint16_t)(*mask | (1u << 12));

    if (duty == 255) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                mesh_log_write_fn log_write = (mesh_log_write_fn)osi[83];
                if (log_write != 0) {
                    static const char tag[] = "mesh";
                    mesh_log_timestamp_fn timestamp =
                        (mesh_log_timestamp_fn)osi[85];
                    uint32_t now = timestamp();
                    log_write(3, tag, "I (%d) %s: (pandora)unexpected\n",
                              (int32_t)now, tag);
                }
            }
        }
        duty = 100;
        index = -1;
    }

    *(volatile uint8_t *)duty_out = duty;
    *(volatile uint8_t *)index_out = (uint8_t)index;
    return 0;
}

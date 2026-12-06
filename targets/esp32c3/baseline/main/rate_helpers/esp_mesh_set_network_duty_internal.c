/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_ps_duty_cycle_set_process(void *);
extern int ieee80211_ioctl(void *);

typedef void *(*zalloc_fn)(size_t);

struct network_duty_request {
    uint8_t command;
    uint8_t reserved_1[3];
    int (*process)(void *);
    uint16_t flags;
    uint8_t mode;
    uint8_t reserved_11;
    uint32_t value;
    uint8_t reserved_16[4];
    const void *duty;
};

_Static_assert(sizeof(struct network_duty_request) == 24, "request size");
_Static_assert(offsetof(struct network_duty_request, process) == 4, "process offset");
_Static_assert(offsetof(struct network_duty_request, flags) == 8, "flags offset");
_Static_assert(offsetof(struct network_duty_request, mode) == 10, "mode offset");
_Static_assert(offsetof(struct network_duty_request, value) == 12, "value offset");
_Static_assert(offsetof(struct network_duty_request, duty) == 20, "duty offset");

int esp_mesh_set_network_duty_internal(const void *duty, uint32_t value)
{
    if (!wifi_init_completed())
        return 0x3001;
    if (duty == NULL)
        return 0x102;

    zalloc_fn zalloc = (zalloc_fn)g_osi_funcs_p[372 / sizeof(void *)];
    struct network_duty_request *request = zalloc(sizeof(*request));
    if (request == NULL)
        return 0x101;

    request->command = 76;
    request->process = wifi_mesh_ps_duty_cycle_set_process;
    request->flags = 256;
    request->mode = 0;
    request->duty = duty;
    request->value = value;

    return ieee80211_ioctl(request);
}

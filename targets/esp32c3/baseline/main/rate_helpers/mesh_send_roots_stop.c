/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint16_t g_mesh_max_layer;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void *copy_roots_address(void *, const void *, size_t)
    __asm__("memcpy");
extern void esp_wifi_vnd_roots_set(void *);

typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);

struct roots_stop_payload {
    uint16_t layer;
    uint16_t reserved;
    uint8_t address[6];
    uint8_t flags;
    uint8_t trailing;
};

struct roots_stop_request {
    uint32_t selector;
    struct roots_stop_payload *payload;
};

uint32_t mesh_send_roots_stop(void *address, void *unused,
                              uint32_t unused2, uint32_t unused3)
{
    (void)unused;
    (void)unused2;
    (void)unused3;

    if (address == NULL) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                log_write_fn log_write = (log_write_fn)osi[83];
                if (log_write != NULL) {
                    static const char tag[] = "mesh";
                    uint32_t timestamp = ((log_timestamp_fn)osi[85])();
                    log_write(3u, tag, "I (%d) %s: %s %u null args\n",
                              (int)timestamp, tag, "mesh_parent.c", 2900u);
                }
            }
        }
        return UINT32_C(0x4008);
    }

    _Alignas(4) struct roots_stop_payload payload = {
        .layer = (uint16_t)(g_mesh_max_layer - 1u),
        .flags = 0x88
    };
    struct roots_stop_request request;
    request.selector = 264u;
    copy_roots_address(payload.address, address, sizeof payload.address);
    request.payload = &payload;
    esp_wifi_vnd_roots_set(&request);
    return 0;
}

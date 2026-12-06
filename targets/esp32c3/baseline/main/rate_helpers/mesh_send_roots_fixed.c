/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint16_t g_mesh_max_layer;
extern uint8_t g_mesh_self_map_addr[6];

extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");
extern int mesh_compare(const void *, const void *, size_t) __asm__("memcmp");

struct roots_payload {
    uint16_t layer;
    uint16_t flags;
    uint8_t address[6];
    uint8_t marker;
    uint8_t reserved;
};

struct roots_request {
    uint32_t control;
    struct roots_payload *payload;
};

extern int esp_wifi_vnd_roots_set(struct roots_request *);

_Static_assert(sizeof(struct roots_payload) == 12, "roots payload size");
_Static_assert(offsetof(struct roots_request, payload) == 4, "roots pointer offset");
_Static_assert(sizeof(struct roots_request) == 8, "roots request size");

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

uint32_t mesh_send_roots_fixed(void *address, void *unused,
                               uint32_t unused2, uint32_t unused3)
{
    (void)unused;
    (void)unused2;
    (void)unused3;

    if (address == NULL) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                if (log != NULL) {
                    static const char tag[] = "mesh";
                    uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
                    log(3u, tag, "I (%d) %s: %s %u null args\n",
                        (int)timestamp, tag, "mesh_parent.c", 2881u);
                }
            }
        }
        return UINT32_C(0x4008);
    }

    _Alignas(4) struct roots_payload payload = {
        .layer = (uint16_t)(g_mesh_max_layer - 1u),
        .marker = 0x88u
    };
    struct roots_request request = { .control = 260u };

    mesh_copy(payload.address, address, sizeof payload.address);
    if (mesh_compare(address, g_mesh_self_map_addr, sizeof payload.address) == 0)
        payload.flags = 0x7fffu;

    request.payload = &payload;
    (void)esp_wifi_vnd_roots_set(&request);
    return 0;
}

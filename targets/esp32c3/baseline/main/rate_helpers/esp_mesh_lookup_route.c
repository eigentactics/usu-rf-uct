/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t g_mesh_conn[712];
extern uint32_t esp_mesh_lookup_sub_route(void *, int8_t);

extern int route_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef uint16_t route_u16 __attribute__((__may_alias__));
typedef uint32_t (*route_timestamp_fn)(void);
typedef void (*route_log_fn)(uint32_t, const char *, const char *, ...);

uint32_t esp_mesh_lookup_route(void *addr, void *direct_out,
                               uint32_t route_out_addr, uint32_t unused)
{
    uint8_t *direct = direct_out;
    uint8_t *route = (uint8_t *)(uintptr_t)route_out_addr;
    uint8_t index = UINT8_MAX;

    (void)unused;

    if (addr == NULL) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                route_log_fn log_write = (route_log_fn)osi[83];
                if (log_write != NULL) {
                    static const char tag[] = "mesh";
                    uint32_t timestamp = ((route_timestamp_fn)osi[85])();
                    log_write(3, tag, "I (%d) %s: %s %u null args\n",
                              (int32_t)timestamp, tag, "mesh_route.c", 193u);
                }
            }
        }
        return UINT32_C(0x4008);
    }

    if (direct != NULL)
        *direct = UINT8_MAX;
    if (route != NULL) {
        route[0] = UINT8_MAX;
        *(route_u16 *)(route + 2) = UINT16_MAX;
    } else if (direct == NULL) {
        return UINT32_MAX;
    }

    if (route_memcmp(addr, MESH_ZERO_ADDR, 6) == 0)
        return UINT32_MAX;

    for (uint32_t i = 0; i < 10; ++i) {
        const uint8_t *entry = g_mesh_conn + i * 64;
        if ((*(const route_u16 *)(entry + 6) & 1u) == 0)
            continue;

        if (route_memcmp(addr, entry, 6) != 0) {
            uint8_t alternate[6];
            for (size_t j = 0; j < 5; ++j)
                alternate[j] = entry[j];
            alternate[5] = (uint8_t)(entry[5] + 1u);
            if (route_memcmp(addr, alternate, 6) != 0)
                continue;
        }

        index = (uint8_t)i;
        break;
    }

    if (direct != NULL)
        *direct = index;

    if (route != NULL) {
        route[0] = index;
        for (int8_t i = 0; i < 10; ++i) {
            uint32_t sub = esp_mesh_lookup_sub_route(addr, i);
            if (sub != UINT32_MAX) {
                route[0] = (uint8_t)i;
                *(route_u16 *)(route + 2) = (uint16_t)sub;
                break;
            }
        }
    }

    return 0;
}

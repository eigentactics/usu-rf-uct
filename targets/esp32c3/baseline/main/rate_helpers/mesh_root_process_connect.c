/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t MESH_ZERO_ADDR[6];
extern void esp_mesh_send_event_internal(uint32_t event, void *data, size_t len);

/* Keep these as external calls even when compiler builtins are enabled. */
extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *mesh_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t mesh_word_t __attribute__((__may_alias__));

uint32_t mesh_root_process_connect(uint32_t output_addr, uint32_t input_addr)
{
    if ((g_mesh_ext_cfg[196] & 2u) == 0u &&
        mesh_memcmp(g_mesh_ext_cfg + 45, MESH_ZERO_ADDR, 6) == 0) {
        return 0;
    }

    if (output_addr == 0 || input_addr == 0) {
        return UINT32_MAX;
    }

    const uint8_t *input = (const uint8_t *)(uintptr_t)input_addr;
    if (mesh_memcmp(input + 33, g_mesh_ext_cfg + 45, 6) == 0) {
        return 0;
    }

    uint8_t *output = (uint8_t *)(uintptr_t)output_addr;
    *(mesh_word_t *)output = 23;
    mesh_memcpy(output + 4, input, 48);
    esp_mesh_send_event_internal(23, output + 4, 48);
    return 0;
}

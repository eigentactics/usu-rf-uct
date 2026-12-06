/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t s_mesh_conflict_roots;
extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint16_t g_mesh_max_layer;

extern const char *roots_type2str(uint32_t type);
extern uint32_t esp_mesh_get_conflict_root_state(
    void *root, int32_t *state, uint32_t flags, const char *description);
extern void wifi_mesh_event_post(uint32_t event, const void *data, size_t size);
extern uint32_t mesh_get_vnd_roots_len(void);

/* Use aliases so the compiler retains the external library calls. */
extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");
extern int mesh_format(char *, const char *, ...) __asm__("sprintf");

uint32_t _mesh_check_roots_gone(uint32_t root_addr, uint32_t len_addr,
                               uint32_t type)
{
    if (root_addr == 0 || len_addr == 0 || s_mesh_conflict_roots == 0 ||
        wifi_vnd_ext_mesh_roots[17] > 4 || (type > 1 && type != 5)) {
        return 2;
    }

    void *root = (void *)(uintptr_t)root_addr;
    int32_t state = -1;
    _Alignas(uint32_t) char description[16] = {0};

    const char *type_name = roots_type2str(type);
    mesh_format(description, "recv %s", type_name);

    uint32_t result =
        esp_mesh_get_conflict_root_state(root, &state, 0x80au, description);
    if (result == 1) {
        _Alignas(uint32_t) struct {
            uint16_t layer;
            uint8_t rest[10];
        } record;
        _Alignas(uint32_t) uint8_t event_data[12];

        mesh_copy(&record, root, 12);
        record.layer = (uint16_t)(g_mesh_max_layer - 1u);
        mesh_copy(event_data, &record, 12);
        wifi_mesh_event_post(59, event_data, 12);
        *(uint32_t *)(uintptr_t)len_addr = mesh_get_vnd_roots_len();
    }

    return result;
}

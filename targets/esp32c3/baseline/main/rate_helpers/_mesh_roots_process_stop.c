/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint8_t esp_mesh_appie[64];

extern void ieee80211_mesh_quick_get(const void *, uint32_t, uint8_t *);
extern void _mesh_reset_window_open_time(uint32_t, uint32_t, uint32_t);
extern void esp_mesh_remove_conflict_root(const void *, uint32_t, const char *);
extern void _mesh_roots_process_announce(uint32_t);
extern void _mesh_roots_process_gone(uint32_t, uint32_t, uint32_t);
extern void mesh_roots_process_fixed_clone(const void *)
    __asm__("_mesh_roots_process_fixed.part.0");
extern void wifi_vnd_ext_mesh_roots_free_clone(uint32_t)
    __asm__("_wifi_vnd_ext_mesh_roots_free.part.0");
extern int mesh_stop_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t _mesh_roots_process_stop(uint32_t arg)
{
    if (arg == 0)
        return 258;

    volatile uint8_t *roots = wifi_vnd_ext_mesh_roots;
    const uint8_t announce = roots[1];
    const uint8_t fixed = roots[17];
    const uint8_t gone = roots[25];
    const uint32_t entries = *(const volatile alias_u32 *)(roots + 12);
    uint8_t quick = 0xa5;
    const uint32_t appie =
        *(const volatile alias_u32 *)esp_mesh_appie;

    ieee80211_mesh_quick_get((const void *)(uintptr_t)(appie + 2u), 0, &quick);

    const uint8_t mode = quick;
    const void *const addr = (const void *)(uintptr_t)(arg + 4u);
    int removed = 0;

    if (mode == 1 && (roots[8] & 1u) != 0 &&
        (mesh_stop_memcmp(addr, (const void *)(uintptr_t)(entries + 4u), 6) == 0 ||
         mesh_stop_memcmp(addr, (const void *)(uintptr_t)(entries + 16u), 6) == 0)) {
        roots[8] = (uint8_t)(roots[8] & 0xfeu);
        _mesh_reset_window_open_time(2, 0, 1316);
        _mesh_reset_window_open_time(3, 0, 1317);
        esp_mesh_remove_conflict_root(addr, 1319, "stop");
        removed = 1;
    }

    if (announce != 0)
        _mesh_roots_process_announce(4);

    if (gone != 0) {
        if (mode == 1)
            _mesh_roots_process_gone(4, 0, 0);
        else
            _mesh_roots_process_gone(4, arg, 1);
    }

    if (fixed != 0 && mode != 1)
        mesh_roots_process_fixed_clone(addr);

    if (removed)
        wifi_vnd_ext_mesh_roots_free_clone(1);

    return 0;
}

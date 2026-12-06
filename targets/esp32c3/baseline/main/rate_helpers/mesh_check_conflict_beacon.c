/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint16_t g_mesh_max_layer;
extern uint8_t s_mesh_roots_ie_life[32];

extern void *mesh_beacon_copy(void *, const void *, size_t)
    __asm__("memcpy");
extern uint32_t ieee80211_is_mesh_roots_announce(void *, uint32_t);
extern uint32_t ieee80211_is_mesh_roots_yield(uint32_t);
extern void ieee80211_vnd_mesh_roots_set(uint32_t, void *, uint32_t);
extern void _mesh_roots_process_gone(uint32_t, void *, uint32_t);
extern uint32_t mesh_is_ie_ignored(uint32_t, const void *);

uint32_t mesh_check_conflict_beacon(uint32_t, void *);

/*
 * The original reads the incoming a2 even though the public prototype
 * names only a0 and a1. Forward all three registers unchanged.
 */
__asm__(
    ".pushsection .text.mesh_check_conflict_beacon,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl mesh_check_conflict_beacon\n"
    ".type mesh_check_conflict_beacon, @function\n"
    "mesh_check_conflict_beacon:\n"
    "    tail mesh_check_conflict_beacon_impl\n"
    ".size mesh_check_conflict_beacon, .-mesh_check_conflict_beacon\n"
    ".popsection\n"
);

typedef const uint8_t *beacon_pointer __attribute__((__may_alias__));

static uint32_t mesh_check_conflict_beacon_impl(uint32_t, void *, uint32_t)
    __asm__("mesh_check_conflict_beacon_impl")
    __attribute__((__used__, __noinline__, __noclone__));

static uint32_t mesh_check_conflict_beacon_impl(uint32_t addr, void *arg,
                                               uint32_t incoming_a2)
{
    const uint8_t *beacon = *(const beacon_pointer *)arg;
    if (beacon == NULL || addr == 0)
        return UINT32_MAX;

    _Alignas(4) uint8_t root[12] = {0};
    uint16_t layer = (uint16_t)(g_mesh_max_layer - 1);
    root[0] = (uint8_t)layer;
    root[1] = (uint8_t)(layer >> 8);
    root[10] = 0x88;
    mesh_beacon_copy(root + 4, (const void *)(uintptr_t)addr, 6);

    uint32_t gone = beacon[7];
    if (gone != 0) {
        _mesh_roots_process_gone(6, root, gone);
        if (beacon[7] == 1 && incoming_a2 != 0)
            goto check_ignored;
    }

    if (ieee80211_is_mesh_roots_announce(root, 1) != 0 ||
        ieee80211_is_mesh_roots_yield(addr) != 0) {
        layer = (uint16_t)(g_mesh_max_layer - 1);
        root[0] = (uint8_t)layer;
        root[1] = (uint8_t)(layer >> 8);
        ieee80211_vnd_mesh_roots_set(2, root, 1);
    }

    if (incoming_a2 == 0)
        return UINT32_MAX;

check_ignored:
    if ((s_mesh_roots_ie_life[0] | s_mesh_roots_ie_life[16]) != 0)
        return UINT32_MAX;

    return 0u - mesh_is_ie_ignored(addr, beacon);
}

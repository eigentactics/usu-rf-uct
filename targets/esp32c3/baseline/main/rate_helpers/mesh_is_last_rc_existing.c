/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t s_vote_invalid_list[8];
extern uint32_t s_vote_ps_times;
extern uint32_t s_vote_rc_times;

extern void mesh_add_invalid_rc(void *, void *, uint32_t);
extern int mesh_rc_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");
extern void *mesh_rc_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

static uint8_t *mesh_rc_load_pointer(const uint8_t *p)
{
    uint32_t address = (uint32_t)p[0]
                     | ((uint32_t)p[1] << 8)
                     | ((uint32_t)p[2] << 16)
                     | ((uint32_t)p[3] << 24);
    return (uint8_t *)(uintptr_t)address;
}

uint32_t mesh_is_last_rc_existing(void *mode, void *last_rc,
                                  void *list, void *unused)
{
    (void)unused;

    uint32_t vote_times = mode ? s_vote_rc_times : s_vote_ps_times;
    const uint8_t *last = last_rc;
    const uint8_t *head = list;
    uint8_t *node = mesh_rc_load_pointer(head);
    if (node == NULL)
        return 4;

    unsigned count = head[4];
    if (count == 0)
        return 4;

    for (unsigned i = 0; i < count; ++i) {
        const uint8_t *info = mesh_rc_load_pointer(node + 92);
        if (info != NULL) {
            int same_address = mesh_rc_memcmp(last + 2, node, 6) == 0;
            uint8_t kind = info[7];

            if (same_address) {
                if (kind == 0 || info[50] == 1)
                    return 1;

                mesh_add_invalid_rc(s_vote_invalid_list, node, vote_times);
                return 3;
            }

            _Alignas(4) uint8_t address[6] = {0};
            uint8_t rssi = 0x88; /* Byte representation of -120. */

            if (kind == 0) {
                mesh_rc_memcpy(address, info + 31, 6);
                rssi = info[37];
            } else if ((info[30] & 2u) != 0) {
                mesh_rc_memcpy(address, info + 38, 6);
                rssi = info[44];
            }

            if (mesh_rc_memcmp(address, MESH_ZERO_ADDR, 6) != 0 &&
                rssi != 0x88 &&
                mesh_rc_memcmp(last + 2, address, 6) == 0 &&
                last[9] < info[45])
                return 2;
        }

        node = mesh_rc_load_pointer(node + 112);
    }

    return 4;
}

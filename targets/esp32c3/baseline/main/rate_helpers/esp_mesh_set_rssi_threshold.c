/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_parent_rssi_threshold[12];

extern uint32_t esp_mesh_set_rssi_threshold_internal(
    void *, void *, uint32_t, uint32_t);

extern int threshold_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");
extern void *threshold_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

uint32_t esp_mesh_set_rssi_threshold(void *a0, void *a1,
                                     uint32_t a2, uint32_t a3)
{
    uint32_t status = esp_mesh_set_rssi_threshold_internal(a0, a1, a2, a3);

    if (status == 0 &&
        threshold_memcmp(a0, s_parent_rssi_threshold,
                         sizeof s_parent_rssi_threshold) == 0) {
        threshold_memcpy(s_parent_rssi_threshold, a0,
                         sizeof s_parent_rssi_threshold);
    }

    return status;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t esp_mesh_ps_duty[16];
extern uint32_t g_mesh_is_root;
extern void **g_osi_funcs_p;

extern uint32_t ieee80211_sta_is_connected(void);
extern int64_t __moddi3(int64_t, int64_t);
extern int64_t __divdi3(int64_t, int64_t);

static uint8_t read_byte(uintptr_t base, unsigned offset)
{
    return *(const volatile uint8_t *)(base + offset);
}

static void write_byte(uintptr_t base, unsigned offset, uint8_t value)
{
    *(volatile uint8_t *)(base + offset) = value;
}

static uint32_t read_le32(uintptr_t base, unsigned offset)
{
    uint32_t b0 = read_byte(base, offset);
    uint32_t b1 = read_byte(base, offset + 1);
    uint32_t b2 = read_byte(base, offset + 2);
    uint32_t b3 = read_byte(base, offset + 3);

    return b0 | (b1 << 8) | (b2 << 16) | (b3 << 24);
}

uint32_t mesh_nwk_duty_check_allowed(void *request, void *unused,
                                      uint32_t unused2, uint32_t unused3)
{
    const uintptr_t duty = (uintptr_t)esp_mesh_ps_duty;
    const uintptr_t req = (uintptr_t)request;
    const uintptr_t root = (uintptr_t)&g_mesh_is_root;
    const int64_t minute = INT64_C(60000000);
    int32_t requested;
    int32_t remaining = -1;

    (void)unused;
    (void)unused2;
    (void)unused3;

    /* The original accesses adjacent state past the declared 16-byte symbol. */
    write_byte(duty, 26, 1);
    if (ieee80211_sta_is_connected() == 0) {
        write_byte(duty, 25, 1);
        return 0;
    }

    requested = (int32_t)read_le32(req, 3);
    if (requested == -1) {
        if (read_byte(root, 0) == 0)
            return 0x102;
        if (read_byte(duty, 0) < 0x80) {
            write_byte(duty, 25, 2);
            return 0;
        }
    }

    if (read_byte(root, 0) != 0)
        return 0;
    if (read_byte(duty, 0) >= 0x80 && requested > 0)
        return 0;

    int32_t duration = (int32_t)read_le32(duty, 3);
    if (duration > 0) {
        uint64_t start_lo = read_le32(duty, 17);
        uint64_t start_hi = read_le32(duty, 21);
        uint64_t start = start_lo | (start_hi << 32);
        int64_t (*get_time)(void) = (int64_t (*)(void))g_osi_funcs_p[66];
        uint64_t now = (uint64_t)get_time();
        int64_t delta = (int64_t)((uint64_t)duration * (uint64_t)minute -
                                  (now - start));
        uint32_t round_up = __moddi3(delta, minute) > minute / 2;
        uint32_t whole = (uint32_t)__divdi3(delta, minute);

        remaining = (int32_t)(whole + round_up);
    }

    uint8_t request_type = read_byte(req, 2);
    uint8_t current_type = read_byte(duty, 2);

    if (request_type != current_type) {
        if (read_byte(duty, 6) >= 0x80 || current_type < request_type)
            return 0;
        requested = (int32_t)read_le32(req, 3);
        return remaining < requested ? 0x4037 : 0x4036;
    }

    requested = (int32_t)read_le32(req, 3);
    if (remaining < requested)
        return 0;
    if (remaining == requested) {
        uint8_t request_byte = read_byte(req, 15);
        if (request_byte != read_byte(duty, 15))
            return 0;
    }

    return 0x4036;
}

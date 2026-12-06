/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint32_t g_mesh_init_ps_type;
extern uint8_t MESH_ZERO_ADDR[6];

/* The original also accesses the backing storage at byte offset 16. */
extern uint8_t esp_mesh_ps_duty[];

extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern uint32_t mesh_parse_ps_uplink_rule(uint32_t, const uint8_t *, uint32_t);
extern uint32_t mesh_parse_ps_entire_rule(uint32_t, const uint8_t *, uint32_t);
extern void mesh_nwk_duty_post_event(uint32_t, uint32_t, const uint8_t *);
extern void esp_mesh_ps_duty_cycle_set_process(uint32_t, uint32_t, uint32_t,
                                               uint32_t, const uint8_t *);

static uint8_t read_byte(const uint8_t *p)
{
    return *(const volatile uint8_t *)p;
}

static void write_byte(uint8_t *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static uint32_t read_rule_duration(const uint8_t *ie)
{
    uint32_t b4 = read_byte(ie + 4);
    uint32_t b3 = read_byte(ie + 3);
    uint32_t b5 = read_byte(ie + 5);
    uint32_t b6 = read_byte(ie + 6);
    return b3 | (b4 << 8) | (b5 << 16) | (b6 << 24);
}

static int valid_duty(uint8_t duty)
{
    return duty >= 1 && duty <= 100;
}

uint32_t esp_mesh_parse_ps_ie(uint32_t type, uint32_t source,
                              uint32_t input, uint32_t context)
{
    if (g_mesh_init_ps_type == 0)
        return 0;

    if (type != 208) {
        if (source == 0 || input == 0)
            return UINT32_MAX;
        input += 7;
    }

    const uint8_t *ie = (const uint8_t *)(uintptr_t)input;
    uint8_t incoming_seq = read_byte(ie + 13);
    uint8_t current_seq = read_byte(esp_mesh_ps_duty + 13);

    if (type == 0) {
        if (context == 0)
            return 0;

        const volatile uint32_t *out =
            (const volatile uint32_t *)(uintptr_t)context;
        uint32_t duty_addr = out[1];
        if (duty_addr == 0 || out[2] == 0)
            return 0;

        uint8_t flags = read_byte(ie);
        uint8_t duty = 0;
        if (flags & 4)
            duty = read_byte(ie + 1);
        else if (flags & 1)
            duty = read_byte(esp_mesh_ps_duty + 2);

        if (valid_duty(duty)) {
            write_byte((uint8_t *)(uintptr_t)duty_addr, duty);
            uint32_t flags_addr = out[2];
            flags = read_byte(ie);
            write_byte((uint8_t *)(uintptr_t)flags_addr, flags);
        }
        return 0;
    }

    uint32_t local_type = (type == 16 || type == 48);
    if (!local_type && type != 128 && type != 208 && type != 255)
        return 0;

    if (!(read_byte(ie) & 0x80) && mesh_memcmp(ie + 7, MESH_ZERO_ADDR, 6) == 0)
        return 0;

    if (!valid_duty(read_byte(ie + 2)))
        return 0;

    uint32_t duration = read_rule_duration(ie);
    if (duration == 0)
        return 0;

    uint8_t uplink = read_byte(ie + 15);
    if (uplink > 1)
        return 0;

    if (uplink && context == 0) {
        mesh_parse_ps_uplink_rule(source, ie, 0);
        mesh_nwk_duty_post_event(0, source, ie);
        return 0;
    }

    uint8_t seq_delta = (uint8_t)(incoming_seq - current_seq);
    if (type != 208 && !local_type && seq_delta >= 128) {
        mesh_nwk_duty_post_event(context, source, ie);
        return 0;
    }

    if (duration == UINT32_MAX && context != 0) {
        if (seq_delta != 0 && seq_delta < 128)
            write_byte(esp_mesh_ps_duty + 13, incoming_seq);
        mesh_nwk_duty_post_event(context, source, ie);
        return 0;
    }

    uint32_t changed;
    if (uplink)
        changed = mesh_parse_ps_uplink_rule(source, ie, context);
    else
        changed = mesh_parse_ps_entire_rule(source, ie, context);

    if (changed != 0) {
        duration = read_rule_duration(ie);
        uint8_t duty = 0;

        if (duration == UINT32_MAX) {
            uint8_t requested = read_byte(ie + 14);
            uint8_t current = read_byte(esp_mesh_ps_duty + 14);
            if (requested != current && valid_duty(requested))
                duty = requested;
        }

        if (duration != UINT32_MAX - 1 &&
            mesh_memcmp(ie + 7, esp_mesh_ps_duty + 7, 6) != 0) {
            uint8_t flags = read_byte(esp_mesh_ps_duty + 16);
            flags = (uint8_t)((flags & 0xfc) | (context ? 2 : 1));
            write_byte(esp_mesh_ps_duty + 16, flags);
        }

        uint32_t options = ((uint32_t)(context == 0) << 24)
                         | (local_type << 16) | duty;
        esp_mesh_ps_duty_cycle_set_process(0, 1, 0, options, ie);
    }

    if (type == 208)
        mesh_nwk_duty_post_event(0, 0, ie);
    else
        mesh_nwk_duty_post_event(context, source, ie);

    return 0;
}

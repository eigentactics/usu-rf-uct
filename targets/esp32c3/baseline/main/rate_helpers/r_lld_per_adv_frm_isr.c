/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_per_adv_env[];
extern uint8_t rwip_priority[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

typedef uint32_t (*frame_hook_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*event_remove_fn)(uint8_t *, uint32_t);
typedef uint8_t *(*message_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*message_send_fn)(uint8_t *);
typedef void (*one_arg_fn)(uint32_t);
typedef void (*data_update_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef uintptr_t (*map_fn)(uint32_t);
typedef uint32_t (*channel_fn)(uintptr_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

#define SLOT(table, offset, type) \
    ((type)((void *volatile *)(table))[(offset) / 4u])

static const char source_file[] = "lld_per_adv.c";

static uint16_t read16(uintptr_t addr)
{
    return *(const volatile u16_alias *)addr;
}

static void write16(uintptr_t addr, uint16_t value)
{
    *(volatile u16_alias *)addr = value;
}

static void report_assert(uint32_t line)
{
    SLOT(r_plf_funcs_p, 8, assert_fn)(0, source_file, line);
}

static void clear_descriptor_flag(uint32_t offset)
{
    uintptr_t base = SLOT(r_plf_funcs_p, 188, map_fn)(0x1400);
    map_fn remap = SLOT(r_plf_funcs_p, 188, map_fn);
    uint16_t value = read16(base + offset);

    base = remap(0x1400);
    write16(base + offset, (uint16_t)(value & 0x7fffu));
}

static void set_descriptor_channel(uint32_t offset, uint32_t channel)
{
    uintptr_t base = SLOT(r_plf_funcs_p, 188, map_fn)(0x1400);
    uint16_t value = read16(base + offset);

    base = SLOT(r_plf_funcs_p, 188, map_fn)(0x1400);
    write16(base + offset, (uint16_t)((value & 0xffc0u) | channel));
}

uint32_t r_lld_per_adv_frm_isr(uint32_t index, uint32_t arg1, uint32_t arg2)
{
    uint32_t result = SLOT(r_ip_funcs_p, 2120, frame_hook_fn)(
        1, index, arg1, arg2);
    if (result != 0)
        return result;

    uint32_t env_addr = *(const volatile u32_alias *)(
        (uintptr_t)lld_per_adv_env + index * 4u);
    uint8_t *env = (uint8_t *)(uintptr_t)env_addr;
    volatile uint8_t *state = env;

    if (env == 0) {
        report_assert(1113);
    } else {
        SLOT(r_ip_funcs_p, 1720, event_remove_fn)(env, 1);

        if (state[83] == 2) {
            uint8_t *message = SLOT(r_modules_funcs_p, 200, message_alloc_fn)(
                520, 0, 255, 2);
            uint8_t activity = state[82];
            volatile uint8_t *payload = message;

            payload[1] = 0;
            payload[0] = activity;
            SLOT(r_modules_funcs_p, 224, message_send_fn)(message);
            SLOT(r_ip_funcs_p, 716, one_arg_fn)(index);
        } else {
            uint32_t offset = 14u * (uint8_t)(9u * state[82]);
            uint16_t pending = read16((uintptr_t)env + 36u);

            if (pending != 0) {
                SLOT(r_ip_funcs_p, 724, data_update_fn)(
                    index, state[38], pending, 1, 1);
                write16((uintptr_t)env + 36u, 0);
            }

            clear_descriptor_flag(offset);
            uintptr_t base = SLOT(r_plf_funcs_p, 188, map_fn)(0x1400);

            if ((read16(base + offset + 6u) & 0x1000u) != 0) {
                uint32_t activity = state[82];
                uint32_t channel = SLOT(r_ip_funcs_p, 560, channel_fn)(base);

                state[87] = (uint8_t)channel;
                if ((channel & ~63u) != 0)
                    report_assert(746);
                set_descriptor_channel(offset + 8u, channel);

                uint32_t channel_bits = (uint32_t)state[87] << 10;
                if ((channel_bits & 0x30000u) != 0)
                    report_assert(1589);

                base = SLOT(r_plf_funcs_p, 188, map_fn)(0x400);
                map_fn remap = SLOT(r_plf_funcs_p, 188, map_fn);
                uint32_t control_offset = 90u * activity + 38u;
                uint16_t control = read16(base + control_offset);

                base = remap(0x400);
                write16(base + control_offset,
                        (uint16_t)((control & 0x03ffu) | channel_bits));

                uint8_t descriptor = 0;
                for (;;) {
                    activity = state[82];
                    descriptor = (uint8_t)(descriptor + 1u);
                    offset = 14u * (uint8_t)(9u * activity + descriptor);
                    clear_descriptor_flag(offset);

                    if ((int)descriptor == (int)state[88] - 1)
                        break;

                    channel = state[87];
                    if ((channel & ~63u) != 0)
                        report_assert(746);
                    set_descriptor_channel(offset + 8u, channel);
                }
            }

            const volatile uint8_t *priority = rwip_priority;
            uint8_t step = priority[19];
            uint8_t next_priority = arg2 != 0
                ? (uint8_t)(state[22] + step)
                : priority[18];

            state[22] = next_priority;
            write16((uintptr_t)env + 20u, (uint16_t)(0x2000u | (step & 15u)));
            SLOT(r_ip_funcs_p, 768, one_arg_fn)(state[82]);
        }
    }

    return SLOT(r_ip_funcs_p, 2120, frame_hook_fn)(0, index, arg1, arg2);
}

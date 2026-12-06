/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t sync_halfword_t __attribute__((__may_alias__));
typedef uint32_t sync_word_t __attribute__((__may_alias__));

typedef uint32_t (*sync_gate_fn)(uint32_t, void *);
typedef void (*sync_prepare_fn)(void *, uint32_t);
typedef uintptr_t (*sync_em_base_fn)(uint32_t);
typedef void (*sync_flags_fn)(uint32_t, uint32_t, uint8_t *, void *);
typedef void (*sync_assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*sync_program_fn)(void *);

struct sync_program_args {
    void *callback;
    uint32_t words[4];
    uint8_t bytes[12];
};

static volatile sync_halfword_t *sync_control_word(uint32_t offset)
{
    uintptr_t base = ((sync_em_base_fn)r_plf_funcs_p[47])(1024);
    return (volatile sync_halfword_t *)(base + offset);
}

static void sync_assert(uint32_t line)
{
    ((sync_assert_fn)r_plf_funcs_p[2])(0, "lld_sync.c", line);
}

static uint32_t sync_event_word(const uint8_t *event, uint32_t offset)
{
    return *(const sync_word_t *)(event + offset);
}

uint32_t r_lld_sync_evt_start_cbk(void *arg)
{
    uint32_t result = ((sync_gate_fn)r_ip_funcs_p[533])(1, arg);
    if (result != 0)
        return result;

    if (arg == 0) {
        sync_assert(1263);
    } else {
        uint8_t *event = arg;
        uint32_t index = event[85];
        uint32_t offset = 90u * index;
        struct {
            uint8_t padding[3];
            uint8_t flag;
            struct sync_program_args program;
        } local;

        ((sync_prepare_fn)r_ip_funcs_p[90])(arg, 0);

        sync_flags_fn get_flags = (sync_flags_fn)r_modules_funcs_p[120];
        uint32_t control = *sync_control_word(offset);
        get_flags(control & 31u, index, &local.flag, &local.program);

        uint32_t bits = (uint32_t)local.flag << 7;
        if ((bits & ~128u) != 0)
            sync_assert(130);

        control = *sync_control_word(offset);
        volatile sync_halfword_t *dst = sync_control_word(offset);
        *dst = (uint16_t)((control & ~128u) | bits);

        bits = (uint32_t)((const unsigned char *)&local.program)[0] << 6;
        if ((bits & ~64u) != 0)
            sync_assert(142);

        control = *sync_control_word(offset);
        dst = sync_control_word(offset);
        void **ip = r_ip_funcs_p;
        void *callback = ip[82];
        *dst = (uint16_t)((control & ~64u) | bits);

        local.program.callback = callback;
        local.program.words[0] = sync_event_word(event, 4);
        local.program.words[1] = sync_event_word(event, 8);
        local.program.words[3] = event[85];
        local.program.words[2] = sync_event_word(event, 16);

        uint8_t value = event[22];
        local.program.bytes[0] = value;
        local.program.bytes[1] = 0;
        local.program.bytes[2] = value;
        local.program.bytes[3] = 15;
        local.program.bytes[4] = (uint8_t)index;
        local.program.bytes[5] = 0;
        local.program.bytes[6] = 1;
        local.program.bytes[8] = 0;

        ((sync_program_fn)ip[434])(&local.program);
        ((volatile uint8_t *)event)[91] = 1;
        ((volatile uint8_t *)event)[100] = 0;
    }

    return ((sync_gate_fn)r_ip_funcs_p[533])(0, arg);
}

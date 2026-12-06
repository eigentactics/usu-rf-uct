/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_ps_control[80];
extern uint8_t ps_control_timer[20];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void mesh_ps_control_set_sleep(uint8_t *);
extern uint32_t mesh_ps_control_get_min_duty(uint8_t *, uint8_t *, uint8_t *);
extern int __popcountsi2(uint32_t);

typedef uint16_t mesh_u16 __attribute__((__may_alias__));
typedef uint32_t mesh_u32 __attribute__((__may_alias__));

/* Word and halfword fields are naturally aligned in the pinned object. */
static uint16_t load16(const volatile uint8_t *p)
{
    return *(const volatile mesh_u16 *)p;
}

static uint32_t load32(const volatile uint8_t *p)
{
    return *(const volatile mesh_u32 *)p;
}

static void store16(volatile uint8_t *p, uint16_t value)
{
    *(volatile mesh_u16 *)p = value;
}

static void store32(volatile uint8_t *p, uint32_t value)
{
    *(volatile mesh_u32 *)p = value;
}

/* Capture the RV32 a0 result where the original leaves it as its return. */
typedef uint32_t (*log_write_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*timer_disarm_fn)(void *);
typedef uint32_t (*timer_arm_us_fn)(void *, uint32_t, uint32_t);

static uint32_t log_pandora(const char *format, uint32_t fallback)
{
    static const char tag[] = "mesh";

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            log_write_fn write_log = (log_write_fn)osi[83];
            if (write_log != 0) {
                uint32_t timestamp = ((log_timestamp_fn)osi[85])();
                return write_log(3, tag, format, timestamp, tag);
            }
        }
    }

    return fallback;
}

uint32_t mesh_ps_control_timeout_process(void)
{
    volatile uint8_t *const p = mesh_ps_control;
    uint8_t min_duty = p[2];
    unsigned required = (p[32] != 100);
    uint8_t min_duty_type = p[3];
    required += (p[26] != 100);

    mesh_ps_control_set_sleep(mesh_ps_control);

    uint16_t mask = load16(p);
    unsigned removed = 0;
    for (unsigned i = 0; i < 10; ++i) {
        unsigned offset = 4 * i;
        if ((load32(p + 36 + offset) & UINT32_C(0x400)) == 0)
            continue;

        if (p[34 + offset] == 0) {
            mask = (uint16_t)(mask & ~(1u << i));
            p[37 + offset] = (uint8_t)(p[37 + offset] & ~4u);
            removed = 1;
        } else if (p[36 + offset] != 100) {
            required = (uint8_t)(required + 1);
        }
    }
    if (removed)
        store16(p, mask);

    int count = __popcountsi2(load16(p));
    if (count >= (int)required) {
        for (unsigned i = 0; i < 10; ++i) {
            unsigned offset = 37 + 4 * i;
            p[offset] = (uint8_t)(p[offset] & ~4u);
        }
        return (uint32_t)count;
    }

    p[12] = (uint8_t)(p[12] + 1);
    uint32_t result = mesh_ps_control_get_min_duty(
        mesh_ps_control, &min_duty, &min_duty_type);
    uint8_t new_duty = min_duty;

    if (new_duty == 100)
        return log_pandora("I (%d) %s: (pandora)exit\n", result);

    uint32_t current_duty = p[2];
    uint32_t interval;
    uint32_t delta;
    if (new_duty < current_duty) {
        (void)log_pandora("I (%d) %s: (pandora)new join\n", result);
        interval = load16(p + 30);
        delta = UINT32_C(100) - p[2];
    } else {
        interval = load16(p + 30);
        delta = (uint32_t)new_duty - current_duty;
    }

    /* RV32 MUL retains the low word, then DIV interprets it as signed. */
    uint32_t product = (interval << 10) * delta;
    uint32_t delay = (uint32_t)((int32_t)product / 100);

    ((timer_disarm_fn)g_osi_funcs_p[57])(ps_control_timer);
    result = ((timer_arm_us_fn)g_osi_funcs_p[60])(ps_control_timer, delay, 0);

    uint32_t remaining = load32(p + 8);
    p[2] = new_duty;
    store32(p + 8, remaining - delay);
    p[3] = min_duty_type;
    return result;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char h4tl_env[];

/* uintptr_t captures the RV32 a0 value returned by these calls. */
extern uintptr_t r_ke_event_clear(uint32_t);
extern uintptr_t r_rwip_prevent_sleep_clear_hack(uint32_t);
extern void r_h4tl_tx_done(void *, uint8_t);

typedef uint32_t env_word __attribute__((__may_alias__));
typedef uint16_t env_halfword __attribute__((__may_alias__));

typedef void (*tx_callback)(void);
typedef uintptr_t (*tx_write)(uint8_t *, uint32_t,
                              void (*)(void *, uint8_t), void *);

static inline uint32_t load_word(const void *p)
{
    return *(const volatile env_word *)p;
}

static inline uint16_t load_halfword(const void *p)
{
    return *(const volatile env_halfword *)p;
}

uintptr_t r_h4tl_tx_evt_handler(void)
{
    uintptr_t clear_result = r_ke_event_clear(8);
    unsigned char *const env = h4tl_env;
    volatile unsigned char *const state = env;
    uint8_t index = state[36];

    if (index == UINT8_MAX)
        return r_rwip_prevent_sleep_clear_hack(2);

    const unsigned char *slot = env + 24u + 12u * index;
    if (load_word(slot) != 0)
        return clear_result;

    uintptr_t callback = load_word(slot + 4);
    if (callback != 0)
        ((tx_callback)callback)();

    uintptr_t buffer = load_word(env + 24);
    uint8_t busy = state[34];
    uint8_t next = (buffer != 0 && busy != 0) ? 0 : UINT8_MAX;
    state[36] = next;

    if (next == UINT8_MAX)
        return r_rwip_prevent_sleep_clear_hack(2);

    const unsigned char *interface =
        (const unsigned char *)(uintptr_t)load_word(env);
    uint32_t length = (uint32_t)load_halfword(env + 32) + 1u;
    tx_write write = (tx_write)(uintptr_t)load_word(interface + 4);

    return write((uint8_t *)buffer, length, r_h4tl_tx_done, env);
}

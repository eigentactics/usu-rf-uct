/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;
extern void **r_osi_funcs_p;

typedef volatile uint8_t *byte_ptr;
typedef byte_ptr env_ptr_field __attribute__((__may_alias__));

static inline byte_ptr load_env(void)
{
    return *(void *volatile *)&p_lld_env;
}

static inline byte_ptr load_array(byte_ptr env, unsigned offset)
{
    return *(env_ptr_field volatile *)(env + offset);
}

static inline void *load_osi_slot(unsigned index)
{
    void **table = *(void **volatile *)&r_osi_funcs_p;
    return ((void *volatile *)table)[index];
}

uint32_t r_lld_process_cca_data(void)
{
    typedef uint32_t (*enter_fn)(void);
    typedef uint32_t (*leave_fn)(uint32_t);

    uint32_t token = ((enter_fn)load_osi_slot(5))();

    byte_ptr env = load_env();
    uint32_t channel = env[261];
    uint32_t sample = env[260];

    /* The second call receives the first call's a0 and supplies the return a0. */
    uint32_t result = ((leave_fn)load_osi_slot(6))(token);

    env = load_env();
    byte_ptr seen = load_array(env, 280) + (channel >> 3);
    *seen = (uint8_t)(*seen | (1u << (channel & 7u)));

    env = load_env();
    byte_ptr older = load_array(env, 268);
    byte_ptr output = load_array(env, 272);
    uint32_t y = older[channel];
    byte_ptr previous = load_array(env, 264);
    uint32_t x = previous[channel];

    uint32_t sum = sample + x + y;
    uint32_t squares = sample * sample + x * x + y * y;
    output[channel] = (uint8_t)((squares - (sum * sum) / 3u) >> 1);

    env = load_env();
    previous = load_array(env, 264);
    uint8_t saved = previous[channel];
    older = load_array(env, 268);
    older[channel] = saved;

    env = load_env();
    previous = load_array(env, 264);
    previous[channel] = (uint8_t)sample;

    return result;
}

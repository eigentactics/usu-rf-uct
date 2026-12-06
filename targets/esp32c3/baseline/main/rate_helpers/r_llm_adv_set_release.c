/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

enum {
    ADV_STRIDE = 68,
    IP_FREE_BUFFER = 216 / 4,
    MODULE_FREE_MESSAGE = 216 / 4,
    MODULE_RELEASE = 512 / 4,
    MODULE_FINISH_RELEASE = 472 / 4,
    PLF_GET_CONFIG = 56 / 4
};

static uintptr_t adv_base(void)
{
    uintptr_t env = (uintptr_t)*(void *volatile *)&p_llm_env;
    return *(const volatile alias_u32 *)(env + 8u);
}

static uintptr_t adv_entry(uint32_t offset)
{
    return adv_base() + offset;
}

static void release_buffer(uint32_t offset, uint32_t field, int halfword_pair)
{
    uint16_t buffer = *(const volatile alias_u16 *)(adv_entry(offset) + field);

    if (buffer != 0) {
        ((void (*)(uint16_t))r_ip_funcs_p[IP_FREE_BUFFER])(buffer);

        uintptr_t address = adv_entry(offset) + field;
        if (halfword_pair) {
            *(volatile alias_u16 *)address = 0;
            *(volatile alias_u16 *)(address + 2u) = 0;
        } else {
            *(volatile alias_u32 *)address = 0;
        }
    }
}

static void release_message(uint32_t offset)
{
    uint32_t message = *(const volatile alias_u32 *)adv_entry(offset);

    if (message != 0) {
        ((void (*)(void *))r_modules_funcs_p[MODULE_FREE_MESSAGE])(
            (void *)(uintptr_t)(message - 12u));
        *(volatile alias_u32 *)adv_entry(offset) = 0;
    }
}

static uint32_t finish_release(uint32_t id, uint32_t offset)
{
    *(volatile uint8_t *)(adv_entry(offset) + 64u) = 0;
    ((void (*)(uint32_t))r_modules_funcs_p[MODULE_RELEASE])(id);
    return ((uint32_t (*)(uint32_t))
            r_modules_funcs_p[MODULE_FINISH_RELEASE])(id);
}

uint32_t r_llm_adv_set_release(uint32_t id)
{
    uint32_t offset = id * ADV_STRIDE;

    release_buffer(offset, 40u, 0);
    release_buffer(offset, 44u, 0);
    release_buffer(offset, 50u, 1);
    release_buffer(offset, 54u, 1);
    release_message(offset);

    uint8_t linked_id = *(const volatile uint8_t *)(adv_entry(offset) + 61u);
    const volatile uint8_t *config =
        ((const uint8_t *(*)(void))r_plf_funcs_p[PLF_GET_CONFIG])();

    if (linked_id < config[13]) {
        linked_id = *(const volatile uint8_t *)(adv_entry(offset) + 61u);
        uint32_t linked_offset = (uint32_t)linked_id * ADV_STRIDE;

        release_buffer(linked_offset, 40u, 0);
        release_buffer(linked_offset, 44u, 0);
        release_message(linked_offset);
        (void)finish_release(linked_id, linked_offset);
    }

    return finish_release(id, offset);
}

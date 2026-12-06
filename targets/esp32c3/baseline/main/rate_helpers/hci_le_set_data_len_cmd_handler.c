/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t load8(const uint8_t *p, unsigned offset)
{
    return *(const volatile uint8_t *)(p + offset);
}

static inline uint16_t load16(const uint8_t *p, unsigned offset)
{
    return *(const volatile alias_u16 *)(p + offset);
}

static inline uint32_t load32(const uint8_t *p, unsigned offset)
{
    return *(const volatile alias_u32 *)(p + offset);
}

static inline void store8(uint8_t *p, unsigned offset, uint8_t value)
{
    *(volatile uint8_t *)(p + offset) = value;
}

static inline void store16(uint8_t *p, unsigned offset, uint16_t value)
{
    *(volatile alias_u16 *)(p + offset) = value;
}

static inline void store32(uint8_t *p, unsigned offset, uint32_t value)
{
    *(volatile alias_u32 *)(p + offset) = value;
}

typedef const uint8_t *(*get_config_fn)(void);
typedef uint8_t *(*alloc_msg_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*init_proc_fn)(void *, uint32_t, uint32_t);
typedef void (*send_msg_fn)(void *);
typedef void (*send_complete_fn)(uint32_t, uint32_t, uint32_t);

uint32_t hci_le_set_data_len_cmd_handler(void *arg0, uint32_t arg1, uint32_t arg2)
{
    uint32_t link = (uint32_t)(uintptr_t)arg0;
    const uint8_t *cmd = (const uint8_t *)(uintptr_t)arg1;
    const uint8_t *slot =
        (const uint8_t *)((uintptr_t)llc_env + (link << 2));
    uint8_t *initial_env = (uint8_t *)(uintptr_t)load32(slot, 0);
    const uint8_t *config = ((get_config_fn)r_plf_funcs_p[56 / 4])();
    const uint8_t *env;
    uint32_t status = 12;
    uint16_t octets;
    uint16_t time;

    if (link >= load8(config, 13))
        goto complete;

    env = (const uint8_t *)(uintptr_t)load32(slot, 0);
    if (env == 0 || (load8(env, 68) & 3u) == 3u)
        goto complete;

    status = 58;
    if ((load8(initial_env, 69) & 0x20u) != 0)
        goto complete;

    status = 26;
    config = ((get_config_fn)r_plf_funcs_p[56 / 4])();
    if (link >= load8(config, 13))
        goto complete;

    env = (const uint8_t *)(uintptr_t)load32(slot, 0);
    if (env == 0 || (load8(env, 48) & 0x20u) == 0)
        goto complete;

    status = 18;
    octets = load16(cmd, 2);
    if ((uint16_t)(octets - 27) > 224u)
        goto complete;

    time = load16(cmd, 4);
    if ((uint16_t)(time - 328) > 0x4148u)
        goto complete;

    status = 0;
    if (load16(initial_env, 20) != octets ||
        load16(initial_env, 24) != time) {
        uint32_t task = (link << 8) | 1u;
        uint8_t *msg =
            ((alloc_msg_fn)r_modules_funcs_p[200 / 4])(266, task, task, 20);

        store8(msg, 4, 7);
        ((init_proc_fn)r_ip_funcs_p[1668 / 4])(msg, link, 0);
        store32(msg, 0, (uint32_t)(uintptr_t)r_ip_funcs_p[1484 / 4]);
        store16(msg, 8, load16(cmd, 2));
        store16(msg, 10, load16(cmd, 4));
        store32(msg, 12, UINT32_C(0x429000fb));
        store8(msg, 16, 1);
        ((send_msg_fn)r_modules_funcs_p[224 / 4])(msg);
        store8(initial_env, 69, load8(initial_env, 69) | 0x20u);
    }

    store16(initial_env, 32, load16(cmd, 2));
    store16(initial_env, 34, load16(cmd, 4));

complete:
    ((send_complete_fn)r_ip_funcs_p[1584 / 4])(link, arg2, status);
    return 0;
}

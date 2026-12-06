/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern uint8_t rwip_priority[];
extern uint8_t g_adv_delay_dis[];
extern void **r_ip_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define U8(p, off)  (*(volatile uint8_t *)((p) + (off)))
#define U16(p, off) (*(volatile alias_u16 *)((p) + (off)))
#define U32(p, off) (*(volatile alias_u32 *)((p) + (off)))

#define IP(type, off)  ((type)r_ip_funcs_p[(off) / 4u])
#define OSI(type, off) ((type)r_osi_funcs_p[(off) / 4u])
#define PLF(type, off) ((type)r_plf_funcs_p[(off) / 4u])

typedef void (*remove_event_fn)(void *, uint32_t);
typedef uint32_t (*insert_event_fn)(void *);
typedef uint32_t (*query_fn)(uint32_t);
typedef void (*notify_fn)(uint32_t);
typedef uint32_t (*finish_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*update_data_fn)(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t);
typedef uint32_t (*random_fn)(void);
typedef const uint8_t *(*get_platform_state_fn)(void);
typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);

uint32_t r_lld_adv_frm_isr(uint32_t activity, uint32_t timestamp,
                          uint32_t skipped)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    uint8_t *env = (uint8_t *)(uintptr_t)U32(lld_adv_env, activity << 2);

    if (env == 0)
        return PLF(assert_fn, 8)(0, "lld_adv.c", 0xb7e);

    uint8_t *aux_event = env + 52;
    void *completed_event = env;
    if (U8(env, 149) != 0 && U32(env, 56) == timestamp)
        completed_event = aux_event;
    IP(remove_event_fn, 1720)(completed_event, 1);

    uint8_t count = (uint8_t)(U8(env, 134) + 1u);
    uint8_t state = U8(env, 137);
    U8(env, 134) = count;

    uint16_t limit = state == 2 ? 0 : U16(env, 120);
    if (state == 2 || (limit != 0 && count >= limit)) {
        uint32_t pending;
        while ((pending = IP(query_fn, 676)(activity)) != 0)
            IP(notify_fn, 680)(pending);

        limit = U16(env, 120);
        uint32_t reason = limit != 0 && U8(env, 134) >= limit ? 67u : 0u;
        return IP(finish_fn, 416)(activity, 1, reason);
    }

    if (IP(query_fn, 452)(U8(env, 135)) != 0)
        return IP(finish_fn, 416)(activity, 0, 0);

    uint16_t data = U16(env, 36);
    uint16_t properties;
    if (data != 0) {
        properties = U16(env, 116);
        if ((properties & 16u) == 0 || (properties & 20u) == 16u) {
            IP(update_data_fn, 380)(activity, U8(env, 40), data, 1, 1);
            U16(env, 36) = 0;
        }
    }

    data = U16(env, 38);
    if (data != 0) {
        properties = U16(env, 116);
        if ((properties & 18u) == 2u || (properties & 20u) == 16u) {
            IP(update_data_fn, 472)(activity, U8(env, 42), data, 1, 1);
            U16(env, 38) = 0;
        }
    }

    if ((U16(env, 116) & 19u) == 0 && U8(env, 148) != 0) {
        if (U32(env, 104) != 0) {
            uint32_t random = OSI(random_fn, 136)();
            U16(env, 118) = (uint16_t)((U16(env, 118) & 0xf000u) |
                                      (random & 0x0fffu));
        }
        IP(notify_fn, 428)(U8(env, 135));
        U8(env, 148) = 0;
    }

    properties = U16(env, 116);
    if ((properties & 8u) != 0) {
        uint8_t step = rwip_priority[15];
        U8(env, 22) = skipped != 0 ? (uint8_t)(U8(env, 22) + step)
                                  : rwip_priority[14];
        U16(env, 20) = (uint16_t)(0xa000u | (step & 15u));
        uint32_t deadline = U32(env, 88);
        U32(env, 4) = timestamp;
        U32(env, 12) = deadline;

        if (IP(insert_event_fn, 1712)(env) != 0)
            return IP(finish_fn, 416)(activity, 1, 60);
        U8(env, 137) = 0;
        return 0;
    }

    if ((properties & 16u) == 0 &&
        (U8(env, 149) == 0 || U32(env, 56) == timestamp)) {
        const uint8_t *platform = PLF(get_platform_state_fn, 240)();
        if (U8(platform, 24) == 0)
            (void)PLF(assert_fn, 8)(0, "lld_adv.c", 0xaf6);
        IP(notify_fn, 388)(activity);
    }

    uint8_t aux_enabled = U8(env, 149);
    if (aux_enabled != 0 && U32(env, 56) == timestamp) {
        if (skipped == 0) {
            U8(env, 74) = rwip_priority[16];
        } else {
            uint32_t elapsed = (timestamp - U32(env, 96)) & clock_mask;
            if (elapsed >= (U32(env, 100) << 1))
                U8(env, 74) = (uint8_t)(U8(env, 74) + rwip_priority[17]);
        }
        U32(env, 96) = timestamp;
    } else {
        if (skipped == 0) {
            U8(env, 22) = rwip_priority[12];
        } else {
            uint32_t elapsed = (timestamp - U32(env, 92)) & clock_mask;
            if (elapsed >= (U32(env, 100) << 1))
                U8(env, 22) = (uint8_t)(U8(env, 22) + rwip_priority[13]);
        }
        U32(env, 92) = timestamp;
    }

    if (aux_enabled != 0 && U32(env, 4) == timestamp) {
        U16(env, 20) = (uint16_t)(0xa000u | (rwip_priority[13] & 15u));
        uint32_t interval = U32(env, 100);
        U32(env, 12) = (U32(env, 56) - interval) & clock_mask;
    } else {
        uint16_t priority = rwip_priority[13] & 15u;
        uint32_t deadline = U32(env, 88);
        if (deadline != UINT32_MAX) {
            U16(env, 20) = (uint16_t)(0xa000u | priority);
            U32(env, 12) = deadline;
        } else {
            U16(env, 20) = (uint16_t)(0x6000u | priority);
        }
    }

    uint32_t delay = (OSI(random_fn, 136)() % 17u) << 1;
    if (U8(env, 149) != 0) {
        if (delay == 0)
            delay = 1;
        else if (delay == 32)
            delay = 31;
    }

    uint32_t next = timestamp + (U32(env, 100) << 1);
    if (g_adv_delay_dis[0] == 0)
        next += delay;
    U32(env, 4) = next & clock_mask;

    uint32_t result = IP(insert_event_fn, 1712)(env);
    aux_enabled = U8(env, 149);
    if (result != 0) {
        if (aux_enabled != 0) {
            U32(env, 4) = UINT32_MAX;
            U8(env, 137) = 0;
        }

        uint32_t deadline = U32(env, 88);
        if (deadline != UINT32_MAX) {
            if (U32(env, 12) == deadline)
                return IP(finish_fn, 416)(activity, 1, 60);
        } else if (aux_enabled == 0) {
            return PLF(assert_fn, 8)(0, "lld_adv.c", 0xb75);
        }
        return result;
    }

    U8(env, 137) = 0;
    if (aux_enabled == 0 || U32(env, 56) != timestamp)
        return result;

    uint32_t interval = U32(env, 100);
    uint32_t periods = U8(env, 143);
    uint32_t deadline = U32(env, 88);
    uint32_t aux_time = (U32(env, 4) + ((periods * interval) << 1)) &
                        clock_mask;
    uint16_t priority = rwip_priority[17] & 15u;
    if (deadline != UINT32_MAX) {
        U16(env, 72) = (uint16_t)(0xa000u | priority);
        U32(env, 64) = deadline;
        if (((aux_time - deadline) & clock_mask) <= UINT32_C(0x07fffffe))
            aux_time = deadline;
    } else {
        U16(env, 72) = (uint16_t)(0x6000u | priority);
    }

    U32(env, 56) = aux_time;
    result = IP(insert_event_fn, 1712)(aux_event);
    if (result != 0) {
        uint32_t saved = U32(env, 68);
        U8(env, 149) = 0;
        U32(env, 16) = saved;
    }
    return result;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t llm_sync_cancel_cc_act_id[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*pointer_fn)(void *);
typedef void (*complete_fn)(uint32_t, uint32_t);
typedef uint32_t (*lookup_fn)(const uint8_t *, uint32_t);
/* r_ip_funcs_p[150] = r_lld_per_adv_list_add(index, address, address_type, sid):
   retail passes the raw activity[40] byte in a3 (lbu a3,40(a4)). */
typedef void (*update_fn)(uint32_t, const uint8_t *, uint32_t, uint32_t);
typedef void (*assert_err_fn)(uint32_t, const char *, uint32_t);
typedef void (*assert_param_fn)(uint32_t, uint32_t, const char *, uint32_t);

#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))

static inline uint16_t load16(const uint8_t *p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t load32(const uint8_t *p)
{
    return *(const alias_u32 *)p;
}

static inline void store16(uint8_t *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static inline void store32(uint8_t *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static inline uint8_t *activity_at(const uint8_t *env, uint32_t offset)
{
    return (uint8_t *)(uintptr_t)load32(env + 8) + offset;
}

uint32_t f_lld_per_adv_rx_end_ind_handler_hack(uint32_t unused,
                                            uint32_t indication)
{
    (void)unused;

    const uint8_t *ind = (const uint8_t *)(uintptr_t)indication;
    uint32_t id = ind[0];
    uint32_t offset = 68u * id;
    uint8_t *activity = activity_at(p_llm_env, offset);
    uint32_t state = activity[64];
    uint32_t activity_type = activity[65];

    if (state == 14u) {
        uint32_t status = ind[1];
        if (status == 0u || status == 8u) {
            llm_sync_cancel_cc_act_id[0] = UINT8_MAX;
            if (status == 0u)
                SLOT(r_ip_funcs_p, 1208, complete_fn)(0x2045u, 0u);

            uint8_t *event = SLOT(r_modules_funcs_p, 200, alloc_fn)(
                0x1104u, 0u, 62u, 18u);
            store16(event, status == 0u ? 0x440eu : 0x3e0eu);
            store16(event + 2, (uint16_t)id);
            activity = activity_at(p_llm_env, offset);
            event[4] = activity[40];
            event[5] = activity[65];

            void *(*volatile copy)(void *, const void *, size_t) = memcpy;
            copy(event + 6, activity + 4, 6u);

            event[12] = 1;
            store16(event + 14, 6);
            event[16] = 0;
            SLOT(r_ip_funcs_p, 140, pointer_fn)(event);
        } else {
            SLOT(r_plf_funcs_p, 12, assert_param_fn)(
                id, status, "llm_scan.c", 0xbe4u);
        }

        activity = activity_at(p_llm_env, offset);
        uint32_t allocation = load32(activity);
        SLOT(r_modules_funcs_p, 216, pointer_fn)(
            (void *)(uintptr_t)(allocation - 12u));
        store32(activity_at(p_llm_env, offset), 0u);
    } else if (state == 15u || state == 16u) {
        uint8_t *key = activity + 4;
        SLOT(r_ip_funcs_p, 1780, pointer_fn)(activity + 12);
        uint32_t index = SLOT(r_ip_funcs_p, 1224, lookup_fn)(
            key, activity_type);

        if (index <= 11u) {
            const uint8_t *env = p_llm_env;
            const uint8_t *entry = env + 10u * index;
            if ((entry[45] & 4u) != 0u) {
                uint32_t mask = load16(entry + 42);
                uint32_t sid = activity_at(env, offset)[40];
                if (((mask >> (sid & 31u)) & 1u) != 0u)
                    SLOT(r_ip_funcs_p, 600, update_fn)(
                        index, key, activity_type, sid);
            }
        }

        state = activity_at(p_llm_env, offset)[64];
        if (state == 16u) {
            SLOT(r_ip_funcs_p, 1208, complete_fn)(0x2046u, 0u);
        } else if (state == 15u) {
            uint8_t *event = SLOT(r_modules_funcs_p, 200, alloc_fn)(
                0x1104u, 0u, 62u, 4u);
            event[0] = 16;
            store16(event + 2, (uint16_t)id);
            SLOT(r_ip_funcs_p, 140, pointer_fn)(event);
        }

        uint32_t destination = load16(activity_at(p_llm_env, offset) + 42);
        if (destination != 255u) {
            uint8_t *message = SLOT(r_modules_funcs_p, 200, alloc_fn)(
                1u, destination, 0u, 8u);
            store16(message, (uint16_t)id);
            activity = activity_at(p_llm_env, offset);
            message[2] = activity[64] == 16u ? 22 : 8;
            uint8_t value = activity[41];
            message[6] = 0;
            store16(message + 4, 0);
            message[3] = value;
            SLOT(r_modules_funcs_p, 224, pointer_fn)(message);
        }
    } else {
        SLOT(r_plf_funcs_p, 8, assert_err_fn)(0u, "llm_scan.c", 0xbefu);
    }

    activity_at(p_llm_env, offset)[64] = 0;
    return 0;
}

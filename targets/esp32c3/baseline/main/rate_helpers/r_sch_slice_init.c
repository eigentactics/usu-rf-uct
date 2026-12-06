/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t sch_slice_env[];
extern uint8_t sch_slice_params[];
extern uint8_t rwip_param[];

/* Keep the external call even when memset is recognized as a builtin. */
extern void *slice_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t slice_word __attribute__((__may_alias__));
typedef uint16_t slice_halfword __attribute__((__may_alias__));
typedef uint32_t (*slice_param_get)(uint32_t, uint8_t *, uint8_t *);
typedef slice_param_get slice_param_slot __attribute__((__may_alias__));

uint32_t r_sch_slice_init(uint32_t mode)
{
    uint32_t result = (uint8_t)(mode - 1u);

    if (result > 1u)
        return result;

    slice_memset(sch_slice_env, 0, 96);
    *(slice_word *)(sch_slice_env + 4) = UINT32_MAX;
    *(slice_word *)sch_slice_params = UINT32_MAX;

    uint8_t length = 2;
    slice_param_get get = *(const slice_param_slot *)rwip_param;
    result = get(23u, &length, sch_slice_env + 92);

    if (result != 0u)
        *(slice_halfword *)(sch_slice_env + 92) = 0x57e4u;

    *(slice_halfword *)(sch_slice_params + 4) =
        *(const slice_halfword *)(sch_slice_env + 92);

    return result;
}

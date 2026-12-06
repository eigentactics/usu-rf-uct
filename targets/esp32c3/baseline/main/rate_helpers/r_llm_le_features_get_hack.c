/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint8_t llm_local_le_feats[];
extern uint8_t llm_local_le_feats_42[8];

uint32_t r_llm_le_features_get_hack(void)
{
    typedef const uint8_t *(*config_get_fn)(void);
    const uint8_t *config = ((config_get_fn)r_plf_funcs_p[60])();

    return (uint32_t)(uintptr_t)(config[24] != 0
                               ? llm_local_le_feats
                               : llm_local_le_feats_42);
}

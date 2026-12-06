/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const void *r_sdk_config_get_opts_ext(void);
extern const uint8_t llm_local_le_feats[];

/*
 * This name must resolve to the original .LANCHOR1 relocation target.
 * If the anchor is object-local, the build must expose it or provide a
 * link-visible alias at the same address. The disassembly does not
 * identify the underlying object or its contents.
 */
extern const uint8_t llm_features_anchor[] __asm__("w59_llm_LANCHOR1");

const uint8_t *r_llm_le_features_get_hack(void)
{
    const volatile uint8_t *opts = r_sdk_config_get_opts_ext();

    return opts[24] != 0 ? llm_local_le_feats : llm_features_anchor;
}

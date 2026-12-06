/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern unsigned char *p_llm_env;
extern uint32_t r_llm_env_adv_dup_filt_init(void);
extern void r_assert_err(const char *condition, const char *file, int line);

/*
 * The disassembly identifies .LC0 but does not include its bytes.
 * To preserve the assertion call, provide this symbol with the exact
 * contents of .LC0 from llm_scan.o. The local label itself is not
 * linkable from a separate translation unit.
 */
extern const char llm_scan_lc0[] __asm__("w59_llm_scan_LC0");

uint32_t r_llm_env_adv_dup_filt_init_eco(void)
{
    const unsigned char *env = p_llm_env;
    uint32_t word;

    if (env[215] == 2)
        return r_llm_env_adv_dup_filt_init();

    memcpy(&word, env + 204, sizeof word);
    if (word != 0)
        r_assert_err(NULL, llm_scan_lc0, 1704);

    return 1;
}

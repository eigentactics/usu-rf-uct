/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/*
 * The original tail-jumps to wifi_log on failure. Forward the arguments
 * without changing ra, so the caller receives whatever wifi_log leaves in a0
 * despite its void declaration.
 */
extern int wapi_asue_log_tail(unsigned, unsigned, unsigned, const char *);

__asm__(
    ".pushsection .text.wapi_asue_log_tail,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".local wapi_asue_log_tail\n"
    ".type wapi_asue_log_tail, @function\n"
    "wapi_asue_log_tail:\n"
    "tail wifi_log\n"
    ".size wapi_asue_log_tail, .-wapi_asue_log_tail\n"
    ".popsection\n"
);

int wapi_sm_asue_challenge(uint8_t *out, uint32_t len)
{
    typedef int (*random_fn)(uint8_t *, uint32_t);
    random_fn get_random = (random_fn)g_osi_funcs_p[316 / 4];
    int result = get_random(out, len);

    if (result < 0)
        return wapi_asue_log_tail(1u, 4u, 1u, "WAPI: wapi_sm_asue_challenge failed to assign random value");

    return result;
}

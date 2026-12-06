/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

/* Keep these as external memcpy calls, even with builtins enabled. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");

typedef const uint8_t *(*config_fn)(void *, uint32_t, uint32_t);
typedef uint32_t (*proc_id_fn)(uint32_t, uint32_t);
typedef uint8_t *(*proc_get_fn)(uint32_t, uint32_t);
typedef uint32_t (*proc_state_fn)(uint8_t *);
typedef void (*proc_continue_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);

static uint8_t *link_env(uint32_t link)
{
    const uint8_t *p = llc_env + 4u * link;
    uint32_t addr = (uint32_t)p[0]
                  | ((uint32_t)p[1] << 8)
                  | ((uint32_t)p[2] << 16)
                  | ((uint32_t)p[3] << 24);
    return (uint8_t *)(uintptr_t)addr;
}

uint32_t f_llc_encrypt_ind_handler(void *arg, uint32_t message,
                                   uint32_t destination)
{
    const uint32_t link = destination >> 8;
    const uint8_t *config =
        ((config_fn)r_plf_funcs_p[14])(arg, message, destination);

    if (link >= config[13])
        return 0;

    uint8_t *env = link_env(link);
    if (env == NULL || (env[68] & 3u) == 3u)
        return 0;

    const volatile uint8_t *flags = env + 66;
    const uint8_t *ind = (const uint8_t *)(uintptr_t)message;
    proc_id_fn local_id = (proc_id_fn)r_ip_funcs_p[414];
    uint8_t *proc;
    uint32_t state;
    unsigned continue_slot;

    if ((*flags & 1u) && local_id(link, 0) == 3u) {
        proc = ((proc_get_fn)r_ip_funcs_p[413])(link, 0);
        state = ((proc_state_fn)r_ip_funcs_p[416])(proc);

        if (state == 3u) {
            copy_bytes(proc + 32, ind + 1, 4);
            copy_bytes(proc + 40, ind + 5, 8);
        } else if (state == 6u) {
            copy_bytes(proc + 16, ind + 1, 16);
        } else {
            report_fn report = (report_fn)r_plf_funcs_p[3];
            state = ((proc_state_fn)r_ip_funcs_p[416])(proc);
            report(link, state, "llc_encrypt.c", 0x8c4u);
        }
        continue_slot = 357;
    } else {
        if (*flags & 1u)
            return 0;
        if (((proc_id_fn)r_ip_funcs_p[414])(link, 1) != 3u)
            return 0;

        proc = ((proc_get_fn)r_ip_funcs_p[413])(link, 1);
        state = ((proc_state_fn)r_ip_funcs_p[416])(proc);

        if (state == 13u) {
            copy_bytes(proc + 36, ind + 1, 4);
            copy_bytes(proc + 48, ind + 5, 8);
        } else if (state == 15u) {
            copy_bytes(proc + 16, ind + 1, 16);
        } else {
            report_fn report = (report_fn)r_plf_funcs_p[3];
            state = ((proc_state_fn)r_ip_funcs_p[416])(proc);
            report(link, state, "llc_encrypt.c", 0x8dfu);
        }
        continue_slot = 359;
    }

    void **ip = r_ip_funcs_p;
    proc_continue_fn advance = (proc_continue_fn)ip[continue_slot];
    state = ((proc_state_fn)ip[416])(proc);
    advance(link, state, 0);
    return 0;
}

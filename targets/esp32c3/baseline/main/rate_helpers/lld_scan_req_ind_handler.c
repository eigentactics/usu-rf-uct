/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void (*scan_req_assert_fn)(int, int, const char *, int);
typedef void *(*scan_req_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*scan_req_send_fn)(void *);

static void *scan_req_load_ptr(const unsigned char *p)
{
    uint32_t address = (uint32_t)p[0]
                     | ((uint32_t)p[1] << 8)
                     | ((uint32_t)p[2] << 16)
                     | ((uint32_t)p[3] << 24);
    return (void *)(uintptr_t)address;
}

uint32_t lld_scan_req_ind_handler(void *unused, void *indication)
{
    (void)unused;

    const unsigned char *ind = indication;
    unsigned int index = ind[0];
    const unsigned char *env = p_llm_env;
    const unsigned char *sets = scan_req_load_ptr(env + 8);
    const unsigned char *entry = sets + 68u * index;
    unsigned int state = entry[64];
    const unsigned char *params = scan_req_load_ptr(entry);

    if (state != 2u && state != 3u) {
        scan_req_assert_fn report = (scan_req_assert_fn)r_plf_funcs_p[3];
        report((int)index, (int)state, "llm_adv.c", 0x0d49);
    }

    if (params[25] != 0) {
        scan_req_alloc_fn alloc = (scan_req_alloc_fn)r_modules_funcs_p[50];
        unsigned char *event = alloc(0x1104, 0, 0x003e, 9);

        event[0] = 0x13;
        event[1] = params[0];
        event[2] = ind[1];

        /* Keep the external call even when fixed-size copies are inlined. */
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy(event + 3, ind + 2, 6);

        scan_req_send_fn send = (scan_req_send_fn)r_ip_funcs_p[35];
        send(event);
    }

    return 0;
}

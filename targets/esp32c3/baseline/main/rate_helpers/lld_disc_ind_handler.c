/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef void (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*proc_notify_fn)(uint32_t, uint32_t, uint32_t, void *);
typedef uint32_t (*proc_get_fn)(uint32_t, uint32_t);
typedef void (*disc_finish_fn)(uint32_t);

static const char source_file[] = "llc_disconnect.c";

uint32_t lld_disc_ind_handler(uint32_t msg_id, void *param, uint32_t dest_id)
{
    (void)msg_id;

    uint32_t link_id = dest_id >> 8;
    const uint8_t *slot = llc_env + 4u * link_id;
    uint32_t env_addr = (uint32_t)slot[0]
                      | ((uint32_t)slot[1] << 8)
                      | ((uint32_t)slot[2] << 16)
                      | ((uint32_t)slot[3] << 24);

    if (env_addr == 0) {
        report_fn report = (report_fn)r_plf_funcs_p[12 / 4];
        report(link_id, 0, source_file, 356);
    }

    uint8_t reason = *(const uint8_t *)param;
    uint8_t *disc = (uint8_t *)(uintptr_t)(env_addr + 70u);
    if (reason != 22) {
        disc[0] = reason;
        disc[1] = 0;
    }
    disc[3] = 1;

    for (uint32_t proc = 0; proc < 2; ++proc) {
        proc_notify_fn notify = (proc_notify_fn)r_ip_funcs_p[1648 / 4];
        notify(link_id, proc, 0, disc);

        proc_get_fn get = (proc_get_fn)r_ip_funcs_p[1656 / 4];
        if (get(link_id, proc) != 0) {
            report_fn report = (report_fn)r_plf_funcs_p[12 / 4];
            get = (proc_get_fn)r_ip_funcs_p[1656 / 4];
            uint32_t value = get(link_id, proc);
            report(link_id, value, source_file, proc == 0 ? 370u : 373u);
        }
    }

    disc_finish_fn finish = (disc_finish_fn)r_ip_funcs_p[1692 / 4];
    finish(link_id);
    return 0;
}

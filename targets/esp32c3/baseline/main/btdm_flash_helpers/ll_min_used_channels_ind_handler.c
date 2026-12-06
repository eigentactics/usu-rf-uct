/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern unsigned char *llc_env[];
extern uint32_t r_co_nb_good_le_channels(const void *channel_map);
extern void *r_ke_msg_alloc(uint32_t msg_id, uint32_t dest_id,
                            uint32_t src_id, uint32_t param_len);
extern void r_llc_proc_state_set(void *proc, uint32_t link_id,
                                 uint32_t state);
extern void r_llc_ch_map_up_proc_err_cb(void);
extern void r_ke_msg_send(void *param);

uint32_t ll_min_used_channels_ind_handler(uint32_t link_id,
                                           const unsigned char *ind)
{
    unsigned char *env = llc_env[link_id];
    uint16_t flags;
    unsigned char minimum;
    uint32_t good_channels;

    memcpy(&flags, env + 66, sizeof flags);
    if ((flags & 1u) == 0)
        return 36;

    if ((ind[1] & 7u) == 0)
        return 48;

    minimum = ind[2];
    if (minimum < 2 || minimum > 37)
        return 48;

    good_channels = r_co_nb_good_le_channels(env + 8);

    /* Reload both fields after the call, in the original store order. */
    env[30] = (unsigned char)(ind[1] & 7u);
    minimum = ind[2];
    env[31] = minimum;

    if (good_channels < minimum) {
        uint32_t task_id = (link_id << 8) | 1u;
        unsigned char *proc = r_ke_msg_alloc(269, task_id, task_id, 16);
        void (*err_cb)(void) = r_llc_ch_map_up_proc_err_cb;

        proc[4] = 6;
        r_llc_proc_state_set(proc, link_id, 0);
        memcpy(proc, &err_cb, sizeof err_cb);
        r_ke_msg_send(proc);
    }

    return 0;
}

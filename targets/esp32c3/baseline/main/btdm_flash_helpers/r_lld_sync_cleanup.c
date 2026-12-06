/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *lld_sync_env[];

extern void r_ble_log_internal_x1(uintptr_t descriptor, uint32_t value);
extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest_id,
                            uint16_t src_id, uint16_t param_len);
extern void r_ke_msg_send(void *param);
extern void r_ke_free(void *ptr);

void r_lld_sync_cleanup(uint32_t activity_id, uint32_t reason)
{
    void *volatile *slot = &lld_sync_env[activity_id];
    const unsigned char *env = *slot;

    if (env == NULL)
        return;

    uint16_t field;
    memcpy(&field, env + 74, sizeof field);

    uint32_t log_value = (uint32_t)field |
                         (activity_id << 16) |
                         (reason << 24);
    r_ble_log_internal_x1((uintptr_t)0x40050154u, log_value);

    unsigned char *msg = r_ke_msg_alloc(517, 0, 255, 2);
    msg[0] = (unsigned char)activity_id;
    msg[1] = (unsigned char)reason;
    r_ke_msg_send(msg);

    r_ke_free(*slot);
    *slot = NULL;
}

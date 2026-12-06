/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_fc_env[];

typedef uint16_t alias_uint16_t __attribute__((__may_alias__));

uint32_t r_hci_fc_acl_buf_size_set(uint32_t acl_buf_size, uint32_t acl_buf_count)
{
    if (acl_buf_size <= 250u)
        return 17u;

    *(alias_uint16_t *)(hci_fc_env + 2) = (uint16_t)acl_buf_count;
    return 0u;
}

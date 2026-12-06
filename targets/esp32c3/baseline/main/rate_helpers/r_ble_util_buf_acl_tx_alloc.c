/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef void (*critical_fn)(void);
typedef void *(*list_pop_fn)(void *);
typedef void (*list_push_fn)(void *, void *);
typedef void (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t (*check_fn)(uint32_t, void *);

static uint32_t acl_tx_offset(const void *node)
{
    const unsigned char *p = (const unsigned char *)node;
    return (uint32_t)p[4] | ((uint32_t)p[5] << 8);
}

uint32_t r_ble_util_buf_acl_tx_alloc(void *size_arg)
{
    if ((int32_t)(uintptr_t)size_arg > 256)
        return 0;

    ((critical_fn)r_osi_funcs_p[5])();
    void *node = ((list_pop_fn)r_modules_funcs_p[16])(
        (unsigned char *)p_ble_util_buf_env + 16);
    ((critical_fn)r_osi_funcs_p[6])();

    if (node == 0)
        return 0;

    uint32_t offset = acl_tx_offset(node);
    uint32_t index = (uint8_t)((offset - UINT32_C(0x9c00)) >> 10);

    if (index > 11)
        ((report_fn)r_plf_funcs_p[3])(index, offset, "ble_util_buf.c", 369);

    offset = acl_tx_offset(node);
    if (index < ((const unsigned char *)p_ble_util_buf_env)[443] ||
        ((check_fn)r_plf_funcs_p[39])(offset, size_arg) == 0)
        return acl_tx_offset(node);

    ((critical_fn)r_osi_funcs_p[5])();
    ((list_push_fn)r_modules_funcs_p[17])(
        (unsigned char *)p_ble_util_buf_env + 16, node);
    ((critical_fn)r_osi_funcs_p[6])();
    return 0;
}

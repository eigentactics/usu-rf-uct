/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

typedef void (*osi_callback_t)(void);

extern const unsigned char *volatile r_osi_funcs_p;
extern unsigned char *volatile p_ble_util_buf_env;

extern void *r_co_list_pop_front(void *list);
extern void r_co_list_push_back(void *list, void *node);
extern int32_t r_emi_alloc_em_mapping_by_offset(uint32_t offset, int32_t size);
extern void r_ble_log_internal_x2(uint32_t event, uintptr_t arg1,
                                  uint32_t arg2);

extern void r_assert_param(uint32_t param0, uint32_t param1, const char *file, int line);
/* "ble_util_buf.c", .LC0 of ble_util_buf.o, exported by the archive rewrite. */
extern const char ble_util_buf_file[] __asm__("w59_ble_util_buf_LC0");
static void call_osi(unsigned int offset)
{
    const unsigned char *table = r_osi_funcs_p;
    osi_callback_t callback;

    memcpy(&callback, table + offset, sizeof callback);
    callback();
}

static uint16_t load_acl_offset(const unsigned char *node)
{
    uint16_t offset;

    memcpy(&offset, node + 4, sizeof offset);
    return offset;
}

uint16_t r_ble_util_buf_acl_tx_alloc(int32_t size)
{
    if (size > 256)
        return 0;

    call_osi(20);
    unsigned char *node = r_co_list_pop_front(p_ble_util_buf_env + 16);
    call_osi(24);

    if (node == NULL)
        return 0;

    uint8_t index = (uint8_t)(((uint32_t)load_acl_offset(node)
                              - UINT32_C(0x9c00)) >> 10);

    if (index > 11)
        r_assert_param(index, load_acl_offset(node), ble_util_buf_file, 369);

    unsigned char *env = p_ble_util_buf_env;
    uint16_t offset = load_acl_offset(node);

    if (index >= env[443] &&
        r_emi_alloc_em_mapping_by_offset(offset, size) != 0) {
        call_osi(20);
        r_co_list_push_back(p_ble_util_buf_env + 16, node);
        call_osi(24);
        return 0;
    }

    uint32_t log_arg = ((uint32_t)index << 16) | load_acl_offset(node);
    r_ble_log_internal_x2(UINT32_C(0x20e3006b), (uintptr_t)node, log_arg);
    return load_acl_offset(node);
}

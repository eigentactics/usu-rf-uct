/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

typedef void (*osi_hook_t)(void);

extern unsigned char *volatile p_ble_util_buf_env;
extern const unsigned char *volatile r_osi_funcs_p;

extern uint32_t r_emi_free_em_mapping_by_offset(uint32_t offset);
extern void r_co_list_push_front(void *list, void *node);
extern void r_co_list_push_back(void *list, void *node);
extern uint32_t r_ble_log_internal_x2(uint32_t event, const void *node,
                                     uint32_t value);

extern void r_assert_param(uint32_t param0, uint32_t param1, const char *file, int line);
/* "ble_util_buf.c", .LC0 of ble_util_buf.o, exported by the archive rewrite. */
extern const char ble_util_buf_file[] __asm__("w59_ble_util_buf_LC0");
_Static_assert(sizeof(void *) == 4, "requires the RV32 ILP32 ABI");
_Static_assert(sizeof(osi_hook_t) == 4, "requires 32-bit function pointers");

static void call_osi_hook(unsigned int byte_offset)
{
    const unsigned char *table = r_osi_funcs_p;
    osi_hook_t hook;

    memcpy(&hook, table + byte_offset, sizeof hook);
    hook();
}

uint32_t r_ble_util_buf_acl_tx_free(uint32_t offset)
{
    const uint32_t slot = ((offset - UINT32_C(0x9c00)) >> 10) & UINT32_C(0xff);
    const uint32_t node_offset = (slot + 33u) * 8u;
    unsigned char *env;
    int push_front;

    if (slot > 11u)
        r_assert_param(slot, offset, ble_util_buf_file, 406);

    env = p_ble_util_buf_env;
    push_front = slot < env[443];

    if (!push_front)
        r_emi_free_em_mapping_by_offset(offset);

    call_osi_hook(20);
    env = p_ble_util_buf_env;
    if (push_front)
        r_co_list_push_front(env + 16, env + node_offset);
    else
        r_co_list_push_back(env + 16, env + node_offset);

    call_osi_hook(24);
    env = p_ble_util_buf_env;
    return r_ble_log_internal_x2(UINT32_C(0x20e3006c), env + node_offset,
                                 offset | (slot << 16));
}

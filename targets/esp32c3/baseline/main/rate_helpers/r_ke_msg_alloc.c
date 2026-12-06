/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef void *(*ke_alloc_fn)(uint32_t size, uint32_t heap);
typedef void (*ke_assert_fn)(uint32_t condition, const char *file, uint32_t line);

struct ke_msg_header {
    uint32_t next;
    uint16_t id;
    uint16_t dest_id;
    uint16_t src_id;
    uint16_t param_len;
};

uint32_t r_ke_msg_alloc(void *id, uint32_t dest_id, uint32_t src_id,
                        uint32_t param_len)
{
    ke_alloc_fn alloc = (ke_alloc_fn)r_modules_funcs_p[72];
    void *base = alloc(param_len + UINT32_C(12), UINT32_C(2));

    if (base == NULL) {
        ke_assert_fn report = (ke_assert_fn)r_plf_funcs_p[2];
        report(0, "ke_msg.c", 55);
    }

    volatile struct ke_msg_header *header = base;
    header->id = (uint16_t)(uintptr_t)id;
    header->dest_id = (uint16_t)dest_id;
    header->src_id = (uint16_t)src_id;
    header->param_len = (uint16_t)param_len;
    header->next = UINT32_MAX;

    unsigned char *payload = (unsigned char *)base + 12;
    memset(payload, 0, (size_t)param_len);
    return (uint32_t)(uintptr_t)payload;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *r_ke_malloc(uint32_t size, uint8_t type);
extern void r_assert_err(const char *condition, const char *file, int line);
extern void r_ble_log_internal_x1(uint32_t tag, uintptr_t arg);

/* Keep the external memset call, even when the payload length is zero. */
extern void *ke_msg_memset(void *dst, int value, size_t size)
    __asm__("memset");

struct ke_msg_header {
    uint32_t next;
    uint16_t id;
    uint16_t dest_id;
    uint16_t src_id;
    uint16_t param_len;
};

_Static_assert(sizeof(struct ke_msg_header) == 12, "message header size");
_Static_assert(offsetof(struct ke_msg_header, id) == 4, "message ID offset");
_Static_assert(offsetof(struct ke_msg_header, dest_id) == 6, "destination offset");
_Static_assert(offsetof(struct ke_msg_header, src_id) == 8, "source offset");
_Static_assert(offsetof(struct ke_msg_header, param_len) == 10, "length offset");

void *r_ke_msg_alloc(uint16_t id, uint16_t dest_id, uint16_t src_id,
                     uint16_t param_len)
{
    void *base = r_ke_malloc((uint32_t)param_len + 12u, 2u);
    if (base == NULL) {
        /* The disassembly does not include the exact .LC0 filename. */
        r_assert_err(NULL, "ke_msg.c", 55);
    }

    volatile struct ke_msg_header *header = base;
    header->src_id = src_id;
    header->next = UINT32_MAX;
    header->id = id;
    header->dest_id = dest_id;
    header->param_len = param_len;

    void *payload = (unsigned char *)base + 12u;
    ke_msg_memset(payload, 0, param_len);
    r_ble_log_internal_x1(UINT32_C(0x204a0236), (uintptr_t)base);
    return payload;
}

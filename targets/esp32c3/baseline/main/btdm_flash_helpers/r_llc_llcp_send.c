/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * Bind these references to the original descriptor table and assertion
 * string. If the labels are local to llc_llcp.o, export aliases at their
 * addresses and override the corresponding symbol names when compiling.
 * The function disassembly does not contain the bytes of either object.
 */
#ifndef LLC_LLCP_DESCRIPTOR_SYMBOL
#define LLC_LLCP_DESCRIPTOR_SYMBOL "w59_llc_llcp_LANCHOR1"
#endif

#ifndef LLC_LLCP_ASSERT_STRING_SYMBOL
#define LLC_LLCP_ASSERT_STRING_SYMBOL "w59_llc_llcp_LC0"
#endif

struct llcp_descriptor {
    uint32_t opaque0;
    const char *format;
    uint16_t size;
    uint16_t opaque10;
};

struct llcp_tx_item {
    uint32_t link;
    uint32_t callback_word;
    uint8_t length;
    uint8_t payload[];
};

_Static_assert(sizeof(void *) == 4, "RV32 ILP32 required");
_Static_assert(sizeof(struct llcp_descriptor) == 12, "descriptor stride");
_Static_assert(offsetof(struct llcp_descriptor, format) == 4, "format offset");
_Static_assert(offsetof(struct llcp_descriptor, size) == 8, "size offset");
_Static_assert(offsetof(struct llcp_tx_item, callback_word) == 4, "callback offset");
_Static_assert(offsetof(struct llcp_tx_item, length) == 8, "length offset");
_Static_assert(offsetof(struct llcp_tx_item, payload) == 9, "payload offset");

extern const struct llcp_descriptor llcp_descriptors[]
    __asm__(LLC_LLCP_DESCRIPTOR_SYMBOL);
extern const char llcp_assert_string[]
    __asm__(LLC_LLCP_ASSERT_STRING_SYMBOL);
extern uint8_t *volatile llc_env[];

extern void *r_ke_malloc(uint32_t size, uint32_t heap);
extern uint32_t r_co_util_pack(uint8_t *dst, const uint8_t *src,
                               uint16_t *length, uint32_t src_size,
                               const char *format);
extern void r_ble_log_internal_hex(uint32_t tag, uint32_t length,
                                   const uint8_t *data);
extern void r_co_list_push_back(void *list, void *item);

/* Register-level declarations: each exit passes through the final call's a0. */
extern uint32_t r_assert_param(uint32_t arg0, uint32_t arg1,
                               const char *file, uint32_t line);
extern uint32_t r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern uint32_t r_llc_llcp_tx_check_hack(uint32_t link_id);

uint32_t r_llc_llcp_send(uint32_t link_id, const uint8_t *pdu,
                         uint32_t callback_word)
{
    uint8_t *env = llc_env[link_id];

    if (pdu == NULL)
        return r_assert_param(link_id, UINT32_C(0xffff),
                              llcp_assert_string, 849);

    uint32_t opcode = pdu[0];
    if (env == NULL || opcode > 34)
        return r_assert_param(link_id, opcode, llcp_assert_string, 849);

    uint16_t length = llcp_descriptors[opcode].size;
    struct llcp_tx_item *item = r_ke_malloc((uint32_t)length + 12u, 2);
    opcode = pdu[0];
    item->callback_word = callback_word;

    uint8_t *payload = item->payload;
    uint32_t status = r_co_util_pack(payload, pdu, &length, 48,
                                     llcp_descriptors[opcode].format);
    if (status != 0)
        (void)r_assert_param(status, pdu[0], llcp_assert_string, 827);

    (void)r_ble_log_internal_x1(UINT32_C(0x406f00b5),
                                ((uint32_t)pdu[0] << 8) | link_id);
    r_ble_log_internal_hex(UINT32_C(0x406f00b6), length, payload);

    if (status != 0)
        return r_ble_log_internal_x1(UINT32_C(0x806f00b7),
                                     ((uint32_t)pdu[0] << 16) |
                                     (status << 8) | link_id);

    item->length = (uint8_t)length;
    r_co_list_push_back(env + 40, item);
    return r_llc_llcp_tx_check_hack(link_id);
}

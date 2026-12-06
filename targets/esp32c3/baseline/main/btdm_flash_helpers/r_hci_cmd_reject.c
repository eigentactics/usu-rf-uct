/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The listing gives relocations to .LC0, .LC1, and .LC2, but does not
 * include their contents. The link must supply these three objects
 * with the exact bytes from hci_tl.o. In particular, the comparison
 * operands are fixed byte sequences, not inferred format strings.
 */
extern const char hci_cmd_reject_lc0[] __asm__("w59_hci_tl_LC0");
extern const unsigned char hci_cmd_reject_lc1[2] __asm__("w59_hci_tl_LC1");
extern const unsigned char hci_cmd_reject_lc2[3] __asm__("w59_hci_tl_LC2");

/* Model the observable RV32 a0 result, independent of source prototypes. */
/* r_co_util_unpack(out, in, out_len, in_len, format) */
extern uint32_t r_co_util_unpack(void *, const void *, uint16_t *, uint32_t,
                                 const void *);
extern unsigned char *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t r_hci_send_2_host(void *);
extern uint32_t r_assert_param(uint32_t, uint32_t, const char *, uint32_t);

/* Keep these as external calls rather than compiler builtins. */
extern int hci_reject_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");
extern void *hci_reject_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

struct hci_reject_descriptor {
    unsigned char prefix[2];
    unsigned char flags;
    unsigned char reserved[5];
    uintptr_t return_format;
};

_Static_assert(sizeof(uintptr_t) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct hci_reject_descriptor, return_format) == 8,
               "unexpected descriptor layout");

typedef uint8_t (*hci_reject_unpack_fn)(void *, const void *, uint16_t *,
                                       uint32_t);

uint32_t r_hci_cmd_reject(const struct hci_reject_descriptor *desc,
                          uint32_t opcode, uint32_t status,
                          const unsigned char *command_params)
{
    unsigned char *event;
    uintptr_t format_word;
    uint16_t event_length;
    uint32_t unpack_result;

    if (desc == NULL) {
        event = r_ke_msg_alloc(0x1101, 0, opcode, 1);
        event[0] = (unsigned char)status;
        return r_hci_send_2_host(event);
    }

    format_word = desc->return_format;
    if (format_word == 0) {
        event = r_ke_msg_alloc(0x1102, 0, opcode, 1);
        event[0] = (unsigned char)status;
        return r_hci_send_2_host(event);
    }

    if (desc->flags & 0x80) {
        hci_reject_unpack_fn unpack = (hci_reject_unpack_fn)format_word;
        unpack_result = unpack(NULL, NULL, &event_length, 0);
    } else {
        /* Sizing pass over the return format, which retail leaves in a4
         * (lw a4, 8(a0)); a NULL format asserts in r_co_util_unpack. */
        unpack_result = r_co_util_unpack(NULL, NULL, &event_length, 0xffff,
                                         (const void *)format_word);
    }

    if (unpack_result != 0)
        return r_assert_param(unpack_result, opcode, hci_cmd_reject_lc0, 447);

    const void *format = (const void *)desc->return_format;
    int first_match = hci_reject_memcmp(format, hci_cmd_reject_lc1, 2) == 0;
    uint32_t length = event_length;

    if (first_match) {
        event = r_ke_msg_alloc(0x1101, 0, opcode, length);
        event[0] = (unsigned char)status;
        event[2] = command_params[0];
        event[3] = command_params[1];
    } else {
        int second_match =
            hci_reject_memcmp(format, hci_cmd_reject_lc2, 3) == 0;
        event = r_ke_msg_alloc(0x1101, 0, opcode, length);
        event[0] = (unsigned char)status;
        if (second_match)
            hci_reject_memcpy(event + 1, command_params, 6);
    }

    return r_hci_send_2_host(event);
}

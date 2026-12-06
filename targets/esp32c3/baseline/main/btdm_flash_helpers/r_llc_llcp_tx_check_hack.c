/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * llc_llcp.o locals, exported by the archive rewrite:
 *   .LANCHOR0  llc_enc_state block (the pending mask is at byte offset 2)
 *   .LANCHOR1  llcp_pdu_handler, 12-byte opcode records
 *   .LC0       the assertion file name
 */

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4,
               "This translation unit requires RV32 ILP32");

extern unsigned char llc_env[];
extern unsigned char llcp_tx_anchor0[] __asm__("w59_llc_llcp_LANCHOR0");
extern const unsigned char llcp_tx_anchor1[] __asm__("w59_llc_llcp_LANCHOR1");
extern const char llcp_tx_assert_lc0[] __asm__("w59_llc_llcp_LC0");

extern unsigned char *r_ble_util_buf_llcp_tx_alloc(void);
extern void r_assert_err(const void *, const char *, int);
extern void *r_emi_get_mem_addr_by_offset(uint32_t);
extern uint32_t r_lld_con_llcp_tx(uint32_t, void *);
extern void r_co_list_extract(void *, void *);

/* The original tail calls leave the callee's a0 value intact. */
extern uint32_t r_ble_util_buf_llcp_tx_free(uint32_t);
extern uint32_t r_co_list_push_front(void *, void *);

/* Keep the external memcpy call rather than expanding it as a builtin. */
extern void *llcp_tx_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t load8(const void *p)
{
    return *(const volatile unsigned char *)p;
}

static inline uint32_t load16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

static inline unsigned char *load_pointer(const void *p)
{
    return (unsigned char *)(uintptr_t)*(const volatile alias_u32 *)p;
}

static inline void store16(void *p, uint32_t value)
{
    *(volatile alias_u16 *)p = (uint16_t)value;
}

uint32_t r_llc_llcp_tx_check_hack(uint32_t link_id)
{
    unsigned char *env = load_pointer(llc_env + (link_id << 2));

    if (load16(env + 66) & 2u)
        return link_id;

    uint32_t mask = load16(llcp_tx_anchor0 + 2);
    unsigned char *node = load_pointer(env + 40);
    uint32_t link_bit = UINT32_C(1) << (link_id & 31u);
    int restricted = (mask & link_bit) != 0;
    int at_head = 1;

    while (node != NULL) {
        uint32_t opcode = load8(node + 9);
        uint32_t state = (load8(env + 68) >> 2) & 3u;
        uint32_t permissions = load8(llcp_tx_anchor1 + 12u * opcode + 10u);
        uint32_t shift = state == 1u ? 2u : state == 2u ? 1u : state;

        if (((permissions >> shift) & 1u) &&
            (!restricted || opcode == 6u)) {
            if (restricted)
                store16(llcp_tx_anchor0 + 2, mask & ~link_bit);

            unsigned char *tx = r_ble_util_buf_llcp_tx_alloc();
            if (tx == NULL)
                r_assert_err(NULL, llcp_tx_assert_lc0, 933);

            size_t length = load8(node + 8);
            uint32_t offset = load16(tx + 4);
            void *destination = r_emi_get_mem_addr_by_offset(offset);
            llcp_tx_memcpy(destination, node + 9, length);

            *(volatile unsigned char *)(tx + 6) =
                (unsigned char)load8(node + 8);
            store16(env + 66, load16(env + 66) | 2u);

            if (r_lld_con_llcp_tx(link_id, tx) != 0)
                return r_ble_util_buf_llcp_tx_free(load16(tx + 4));

            if (at_head)
                return 0;

            r_co_list_extract(env + 40, node);
            return r_co_list_push_front(env + 40, node);
        }

        node = load_pointer(node);
        at_head = 0;
    }

    return (uint32_t)(uintptr_t)llcp_tx_anchor0;
}

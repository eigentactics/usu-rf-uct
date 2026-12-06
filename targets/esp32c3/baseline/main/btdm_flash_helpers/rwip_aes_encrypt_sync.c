/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *rwip_memcpy(void *dst, const void *src, size_t len)
    __asm__("memcpy");
extern void *r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_rwip_prevent_sleep_set_hack(uint32_t mask);
extern uintptr_t r_rwip_prevent_sleep_clear_hack(uint32_t mask);

struct rwip_osi_table {
    uint32_t reserved[5];
    void (*enter_critical)(void);
    void (*exit_critical)(void);
};

_Static_assert(offsetof(struct rwip_osi_table, enter_critical) == 20,
               "unexpected OSI enter slot offset");
_Static_assert(offsetof(struct rwip_osi_table, exit_critical) == 24,
               "unexpected OSI exit slot offset");

extern const struct rwip_osi_table *volatile r_osi_funcs_p;

/* enc_in_buf.0 of rwip_driver.o (.LANCHOR0), exported by the archive
   rewrite: retail stages the plaintext in this retained buffer. */
extern uint32_t aes_input[4] __asm__("w56_rwip_enc_in_buf");

#define RWIP_REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uintptr_t rwip_aes_encrypt_sync(const uint8_t *key, const void *input,
                               size_t len, void *output)
{
    volatile uint32_t *clear = aes_input;

    clear[0] = 0;
    clear[1] = 0;
    clear[2] = 0;
    clear[3] = 0;
    rwip_memcpy(aes_input, input, len);

    r_rwip_prevent_sleep_set_hack(32);
    void *emi_input = r_emi_get_mem_addr_by_offset(296);
    rwip_memcpy(emi_input, aes_input, 16);

    r_osi_funcs_p->enter_critical();

    RWIP_REG32(0x600310b4u) = load_le32(key);
    RWIP_REG32(0x600310b8u) = load_le32(key + 4);
    RWIP_REG32(0x600310bcu) = load_le32(key + 8);
    RWIP_REG32(0x600310c0u) = load_le32(key + 12);
    RWIP_REG32(0x600310c4u) = 296;
    RWIP_REG32(0x6003100cu) &= ~UINT32_C(0x80);
    RWIP_REG32(0x600310b0u) |= UINT32_C(1);

    while ((RWIP_REG32(0x600310b0u) & UINT32_C(1)) != 0) {
    }

    const void *emi_output = r_emi_get_mem_addr_by_offset(312);
    rwip_memcpy(output, emi_output, len);

    r_osi_funcs_p->exit_critical();

    /* Preserve the value in a0 returned by the original tail call. */
    return r_rwip_prevent_sleep_clear_hack(32);
}

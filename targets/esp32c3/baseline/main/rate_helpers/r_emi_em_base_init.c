/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t em_base_reg_lut[];
extern uint8_t g_bt_plf_log_level[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

typedef int32_t log_word_t __attribute__((__may_alias__));
typedef void *(*alloc_fn_t)(size_t);
typedef const uint8_t *(*config_fn_t)(void);
typedef void (*assert_fn_t)(int, int, const char *, int);
typedef void (*alloc_failure_fn_t)(void);

static int emi_log_enabled(void)
{
    return *(const volatile log_word_t *)(const void *)g_bt_plf_log_level > 2;
}

static void *emi_alloc_zeroed(size_t size)
{
    void *p = ((alloc_fn_t)r_osi_funcs_p[30])(size);
    if (p != NULL)
        memset(p, 0, size);
    return p;
}

static uint32_t emi_encode_pointer(const void *p)
{
    return ((uint32_t)(uintptr_t)p >> 2) & UINT32_C(0x3ffff);
}

static void emi_program_slot(unsigned int slot, uint32_t value, int enabled)
{
    uintptr_t map_addr = UINT32_C(0x60031204) + 4u * slot;
    uintptr_t enable_addr = slot < 32 ? UINT32_C(0x600312c4)
                                      : UINT32_C(0x600312c8);
    uint32_t bit = UINT32_C(1) << (slot & 31u);
    volatile uint32_t *enable_reg = (volatile uint32_t *)enable_addr;

    *(volatile uint32_t *)map_addr = value;
    uint32_t old = *enable_reg;
    *enable_reg = enabled ? (old | bit) : (old & ~bit);
}

uint32_t r_emi_em_base_init(void)
{
    static const struct {
        unsigned int offset;
        int size;
        const char *format;
    } fixed[] = {
        {0x0000,  328, "EM ET %04x, %p, len %d\n"},
        {0x0400, 1080, "EM CS %04x, %p, len %d\n"},
        {0x0c00,  616, "EM WL/RAL %04x, %p, len %d\n"},
        {0x1000,  200, "EM RXDESC %04x, %p, len %d\n"},
        {0x1400, 1260, "EM TXDESC %04x, %p, len %d\n"},
        {0x1c00,  540, "EM LLCP TX BUFFER %04x, %p, len %d\n"},
        {0x2000,  750, "EM ADV EXT HDR TX BUFFER %04x, %p, len %d\n"},
    };
    void *p;

    for (unsigned int i = 0; i < sizeof fixed / sizeof fixed[0]; ++i) {
        p = emi_alloc_zeroed((size_t)fixed[i].size);
        if (p == NULL)
            goto allocation_failed;

        if (emi_log_enabled())
            ets_printf(fixed[i].format, fixed[i].offset, p, fixed[i].size);

        emi_program_slot(i, (fixed[i].offset << 16) | emi_encode_pointer(p), 1);
    }

    for (int i = 0; i < 10; ++i) {
        unsigned int offset = 0x2400u + 0x800u * (unsigned int)i;
        if (emi_log_enabled())
            ets_printf("EM ADV DATA TX BUFFER[%d] %04x, NULL, len %d\n",
                       i, offset, 750);
        emi_program_slot(7u + (unsigned int)i, offset << 16, 0);
    }

    p = emi_alloc_zeroed(102);
    if (p == NULL)
        goto allocation_failed;

    if (emi_log_enabled())
        ets_printf("EM AUX CONNECT REQ TX BUFFER %04x, %p, len %d\n",
                   0x7400u, p, 102);
    emi_program_slot(17, UINT32_C(0x74000000) | emi_encode_pointer(p), 1);

    for (int i = 0; i < 9; ++i) {
        unsigned int offset = 0x7800u + 0x400u * (unsigned int)i;
        p = emi_alloc_zeroed(272);
        if (p == NULL)
            goto allocation_failed;

        if (emi_log_enabled())
            ets_printf("EM DATA RX BUFFER[%d] %04x, %p, len %d\n",
                       i, offset, p, 272);
        emi_program_slot(18u + (unsigned int)i,
                         (offset << 16) | emi_encode_pointer(p), 1);
    }

    int dynamic_len = 272;
    for (int i = 0; i < 12; ++i) {
        unsigned int offset = 0x9c00u + 0x400u * (unsigned int)i;
        unsigned int slot = 27u + (unsigned int)i;
        const uint8_t *config = ((config_fn_t)r_plf_funcs_p[14])();

        if (i < config[16]) {
            p = emi_alloc_zeroed(256);
            if (p == NULL)
                goto allocation_failed;

            if (emi_log_enabled())
                ets_printf("EM ACL TX STATIC BUFFER[%d] %04x, %p, len %d\n",
                           i, offset, p, 256);
            emi_program_slot(slot, (offset << 16) | emi_encode_pointer(p), 1);
            dynamic_len = 256;
        } else {
            if (emi_log_enabled())
                ets_printf("EM ACL TX DYNAMIC BUFFER[%d] %04x, NULL, len %d\n",
                           i, offset, dynamic_len);
            emi_program_slot(slot, offset << 16, 0);
        }
    }

    unsigned int last_slot = em_base_reg_lut[0xc8];
    if (last_slot != 38)
        ((assert_fn_t)r_plf_funcs_p[3])(39, (int)(last_slot + 1), "emi.c", 253);

    if (emi_log_enabled())
        ets_printf("FINAL EM IDX %d,\n", 39);

    emi_program_slot(39, UINT32_C(0xcc000000), 0);
    return 0;

allocation_failed:
    ((alloc_failure_fn_t)r_plf_funcs_p[41])();
    return 7;
}

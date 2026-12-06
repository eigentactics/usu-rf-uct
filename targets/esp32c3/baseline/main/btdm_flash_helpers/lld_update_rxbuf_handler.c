/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef void (*osi_callback_t)(void);

struct lld_osi_slots {
    uint32_t reserved[5];
    osi_callback_t enter;
    osi_callback_t leave;
};

_Static_assert(sizeof(uintptr_t) == 4, "Requires RV32 ILP32");
_Static_assert(offsetof(struct lld_osi_slots, enter) == 20, "OSI slot layout");
_Static_assert(offsetof(struct lld_osi_slots, leave) == 24, "OSI slot layout");

extern const volatile struct lld_osi_slots *volatile r_osi_funcs_p;
extern volatile uint8_t *volatile p_lld_env;
extern const volatile uint8_t sdk_cfg_priv_opts[];
extern volatile int32_t g_bt_plf_log_level;

extern uint32_t r_ble_util_buf_rx_alloc(void);
extern void r_ble_util_buf_rx_free(uint32_t buf, uint32_t arg);
extern void r_ble_util_data_rx_buf_reset(void);
extern uint32_t r_ble_util_buf_get_rx_buf_size(void);
extern uint32_t r_ble_util_buf_get_rx_buf_nb(void);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_assert_err(uint32_t arg, const char *file, uint32_t line);
extern void r_assert_param(uint32_t arg0, uint32_t arg1,
                           const char *file, uint32_t line);
extern int ets_printf(const char *format, ...);

/* .LC0 ("lld.c"), .LC1 and .LC6 (log formats) of lld.o, exported by the
   archive rewrite. */
extern const char lld_update_rxbuf_lc0[] __asm__("w59_lld_LC0");
extern const char lld_update_rxbuf_lc1[] __asm__("w59_lld_LC1");
extern const char lld_update_rxbuf_lc6[] __asm__("w59_lld_LC6");

static inline volatile uint16_t *rx_halfword(uint32_t byte_offset)
{
    return (volatile uint16_t *)
        (r_emi_get_mem_addr_by_offset(UINT32_C(0x1000)) + byte_offset);
}

int lld_update_rxbuf_handler(void)
{
    volatile uint32_t *const rx_index_reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x600312d0);
    volatile uint32_t *const rx_size_reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x600312d4);

    r_osi_funcs_p->enter();

    const uint32_t first =
        ((*rx_index_reg & UINT32_C(0x7fff)) - UINT32_C(0x1000)) / 20u;
    const uint32_t end = first + 10u;

    for (uint32_t i = first; i != end; ++i) {
        const uint32_t off = (uint32_t)((int32_t)i % 10) * 20u;
        const uint16_t buf = *rx_halfword(off + 18u);
        const uint16_t status = *rx_halfword(off);

        if ((status & 0x8000u) == 0 && buf != 0)
            r_ble_util_buf_rx_free(buf, 0);
    }

    for (;;) {
        const uint32_t buf = r_ble_util_buf_rx_alloc();
        if (buf == 0)
            break;
        r_ble_util_buf_rx_free(buf, 0);
    }

    r_ble_util_data_rx_buf_reset();
    uint32_t size = r_ble_util_buf_get_rx_buf_size();
    if (sdk_cfg_priv_opts[6] != 0)
        size += 3u;

    const uint16_t size16 = (uint16_t)size;
    if ((size16 & 0xfe00u) != 0)
        r_assert_err(0, lld_update_rxbuf_lc0, 0x286e);

    *rx_size_reg = (*rx_size_reg & ~UINT32_C(0x1ff)) | size16;
    if (g_bt_plf_log_level > 2)
        ets_printf(lld_update_rxbuf_lc1, (int32_t)size);

    for (uint32_t i = first; i != end; ++i) {
        const uint32_t off = (uint32_t)((int32_t)i % 10) * 20u;
        const uint16_t next_status = *rx_halfword(off + 2u);
        *rx_halfword(off + 2u) = (uint16_t)(next_status | 0x8000u);

        const uint32_t count = r_ble_util_buf_get_rx_buf_nb();
        if ((int32_t)i >= (int32_t)(first + count)) {
            *rx_halfword(off + 18u) = 0;
            const uint16_t status = *rx_halfword(off);
            *rx_halfword(off) = (uint16_t)(status | 0x8000u);
            continue;
        }

        const uint32_t buf = r_ble_util_buf_rx_alloc();
        if (buf == 0) {
            r_assert_param(i, first, lld_update_rxbuf_lc0, 1889);
        } else {
            *rx_halfword(off + 18u) = (uint16_t)buf;
            if (i != first) {
                const uint16_t status = *rx_halfword(off);
                *rx_halfword(off) = (uint16_t)(status & 0x7fffu);
            }
        }
        p_lld_env[217] = (uint8_t)i;
    }

    volatile uint8_t *const env = p_lld_env;
    env[216] = (uint8_t)first;
    env[257] = 0;

    const uint32_t first_off = first * 20u;
    const uint16_t status = *rx_halfword(first_off);
    volatile uint16_t *const first_status = rx_halfword(first_off);
    const osi_callback_t leave = r_osi_funcs_p->leave;
    *first_status = (uint16_t)(status & 0x7fffu);
    leave();

    if (g_bt_plf_log_level > 2)
        ets_printf(lld_update_rxbuf_lc6);

    return 0;
}

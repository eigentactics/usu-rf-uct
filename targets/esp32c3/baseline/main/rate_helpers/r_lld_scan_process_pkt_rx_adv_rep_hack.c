/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern uint8_t rwip_rf[];
extern void *p_lld_env;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

extern void *scan_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t scan_u16 __attribute__((__may_alias__));
typedef uint32_t scan_u32 __attribute__((__may_alias__));

#define SCAN_ADDR(p) ((uint32_t)(uintptr_t)(p))
#define SCAN_PTR(a)  ((void *)(uintptr_t)(a))
#define SCAN_U8(a)   (*(volatile uint8_t *)(uintptr_t)(a))
#define SCAN_U16(a)  (*(volatile scan_u16 *)(uintptr_t)(a))
#define SCAN_U32(a)  (*(volatile scan_u32 *)(uintptr_t)(a))
#define SCAN_SLOT(table, index) \
    (((void *volatile *)*(void **volatile *)&(table))[(index)])

typedef uint32_t (*scan_map_fn)(uint32_t);
typedef uint32_t (*scan_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*scan_send_fn)(uint32_t);
typedef uint32_t (*scan_convert_fn)(uint32_t);
typedef uint32_t (*scan_status_fn)(uint32_t, uint32_t);

#define SCAN_MAP_FN() ((scan_map_fn)SCAN_SLOT(r_plf_funcs_p, 47))
#define SCAN_MAP(offset) (SCAN_MAP_FN()((offset)))

__attribute__((section(".iram1.8")))
uint32_t r_lld_scan_process_pkt_rx_adv_rep_hack(uint32_t scan_index,
                                               uint32_t event,
                                               uint32_t rx_index,
                                               uint32_t info)
{
    uint32_t env = SCAN_U32(SCAN_ADDR(lld_scan_env));
    uint32_t scan = SCAN_U32(env + (scan_index << 2));
    uint32_t ret = SCAN_MAP(0x1000u);
    uint32_t rx_offset = rx_index * 20u;
    uint8_t state = SCAN_U8(scan + 110u);
    uint16_t data_offset = SCAN_U16(ret + rx_offset + 18u);
    uint16_t header;

    if (state == 255u)
        goto reset;

    /* Retail keeps the field address (base + rx_offset + 2) in a0, its return value. */
    ret = SCAN_MAP(0x1000u) + rx_offset + 2u;
    header = SCAN_U16(ret);

    if ((header & 0x10u) != 0 && (SCAN_U8(scan + 109u) & 4u) == 0) {
        ret = SCAN_MAP(0x1000u);
        if ((SCAN_U16(ret + rx_offset + 16u) & 0x300u) != 0 ||
            (SCAN_U8(scan + 109u) & 0x10u) != 0)
            goto reject;
    }

    if (SCAN_U8(scan + 109u) == 21u ||
        (SCAN_U16(info + 6u) & 0x200u) != 0) {
        uint16_t addr_offset = (uint16_t)(data_offset + SCAN_U8(info + 2u));

        ret = SCAN_MAP(addr_offset);
        scan_copy(SCAN_PTR(scan + 98u), SCAN_PTR(ret), 6u);

        ret = SCAN_MAP(0x1000u);
        SCAN_U8(scan + 89u) = (SCAN_U16(ret + rx_offset + 2u) >> 6) & 1u;

        ret = SCAN_MAP(0x1000u) + rx_offset + 2u;
        if ((SCAN_U16(ret) & 0x40u) == 0) {
            if (SCAN_U8(scan + 112u) == 0 ||
                (SCAN_U8(scan + 103u) & 0xc0u) == 0xc0u)
                goto reject;
        }
    }

    if (SCAN_U8(info + 8u) != 255u) {
        scan_map_fn map = SCAN_MAP_FN();
        uint16_t field;

        SCAN_U8(scan + 88u) = (header >> 7) & 1u;
        ret = map(0x1000u);
        field = SCAN_U16(ret + rx_offset + 14u);
        SCAN_U8(scan + 107u) = (header & 0x10u) != 0;
        SCAN_U16(scan + 90u) = field;
    }

    if (SCAN_U8(scan + 61u) != 1u) {
        uint32_t msg = ((scan_alloc_fn)SCAN_SLOT(r_modules_funcs_p, 50))
                       (513u, 0u, 255u, 44u);
        scan_convert_fn convert =
            (scan_convert_fn)(uintptr_t)SCAN_U32(SCAN_ADDR(rwip_rf) + 32u);
        uint32_t rx_base = SCAN_MAP(0x1000u);
        uint8_t raw = (uint8_t)SCAN_U16(rx_base + rx_offset + 6u);
        uint8_t data_len;

        SCAN_U8(scan + 116u) = (uint8_t)convert(raw);
        scan_copy(SCAN_PTR(msg), SCAN_PTR(scan + 88u), 44u);

        state = SCAN_U8(scan + 110u);
        if (state == 2u || state == 0u) {
            ((scan_status_fn)SCAN_SLOT(r_ip_funcs_p, 246))
                (scan, state == 2u ? 2u : 3u);
        }

        data_len = SCAN_U8(info + 5u);
        SCAN_U8(msg + 32u) = data_len;
        if (data_len != 0) {
            scan_map_fn map = SCAN_MAP_FN();
            uint8_t buffer_index;

            SCAN_U16(msg + 34u) = data_offset;
            SCAN_U32(msg + 36u) = map(data_offset);
            SCAN_U8(msg + 40u) = SCAN_U8(info + 4u);
            buffer_index =
                SCAN_U8(SCAN_ADDR(*(void *volatile *)&p_lld_env) + 216u);
            rx_base = SCAN_MAP(0x1000u);
            SCAN_U16(rx_base + (uint32_t)buffer_index * 20u + 18u) = 0;
        }

        env = SCAN_U32(SCAN_ADDR(lld_scan_env));
        SCAN_U8(msg + 20u) = SCAN_U8(env + 13u);
        ret = ((scan_send_fn)SCAN_SLOT(r_modules_funcs_p, 56))(msg);
    }

    if (SCAN_U8(scan + 110u) != 255u)
        goto finish;
    goto reset;

reject:
    SCAN_U8(scan + 110u) = 255u;
reset:
    SCAN_U16(scan + 54u) = 1651u;
    SCAN_U8(scan + 61u) = 0;
    SCAN_U8(scan + 62u) = 0;
finish:
    SCAN_U8(scan + 63u) = (uint8_t)event;
    return ret;
}

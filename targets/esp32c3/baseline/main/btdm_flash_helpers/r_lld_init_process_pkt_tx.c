/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

extern uint8_t *volatile lld_init_env;
extern const uint8_t co_rate_to_phy[];

extern uint8_t *r_emi_get_mem_addr_by_offset(uint16_t offset);
extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest, uint16_t src,
                            uint16_t size);
extern uint32_t r_lld_init_process_pkt_tx_cal_con_timestamp(uint32_t index);

/* Explicitly forward the value present in a0 at each call site. */
extern uint32_t evt_end_type_call(const void *a0)
    __asm__("r_lld_init_evt_end_type_get");
extern void init_end_call(void *a0) __asm__("r_lld_init_end");

/* Keep the library calls explicit rather than using compiler builtins. */
extern void *copy_call(void *dst, const void *src, size_t size)
    __asm__("memcpy");
extern void *fill_call(void *dst, int value, size_t size)
    __asm__("memset");

static inline uint8_t load8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static inline uint16_t load16(const void *p)
{
    return *(const volatile u16_alias *)p;
}

static inline uint32_t load32(const void *p)
{
    return *(const volatile u32_alias *)p;
}

static inline void store8(void *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static inline void store16(void *p, uint16_t value)
{
    *(volatile u16_alias *)p = value;
}

static inline void store32(void *p, uint32_t value)
{
    *(volatile u32_alias *)p = value;
}

uint8_t *r_lld_init_process_pkt_tx(uint32_t index)
{
    uint8_t *env = lld_init_env;
    uint8_t tx_index = load8(env + 44);
    uintptr_t slot = (uintptr_t)env + (index << 2);
    uint8_t *entry = (uint8_t *)(uintptr_t)load32((const void *)slot);
    uint32_t tx_offset = (uint32_t)(uint8_t)(tx_index * 9u) * 14u;
    uint8_t *tx;

    if (load8(env + 80) == 0)
        goto inactive;

    tx = r_emi_get_mem_addr_by_offset(0x1400) + tx_offset;
    if ((load16(tx) & 0x8000u) == 0)
        goto inactive;
    if (evt_end_type_call(tx) != 0)
        goto inactive;

    {
        uint8_t *msg = r_ke_msg_alloc(521, 0, 255, 56);
        uint8_t phy = load8(co_rate_to_phy + load8(env + 78));
        uint32_t timestamp =
            r_lld_init_process_pkt_tx_cal_con_timestamp(index);

        fill_call(msg, 0, 56);
        store8(msg + 32, load8(env + 51) & 1u);

        uint16_t rx_offset = load16(env + 76);
        if (rx_offset == 0) {
            copy_call(msg + 14, entry + 50, 6);
        } else {
            const uint8_t *src =
                r_emi_get_mem_addr_by_offset((uint16_t)(rx_offset + 24u));
            copy_call(msg + 14, src, 6);

            uint32_t rx_index =
                (uint8_t)(((uint32_t)rx_offset - 0x0c60u) / 52u);
            uint32_t rx_delta = rx_index * 52u;
            uint8_t *rx;

            if ((load8(env + 50) & 2u) != 0) {
                rx = r_emi_get_mem_addr_by_offset(0x0c60) + rx_delta;
                if ((load16(rx) & 0x80u) != 0) {
                    src = r_emi_get_mem_addr_by_offset(
                        (uint16_t)(load16(env + 76) + 46u));
                    copy_call(msg + 2, src, 6);
                }
            }

            rx = r_emi_get_mem_addr_by_offset(0x0c60) + rx_delta;
            if ((load16(rx) & 8u) != 0) {
                src = r_emi_get_mem_addr_by_offset(
                    (uint16_t)(load16(env + 76) + 18u));
                copy_call(msg + 8, src, 6);

                rx = r_emi_get_mem_addr_by_offset(0x0c60) + rx_delta;
                store8(msg + 32, (load16(rx) & 1u) | 2u);
            }
        }

        copy_call(msg + 20, env + 52, 4);
        const uint8_t *params = env + (uint32_t)phy * 10u;
        store16(msg + 24, load16(params + 2));
        store16(msg + 26, load16(params + 4));
        copy_call(msg + 33, env + 45, 5);
        store8(msg + 38, load8(params + 10));
        store8(msg + 39, load8(env + 78));
        store16(msg + 40, load16(params + 6));
        store16(msg + 42, load16(params + 8));
        void *end_a0 = copy_call(msg + 44, env + 56, 3);
        store8(msg + 47, load8(env + 59));
        store8(msg + 48, load8(env + 60));
        store8(msg + 49, load8(env + 61));

        uint16_t first = load16(entry + 56);
        uint16_t second = load16(entry + 58);
        store32(msg + 28, timestamp);
        store8(msg + 51, first != second);
        store8(msg + 52, load8(env + 88));
        store8(msg + 1, 1);
        store8(msg, load8(env + 44));
        store32(env + 8, (uint32_t)(uintptr_t)msg);
        init_end_call(end_a0);
    }
    goto clear_tx;

inactive:
    store8(env + 80, 0);

clear_tx:
    tx = r_emi_get_mem_addr_by_offset(0x1400) + tx_offset;
    uint16_t status = load16(tx);
    tx = r_emi_get_mem_addr_by_offset(0x1400) + tx_offset;
    store16(tx, status & 0x7fffu);
    return tx;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

/* Keep these as external calls even when their sizes are constant. */
extern void *scan_memset(void *, int, size_t) __asm__("memset");
extern void *scan_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t scan_u16 __attribute__((__may_alias__));
typedef uint32_t scan_u32 __attribute__((__may_alias__));

#define BYTE_AT(a) (*(volatile uint8_t *)(uintptr_t)(a))
#define HALF_AT(a) (*(volatile scan_u16 *)(uintptr_t)(a))
#define WORD_AT(a) (*(volatile scan_u32 *)(uintptr_t)(a))

static inline uint32_t scan_exchange_address(uint32_t offset)
{
    typedef uint32_t (*map_fn)(uint32_t);
    void **table = *(void **volatile *)&r_plf_funcs_p;
    return ((map_fn)((void *volatile *)table)[188 / 4])(offset);
}

static uint32_t scan_ext_adv_ind_impl(uint32_t scan_index, uint32_t unused,
                                     uint32_t rx_index, uint32_t packet,
                                     uint8_t *aux_scratch)
    __asm__("scan_ext_adv_ind_impl")
    __attribute__((__used__, __noinline__));

static uint32_t scan_ext_adv_ind_impl(uint32_t scan_index, uint32_t unused,
                                     uint32_t rx_index, uint32_t packet,
                                     uint8_t *aux_scratch)
{
    uint32_t result = scan_index << 2;
    uint32_t env = WORD_AT(lld_scan_env);
    uint32_t state = WORD_AT(env + result);
    uint32_t rx_offset;
    uint16_t payload;
    uint16_t flags;
    uint8_t mode;
    uint8_t primary;
    uint32_t offset;
    void **ip_table;
    typedef void (*reset_fn)(uint32_t, uint32_t);

    (void)unused;
    if (BYTE_AT(state + 61) != 0)
        return result;

    rx_offset = 20u * rx_index;
    result = scan_exchange_address(0x1000);
    payload = HALF_AT(result + rx_offset + 18);
    scan_memset((void *)(uintptr_t)(state + 88), 0, 44);

    ip_table = *(void **volatile *)&r_ip_funcs_p;
    BYTE_AT(state + 65) = 0;
    reset_fn reset = (reset_fn)((void *volatile *)ip_table)[984 / 4];
    HALF_AT(state + 54) = 0;
    reset(state, 0);

    primary = BYTE_AT(state + 59);
    BYTE_AT(state + 110) = 1;
    BYTE_AT(state + 113) = primary;

    result = scan_exchange_address(0x1000);
    mode = (HALF_AT(result + rx_offset + 16) >> 6) & 3u;
    BYTE_AT(packet + 1) = mode;
    if (mode == 1)
        BYTE_AT(state + 109) |= 1u;
    else if (mode == 2)
        BYTE_AT(state + 109) |= 2u;
    BYTE_AT(state + 106) = 0;

    if (BYTE_AT(packet) == 0) {
        BYTE_AT(state + 110) = 0;
        goto finish;
    }

    offset = 0;
    flags = HALF_AT(packet + 6);
    if (flags & 0x0100u) {
        if (mode != 0 || (BYTE_AT(state + 59) != 0 && (flags & 0x1000u))) {
            HALF_AT(packet + 6) = flags & ~0x0100u;
        } else {
            result = scan_exchange_address(0x1000);
            uint16_t header = HALF_AT(result + rx_offset + 4);
            uint8_t addr_offset = BYTE_AT(packet + 3);
            BYTE_AT(packet + 8) = (header >> 6) & 1u;
            result = scan_exchange_address((uint16_t)(payload + addr_offset));
            result = (uint32_t)(uintptr_t)
                scan_memcpy((void *)(uintptr_t)(state + 92),
                            (const void *)(uintptr_t)result, 6);
        }
        offset = 6;
    }

    flags = HALF_AT(packet + 6);
    if (flags & 0x0200u) {
        if (BYTE_AT(packet + 1) != 0 ||
            (BYTE_AT(state + 59) != 0 && (flags & 0x1000u))) {
            HALF_AT(packet + 6) = flags & ~0x0200u;
        } else {
            BYTE_AT(state + 109) |= 4u;
            result = scan_exchange_address(0x1000);
            BYTE_AT(state + 112) =
                (HALF_AT(result + rx_offset + 4) >> 7) & 1u;
            BYTE_AT(packet + 2) = (uint8_t)offset;
        }
        offset += 6;
    }

    flags = HALF_AT(packet + 6);
    if (flags & 0x0400u)
        ++offset;
    if (flags & 0x0800u) {
        uint16_t adi;

        result = scan_exchange_address((uint16_t)(payload + offset));
        adi = (uint16_t)BYTE_AT(result + 1) << 8;
        adi |= BYTE_AT(result);
        HALF_AT(state + 52) = adi;
        HALF_AT(state + 104) = adi;
        BYTE_AT(state + 106) = 1;
        offset += 2;
    }

    flags = HALF_AT(packet + 6);
    if (flags & 0x1000u) {
        uint32_t aux;
        uint16_t rx_status;
        uint8_t aux_kind;

        result = scan_exchange_address((uint16_t)(payload + offset));
        scan_memcpy(aux_scratch, (const void *)(uintptr_t)result, 3);
        result = scan_exchange_address(0x1000);
        rx_status = HALF_AT(result + rx_offset + 2);

        /* The original loads all four bytes after copying only three. */
        __asm__ volatile("lw %0, 0(%1)"
                         : "=r"(aux) : "r"(aux_scratch) : "memory");

        if (rx_status & 0x0200u) {
            WORD_AT(state + 44) = aux;
            aux_kind = 2;
        } else {
            typedef uint32_t (*schedule_fn)(uint32_t, uint32_t, uint32_t);

            if (((aux >> 21) & 7u) > 2u) {
                BYTE_AT(state + 110) = 255;
                return result;
            }

            ip_table = *(void **volatile *)&r_ip_funcs_p;
            schedule_fn schedule =
                (schedule_fn)((void *volatile *)ip_table)[548 / 4];
            result = schedule(state + 72, rx_index, aux);
            if (result == 0) {
                BYTE_AT(state + 110) = 255;
                return result;
            }
            aux_kind = 1;
        }

        BYTE_AT(state + 62) = aux_kind;
        BYTE_AT(state + 61) = 1;
        offset += 3;
    } else {
        BYTE_AT(state + 110) = BYTE_AT(state + 111) == 255 ? 255 : 0;
        BYTE_AT(state + 114) = 4;
    }

    flags = HALF_AT(packet + 6);
    if (flags & 0x2000u)
        offset += 18;

    if (!(flags & 0x4000u)) {
        BYTE_AT(state + 115) = 127;
    } else if (BYTE_AT(state + 59) == 0 ||
               (BYTE_AT(packet + 1) == 0 && !(flags & 0x1000u))) {
        result = scan_exchange_address((uint16_t)(payload + offset));
        BYTE_AT(state + 115) = BYTE_AT(result);
    }

finish:
    BYTE_AT(state + 111) = BYTE_AT(packet + 8);
    BYTE_AT(packet + 5) = 0;
    return result;
}

/* Put the auxiliary scratch word at the original offset from entry sp,
   including its untouched high byte. */
__attribute__((__naked__))
uint32_t r_lld_scan_process_pkt_rx_ext_adv_ind(uint32_t scan_index,
                                              uint32_t unused,
                                              uint32_t rx_index,
                                              uint32_t packet)
{
    __asm__ volatile(
        "addi sp, sp, -64\n\t"
        "sw ra, 60(sp)\n\t"
        "addi a4, sp, 12\n\t"
        "call scan_ext_adv_ind_impl\n\t"
        "lw ra, 60(sp)\n\t"
        "addi sp, sp, 64\n\t"
        "ret\n\t"
    );
}

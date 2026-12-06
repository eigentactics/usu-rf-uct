/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t TXBUF_START;
extern uint32_t PSDU0_OFFSET;
extern uint32_t PSDU1_OFFSET;
extern uint32_t PSDU2_OFFSET;
extern uint32_t PSDU3_OFFSET;
extern uint8_t test_pocket_type;
extern uint8_t test_sta_mac[6];

extern void crypto_disable(void);
extern volatile uint32_t *Plcp0AddrGet(uint32_t);
extern volatile uint32_t *Plcp1AddrGet(uint32_t);
extern volatile uint32_t *HTsigAddrGet(uint32_t);
extern volatile uint32_t *ConfAddrGet(uint32_t);
extern volatile uint32_t *HT40LenAddrGet(uint32_t);

uint32_t fill_tx_frame(void *, void *, uint32_t, uint32_t, uint32_t,
                       uint32_t, uint32_t, uint32_t);

/*
 * The supplied prototype describes the eight register arguments. The
 * disassembly also consumes nine words from the caller's stack, at entry
 * offsets 0 through 32. Expose the original linker symbol with that full
 * RV32 ABI; a call that supplies only eight arguments cannot reproduce it.
 */
uint32_t fill_tx_frame_abi(void *, void *, uint32_t, uint32_t, uint32_t,
                           uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
                           uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
                           uint32_t, uint32_t) __asm__("fill_tx_frame");

static uint32_t load_word(const uint32_t *p)
{
    return *(const volatile uint32_t *)p;
}

static void store_word(uint32_t address, uint32_t value)
{
    *(volatile uint32_t *)(uintptr_t)address = value;
}

static void store_byte(uint32_t address, uint32_t value)
{
    *(volatile uint8_t *)(uintptr_t)address = (uint8_t)value;
}

uint32_t fill_tx_frame_abi(void *packed_arg, void *rate_arg, uint32_t length,
                           uint32_t len0, uint32_t len1, uint32_t len2,
                           uint32_t len3, uint32_t plcp_arg,
                           uint32_t stack0, uint32_t direct_address,
                           uint32_t ht_flags, uint32_t stack12,
                           uint32_t stack16, uint32_t stack20,
                           uint32_t stack24, uint32_t stack28,
                           uint32_t stack32)
{
    uint32_t packed = (uint32_t)(uintptr_t)packed_arg;
    uint32_t rate = (uint32_t)(uintptr_t)rate_arg;
    uint32_t queue = packed & 0xffu;

    crypto_disable();
    volatile uint32_t *plcp0 = Plcp0AddrGet(queue);
    volatile uint32_t *plcp1 = Plcp1AddrGet(queue);
    volatile uint32_t *htsig = HTsigAddrGet(queue);
    volatile uint32_t *conf = ConfAddrGet(queue);

    *conf = 0;
    /* Retail returns a0 as the register-address calls left it: the config word's
     * address, or the HT40 length word's after an HT rate (HT40LenAddrGet is its last
     * call on that path). */
    volatile uint32_t *a0_left = conf;
    uint32_t plcp_length = length & 0xfffu;
    uint32_t plcp_hi = plcp_arg << 17;
    uint32_t plcp_stack = stack0 << 23;
    uint32_t ht_base = ((ht_flags << 28) & 0x40000000u)
                     + (ht_flags << 31) + (length << 8);

    if (rate <= 15u) {
        *plcp1 = plcp_hi + plcp_stack + (rate << 12) + plcp_length;
        *htsig = ht_base + rate;
    } else {
        *plcp1 = plcp_hi | plcp_stack | plcp_length | 0x0200b000u;

        int write_ht40 = queue <= 19u && (packed & 0xff00u) != 0;
        uint32_t ht_mode = queue > 19u || write_ht40
                         ? 0x0f000000u : 0x07000000u;
        *htsig = ht_base + (rate & 15u) + ht_mode;

        volatile uint32_t *mode =
            (volatile uint32_t *)(uintptr_t)0x60033c6cu;
        if (write_ht40)
            *mode = 16u;
        else
            *mode = *mode & ~16u;

        volatile uint32_t *ht40_length = HT40LenAddrGet(queue);
        *ht40_length = (*ht40_length & 0xfff80000u)
                     | (length & 0x7ffffu);
        a0_left = ht40_length;
    }

    if ((len0 | len1 | len2 | len3) == 0) {
        *plcp0 = direct_address & 0xfffffu;
        return (uint32_t)(uintptr_t)a0_left;
    }

    *plcp0 = load_word(&TXBUF_START) & 0xfffffu;

    const uint32_t lengths[4] = { len0, len1, len2, len3 };
    const uint32_t *const offsets[4] = {
        &PSDU0_OFFSET, &PSDU1_OFFSET, &PSDU2_OFFSET, &PSDU3_OFFSET
    };
    unsigned last = len3 ? 3u : len2 ? 2u : len1 ? 1u : 0u;

    for (unsigned i = 0; i < 4; ++i) {
        uint32_t slot = 16u * i;
        uint32_t flags = i == last ? 0xc0000000u : 0x80000000u;
        uint32_t n = lengths[i];
        store_word(load_word(&TXBUF_START) + slot, flags + (n << 12) + n);

        uint32_t payload = load_word(offsets[i]);
        store_word(load_word(&TXBUF_START) + slot + 4u, payload);

        uint32_t base = load_word(&TXBUF_START);
        store_word(base + slot + 8u, i == 3u ? 0u : base + slot + 16u);
    }

    uint32_t p0 = load_word(&PSDU0_OFFSET);
    uint32_t p3 = load_word(&PSDU3_OFFSET);
    uint8_t packet_type = *(const volatile uint8_t *)&test_pocket_type;
    uint32_t p1 = load_word(&PSDU1_OFFSET);
    uint32_t p2 = load_word(&PSDU2_OFFSET);
    const volatile uint8_t *mac = test_sta_mac;
    const uint8_t prefix[40] = {
        packet_type, 1, 44, 0,
        (uint8_t)stack32, (uint8_t)stack28, (uint8_t)stack24,
        (uint8_t)stack20, (uint8_t)stack16, (uint8_t)stack12,
        mac[0], mac[1], mac[2], mac[3], mac[4], mac[5],
        255, 255, 255, 255, 255, 255,
        96, 71, 0, 0, 170, 170, 3, 0, 0, 0,
        8, 6, 107, 1, 8, 2, 4, 11
    };

    uint32_t end1 = len0 + len1;
    uint32_t end2 = end1 + len2;
    for (uint32_t i = 0; i != length; ++i) {
        if (i < len0)
            store_byte(p0++, i < sizeof prefix ? prefix[i] : i);
        else if (i < end1)
            store_byte(p1++, i);
        else if (i < end2)
            store_byte(p2++, i);
        else
            store_byte(p3++, i);
    }
    return p3;
}

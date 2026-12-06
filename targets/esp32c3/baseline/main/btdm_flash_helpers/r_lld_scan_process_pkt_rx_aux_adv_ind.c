/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t *volatile lld_scan_env;
extern uint8_t *volatile lld_scan_sync_env;
extern const uint16_t lld_exp_sync_pos_tab[];
extern const uint8_t sdk_cfg_priv_opts[];

extern uint8_t *r_emi_get_mem_addr_by_offset(uint32_t);
extern uint32_t r_lld_calc_aux_rx(void *, uint32_t, uint32_t);
extern uint32_t r_lld_scan_sync_accept(uint32_t, uint32_t, uint32_t,
                                       uint32_t, uint32_t, uint32_t);
extern uint8_t *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t r_lld_scan_sync_info_unpack(void *, uint32_t);
extern void r_ke_msg_send(void *);
extern void r_ke_msg_free(void *);
extern void r_ke_free(void *);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern void r_ble_log_internal_x0(uint32_t);
extern void r_assert_err(const char *, const char *, uint32_t);

/* Keep the three copies as external calls, even with builtins enabled. */
extern void *scan_copy(void *, const void *, size_t) __asm__("memcpy");

/* The listing does not include the bytes of .LC0. This string is used
 * only on assertion failures; override it with the recovered literal
 * if those diagnostics must also match the archive. */
#ifndef LLD_SCAN_ASSERT_FILE
#define LLD_SCAN_ASSERT_FILE "lld_scan.c"
#endif

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t rd8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static inline uint16_t rd16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

static inline uint32_t rd32(const void *p)
{
    return *(const volatile alias_u32 *)p;
}

static inline void wr8(void *p, uint8_t v)
{
    *(volatile uint8_t *)p = v;
}

static inline void wr16(void *p, uint16_t v)
{
    *(volatile alias_u16 *)p = v;
}

static inline void wr32(void *p, uint32_t v)
{
    *(volatile alias_u32 *)p = v;
}

/* These fields can be unaligned. The original reads the high byte first. */
static inline uint16_t packet_u16(const uint8_t *p)
{
    uint32_t hi = rd8(p + 1);
    uint32_t lo = rd8(p);
    return (uint16_t)((hi << 8) | lo);
}

static inline uint16_t desc_u16(uint32_t desc, uint32_t field)
{
    const uint8_t *p = r_emi_get_mem_addr_by_offset(0x1000);
    return rd16(p + (desc + field));
}

static inline int32_t signed_low16(uint32_t v)
{
    v &= 0xffffu;
    return (int32_t)(v ^ 0x8000u) - 0x8000;
}

static void aux_adv_ind_body(uint32_t scan_id, uint32_t unused,
                             uint32_t rx_index, uint8_t *pkt,
                             uint8_t *aux_slot)
    __asm__("aux_adv_ind_body") __attribute__((used, noinline, noclone));

static void aux_adv_ind_body(uint32_t scan_id, uint32_t unused,
                             uint32_t rx_index, uint8_t *pkt,
                             uint8_t *aux_slot)
{
    (void)unused;

    uint32_t desc = rx_index * 20u;
    uint8_t *scan = (uint8_t *)(uintptr_t)
        rd32(lld_scan_env + (scan_id << 2));
    uint16_t data_offset = desc_u16(desc, 18);

    wr16(scan + 54, rd8(pkt + 5));
    wr8(scan + 114, (uint8_t)(desc_u16(desc, 6) >> 14));

    if (rd8(pkt) == 0) {
        wr8(scan + 110, 255);
        wr8(scan + 61, 0);
        return;
    }

    uint16_t flags = rd16(pkt + 6);
    int sync_pending = lld_scan_sync_env != NULL;
    uint32_t cursor;

    if (flags & 0x0100u) {
        cursor = 6;
        if (rd8(pkt + 1) == 0 && rd8(scan + 111) != 255) {
            wr16(pkt + 6, (uint16_t)(flags & ~0x0100u));
        } else {
            uint8_t addr_type = (uint8_t)((desc_u16(desc, 4) >> 6) & 1u);
            wr8(pkt + 8, addr_type);
            wr8(scan + 111, addr_type);

            const uint8_t *addr = r_emi_get_mem_addr_by_offset(
                (uint16_t)(data_offset + rd8(pkt + 3)));
            scan_copy(scan + 92, addr, 6);

            uint8_t mode = rd8(lld_scan_env + 21);
            int check_filter;
            if (mode == 1) {
                check_filter = 1;
            } else {
                flags = rd16(pkt + 6);
                check_filter = mode == 3 && !(flags & 0x0200u);
            }

            if (check_filter && !(desc_u16(desc, 2) & 0x0800u))
                wr8(scan + 110, 255);
        }
    } else {
        cursor = 0;
        uint8_t mode = rd8(lld_scan_env + 21);
        if ((mode & 0xfdu) == 1 && rd8(scan + 111) == 255 &&
            (rd32((const void *)(uintptr_t)0x60031000u) & 0x0400u)) {
            wr8(scan + 110, 255);
        }
    }

    flags = rd16(pkt + 6);
    if (flags & 0x0200u) {
        uint8_t state = rd8(scan + 109);
        if (state == 4) {
            wr16(pkt + 6, (uint16_t)(flags & ~0x0200u));
        } else {
            wr8(scan + 109, (uint8_t)(state | 4u));
            wr8(scan + 112, (uint8_t)((desc_u16(desc, 4) >> 7) & 1u));
            wr8(pkt + 2, (uint8_t)cursor);
        }
        cursor += 6;
    }

    flags = rd16(pkt + 6);
    if (flags & 0x0400u)
        ++cursor;

    if (!(flags & 0x0800u)) {
        wr8(scan + 110, 255);
        return;
    }

    const uint8_t *adi_ptr =
        r_emi_get_mem_addr_by_offset((uint16_t)(data_offset + cursor));
    uint16_t adi = packet_u16(adi_ptr);
    if (rd16(scan + 52) != adi) {
        wr8(scan + 110, 255);
        sync_pending = 0;
    }

    flags = rd16(pkt + 6);
    uint8_t state = rd8(scan + 110);
    cursor += 2;

    if (flags & 0x1000u) {
        if (state != 255) {
            const uint8_t *aux = r_emi_get_mem_addr_by_offset(
                (uint16_t)(data_offset + cursor));
            scan_copy(aux_slot, aux, 3);

            uint16_t status = desc_u16(desc, 2);
            uint32_t aux_word = rd32(aux_slot);
            if (status & 0x0200u) {
                wr32(scan + 44, aux_word);
                wr8(scan + 62, 2);
            } else if (r_lld_calc_aux_rx(scan + 72, rx_index, aux_word)) {
                wr8(scan + 62, 1);
            } else {
                wr8(scan + 110, 2);
            }
            wr8(scan + 61, 3);
        }
        cursor += 3;
    } else if (state != 255) {
        if ((rd8(scan + 109) & 2u) && rd8(scan + 57) == 1) {
            wr8(scan + 110, 0);
            wr8(scan + 61, 2);
        } else {
            wr8(scan + 110, 0);
            wr8(scan + 61, 0);
        }
    }

    if (rd16(pkt + 6) & 0x2000u) {
        uint16_t sync_cursor = (uint16_t)cursor;
        uint16_t saved_adi = rd16(scan + 104);
        unsigned sid = saved_adi >> 12;
        int accepted = 0;

        if (sync_pending) {
            uint32_t addr_lo = rd32(scan + 92);
            uint32_t addr_hi = rd32(scan + 96);
            uint8_t addr_type = rd8(scan + 111);
            accepted = r_lld_scan_sync_accept(scan_id, rx_index, addr_type,
                                              addr_lo, addr_hi, sid) != 0;
        }

        if (!accepted) {
            const uint8_t *interval = r_emi_get_mem_addr_by_offset(
                (uint16_t)(data_offset + sync_cursor + 2u));
            wr16(scan + 118, packet_u16(interval));
        } else {
            uint8_t *msg = r_ke_msg_alloc(515, 0, 255, 48);
            if (!r_lld_scan_sync_info_unpack(
                    msg + 2, (uint16_t)(data_offset + sync_cursor))) {
                if (rd16(msg + 2) == 0)
                    wr16(scan + 118, rd16(msg + 6));
                r_ke_msg_free(msg - 12);
                r_ble_log_internal_x0(0x80a10147u);
            } else {
                wr8(msg, rd8(lld_scan_sync_env));
                wr8(msg + 30, (uint8_t)(desc_u16(desc, 6) >> 14));

                uint16_t clock_hi = desc_u16(desc, 10);
                if (clock_hi & 0xf000u)
                    r_assert_err(NULL, LLD_SCAN_ASSERT_FILE, 1000);

                uint16_t clock_lo = desc_u16(desc, 8);
                wr32(msg + 24, ((uint32_t)clock_hi << 16) | clock_lo);

                const uint8_t *base = r_emi_get_mem_addr_by_offset(0x1000);
                uint8_t phy = rd8(msg + 30);
                uint16_t sample = rd16(base + (desc + 12u));
                uint16_t sync_pos = rd16(lld_exp_sync_pos_tab + phy);
                uint16_t fine_bits =
                    (uint16_t)(624 - 2 * (int32_t)sync_pos -
                               (int32_t)(sample & 0x03ffu));

                if ((rd8(sdk_cfg_priv_opts + 60) & 2u) &&
                    (uint8_t)(phy - 2u) <= 1u) {
                    fine_bits = (uint16_t)(
                        fine_bits - 2u * rd16(sdk_cfg_priv_opts + 62));
                }

                int32_t fine = signed_low16(fine_bits);
                if ((uint16_t)(fine + 1249) > 1873u)
                    r_assert_err(NULL, LLD_SCAN_ASSERT_FILE, 1811);

                while (fine < 0) {
                    fine += 625;
                    wr32(msg + 24, (rd32(msg + 24) - 1u) & 0x0fffffffu);
                }
                wr16(msg + 28, (uint16_t)fine);

                uint16_t event = desc_u16(desc, 14);
                const uint8_t *sync = lld_scan_sync_env;
                wr8(msg + 31, (uint8_t)sid);
                wr16(msg + 32, event);
                wr8(msg + 34, rd8(sync + 3));
                scan_copy(msg + 35, sync + 4, 6);

                r_ke_msg_send(msg);
                r_ke_free(lld_scan_sync_env);
                lld_scan_sync_env = NULL;

                uint32_t handle = rd8(msg);
                uint32_t sent_sid = rd8(msg + 31);
                uint32_t sent_fine = rd16(msg + 28);
                uint32_t sent_clock = rd32(msg + 24);
                r_ble_log_internal_x2(
                    0x40a10146u, sent_clock,
                    sent_fine | (handle << 16) | (sent_sid << 24));
            }
        }
        cursor += 18;
    }

    if (rd16(pkt + 6) & 0x4000u) {
        const uint8_t *tx_power =
            r_emi_get_mem_addr_by_offset((uint16_t)(data_offset + cursor));
        wr8(scan + 115, rd8(tx_power));
    }
}

/*
 * The AuxPtr path copies three bytes to entry_sp - 68, then loads all
 * four bytes. Keep that slot at the original address so the untouched
 * fourth byte is neither zeroed nor taken from a different stack slot.
 * The original has no defined scalar return value.
 */
__attribute__((naked))
void r_lld_scan_process_pkt_rx_aux_adv_ind(
    uint32_t scan_id __attribute__((unused)),
    uint32_t unused __attribute__((unused)),
    uint32_t rx_index __attribute__((unused)),
    uint8_t *pkt __attribute__((unused)))
{
    __asm__ volatile(
        "addi sp, sp, -80\n\t"
        "sw ra, 76(sp)\n\t"
        "addi a4, sp, 12\n\t"
        "call aux_adv_ind_body\n\t"
        "lw ra, 76(sp)\n\t"
        "addi sp, sp, 80\n\t"
        "ret\n\t");
}

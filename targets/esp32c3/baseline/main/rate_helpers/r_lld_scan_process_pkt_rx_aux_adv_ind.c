/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern uint8_t lld_scan_sync_env[];
extern uint8_t lld_exp_sync_pos_tab[];
extern void *sdk_cfg_priv_opts;

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

/* Keep the explicit calls to the archive's memcpy symbol. */
extern void *scan_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t scan_u16 __attribute__((__may_alias__));
typedef uint32_t scan_u32 __attribute__((__may_alias__));

static inline uint32_t addr(const void *p)
{
    return (uint32_t)(uintptr_t)p;
}

static inline uint8_t rd8(uint32_t p)
{
    return *(const volatile uint8_t *)(uintptr_t)p;
}

static inline uint16_t rd16(uint32_t p)
{
    return *(const volatile scan_u16 *)(uintptr_t)p;
}

static inline uint32_t rd32(uint32_t p)
{
    return *(const volatile scan_u32 *)(uintptr_t)p;
}

static inline uint16_t rd16_bytes(uint32_t p)
{
    uint32_t hi = rd8(p + 1);
    return (uint16_t)((hi << 8) | rd8(p));
}

static inline void wr8(uint32_t p, uint8_t v)
{
    *(volatile uint8_t *)(uintptr_t)p = v;
}

static inline void wr16(uint32_t p, uint16_t v)
{
    *(volatile scan_u16 *)(uintptr_t)p = v;
}

static inline void wr32(uint32_t p, uint32_t v)
{
    *(volatile scan_u32 *)(uintptr_t)p = v;
}

static inline uint32_t map_em(uint32_t p)
{
    typedef uint32_t (*fn)(uint32_t);
    return ((fn)(uintptr_t)r_plf_funcs_p[188 / 4])(p);
}

static inline void scan_check_failed(uint32_t line)
{
    typedef void (*fn)(uint32_t, const char *, uint32_t);
    ((fn)(uintptr_t)r_plf_funcs_p[8 / 4])(0, "lld_scan.c", line);
}

uint32_t r_lld_scan_process_pkt_rx_aux_adv_ind(
    uint32_t index, uint32_t unused, uint32_t rx_index, uint32_t hdr)
{
    const uint32_t desc = rx_index * 20u;
    const uint32_t env = rd32(rd32(addr(lld_scan_env)) + index * 4u);
    uint32_t a0;
    uint16_t payload;
    uint16_t flags;
    uint32_t offset;
    uint32_t next;
    uint32_t sync_pending;

    (void)unused;

    a0 = map_em(0x1000);
    payload = rd16(a0 + desc + 18);
    wr16(env + 54, rd8(hdr + 5));

    a0 = map_em(0x1000) + desc + 6;
    wr8(env + 114, rd16(a0) >> 14);

    if (rd8(hdr) == 0) {
        wr8(env + 110, 255);
        wr8(env + 61, 0);
        return a0;
    }

    flags = rd16(hdr + 6);
    sync_pending = rd32(addr(lld_scan_sync_env));

    if (flags & 0x0100u) {
        offset = 6;
        if (rd8(hdr + 1) == 0 && rd8(env + 111) != 255) {
            wr16(hdr + 6, (uint16_t)(flags & ~0x0100u));
        } else {
            uint8_t type;
            uint8_t mode;
            uint8_t check_status;

            a0 = map_em(0x1000);
            type = (rd16(a0 + desc + 4) >> 6) & 1u;
            wr8(hdr + 8, type);
            wr8(env + 111, type);

            a0 = map_em((uint16_t)(payload + rd8(hdr + 3)));
            a0 = addr(scan_memcpy((void *)(uintptr_t)(env + 92),
                                  (const void *)(uintptr_t)a0, 6));

            mode = rd8(rd32(addr(lld_scan_env)) + 21);
            check_status = (mode == 1);
            if (mode != 1) {
                flags = rd16(hdr + 6);
                check_status = (mode == 3 && (flags & 0x0200u) == 0);
            }
            if (check_status) {
                a0 = map_em(0x1000);
                if ((rd16(a0 + desc + 2) & 0x0800u) == 0)
                    wr8(env + 110, 255);
            }
        }
    } else {
        uint8_t mode = rd8(rd32(addr(lld_scan_env)) + 21);
        offset = 0;
        if ((mode & 0xfdu) == 1 && rd8(env + 111) == 255 &&
            (rd32(0x60031000u) & 0x0400u) != 0)
            wr8(env + 110, 255);
    }

    flags = rd16(hdr + 6);
    if (flags & 0x0200u) {
        uint8_t state = rd8(env + 109);
        if (state == 4) {
            wr16(hdr + 6, (uint16_t)(flags & ~0x0200u));
        } else {
            wr8(env + 109, state | 4u);
            a0 = map_em(0x1000);
            wr8(env + 112, (rd16(a0 + desc + 4) >> 7) & 1u);
            wr8(hdr + 2, (uint8_t)offset);
        }
        offset += 6;
    }

    flags = rd16(hdr + 6);
    if (flags & 0x0400u)
        ++offset;

    if ((flags & 0x0800u) == 0) {
        wr8(env + 110, 255);
        return a0;
    }

    a0 = map_em((uint16_t)(payload + offset));
    if (rd16_bytes(a0) != rd16(env + 52)) {
        wr8(env + 110, 255);
        sync_pending = 0;
    }

    flags = rd16(hdr + 6);
    next = offset + 2;
    if (rd8(env + 110) == 255) {
        if (flags & 0x1000u)
            next = offset + 5;
    } else if (flags & 0x1000u) {
        uint32_t aux_slot;
        uint32_t aux;
        uint16_t status;

        a0 = map_em((uint16_t)(payload + next));
        scan_memcpy(&aux_slot, (const void *)(uintptr_t)a0, 3);
        a0 = map_em(0x1000);
        status = rd16(a0 + desc + 2);

        /* The descriptor copy defines only the low three bytes. The
           original loads the entire word, including the untouched byte. */
        __asm__ volatile ("lw %0, %1" : "=r"(aux) : "m"(aux_slot));

        if (status & 0x0200u) {
            wr32(env + 44, aux);
            wr8(env + 62, 2);
        } else {
            typedef uint32_t (*fn)(uint32_t, uint32_t, uint32_t);
            a0 = ((fn)(uintptr_t)r_ip_funcs_p[548 / 4])(
                env + 72, rx_index, aux);
            if (a0 != 0)
                wr8(env + 62, 1);
            else
                wr8(env + 110, 2);
        }
        wr8(env + 61, 3);
        next = offset + 5;
    } else if ((rd8(env + 109) & 2u) != 0 && rd8(env + 57) == 1) {
        wr8(env + 110, 0);
        wr8(env + 61, 2);
    } else {
        wr8(env + 110, 0);
        wr8(env + 61, 0);
    }

    if (rd16(hdr + 6) & 0x2000u) {
        typedef uint32_t (*match_fn)(uint32_t, uint32_t, uint32_t,
                                     uint32_t, uint32_t, uint32_t);
        typedef uint32_t (*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
        typedef uint32_t (*parse_fn)(uint32_t, uint32_t);
        typedef uint32_t (*one_fn)(uint32_t);

        uint16_t sync_offset = (uint16_t)next;
        uint32_t sid = rd16(env + 104) >> 12;

        if (sync_pending != 0 &&
            ((match_fn)(uintptr_t)r_ip_funcs_p[1088 / 4])(
                index, rx_index, rd8(env + 111), rd32(env + 92),
                rd32(env + 96), sid) != 0) {
            uint32_t msg = ((alloc_fn)(uintptr_t)r_modules_funcs_p[200 / 4])(
                515, 0, 255, 48);

            a0 = ((parse_fn)(uintptr_t)r_ip_funcs_p[1092 / 4])(
                msg + 2, (uint16_t)(payload + sync_offset));
            if (a0 == 0) {
                if (rd16(msg + 2) == 0)
                    wr16(env + 118, rd16(msg + 6));
                a0 = ((one_fn)(uintptr_t)r_modules_funcs_p[216 / 4])(msg - 12);
            } else {
                uint16_t clock_hi;
                uint16_t fine_rx;
                uint8_t rate;
                int16_t fine;
                uint32_t sync_env;
                const uint32_t priv = addr(&sdk_cfg_priv_opts);

                sync_env = rd32(addr(lld_scan_sync_env));
                wr8(msg, rd8(sync_env));

                a0 = map_em(0x1000) + desc + 6;
                wr8(msg + 30, rd16(a0) >> 14);

                a0 = map_em(0x1000);
                clock_hi = rd16(a0 + desc + 10);
                if (clock_hi & 0xf000u)
                    scan_check_failed(1000);

                a0 = map_em(0x1000);
                wr32(msg + 24, ((uint32_t)clock_hi << 16) |
                               rd16(a0 + desc + 8));

                a0 = map_em(0x1000);
                fine_rx = rd16(a0 + desc + 12);
                rate = rd8(msg + 30);
                fine = (int16_t)(624 - 2 * (int32_t)rd16(
                    addr(lld_exp_sync_pos_tab) + 2u * rate) -
                    (int32_t)(fine_rx & 1023u));
                if ((rd8(priv + 60) & 2u) != 0 &&
                    (uint8_t)(rate - 2) <= 1u)
                    fine = (int16_t)(fine - 2 * (int32_t)rd16(priv + 62));

                if ((uint16_t)(fine + 1249) > 1873u)
                    scan_check_failed(1811);

                while (fine < 0) {
                    fine = (int16_t)(fine + 625);
                    wr32(msg + 24, (rd32(msg + 24) - 1u) & 0x0fffffffu);
                }
                wr16(msg + 28, (uint16_t)fine);

                a0 = map_em(0x1000);
                {
                    uint16_t value = rd16(a0 + desc + 14);
                    sync_env = rd32(addr(lld_scan_sync_env));
                    wr16(msg + 32, value);
                }
                wr8(msg + 31, (uint8_t)sid);
                wr8(msg + 34, rd8(sync_env + 3));
                scan_memcpy((void *)(uintptr_t)(msg + 35),
                            (const void *)(uintptr_t)(sync_env + 4), 6);

                ((void (*)(uint32_t))(uintptr_t)r_modules_funcs_p[224 / 4])(msg);
                a0 = ((one_fn)(uintptr_t)r_modules_funcs_p[272 / 4])(
                    rd32(addr(lld_scan_sync_env)));
                wr32(addr(lld_scan_sync_env), 0);
            }
        } else {
            a0 = map_em((uint16_t)(payload + sync_offset + 2));
            wr16(env + 118, rd16_bytes(a0));
        }
        next += 18;
    }

    if (rd16(hdr + 6) & 0x4000u) {
        a0 = map_em((uint16_t)(payload + next));
        wr8(env + 115, rd8(a0));
    }

    return a0;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void *p_lld_env;
extern void *p_ble_util_buf_env;

extern uint8_t lld_con_env[];
extern uint8_t llc_env[];
extern uint8_t lld_adv_env[];
extern uint8_t lld_per_adv_env[];
extern uint8_t lld_scan_env[];
extern uint8_t lld_sync_env[];
extern uint8_t g_event_empty[];
extern uint8_t ke_env[];
extern uint8_t sch_arb_env[];
extern uint8_t hci_tl_env[];

extern int ets_printf(const char *, ...);

/* Retain this dependency: the supplied listing does not include its body.
 * If it is local in the archive member, expose it when linking this unit.
 */
extern uint32_t snap_elapsed_ms(uint32_t now, uint32_t then);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t rd8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static inline uint16_t rd16(uintptr_t addr)
{
    return *(const volatile alias_u16 *)addr;
}

static inline uint32_t rd32(uintptr_t addr)
{
    return *(const volatile alias_u32 *)addr;
}

static inline uint16_t exchange_read16(uint32_t region, uint32_t offset)
{
    typedef uintptr_t (*map_fn)(uint32_t);
    uintptr_t base = ((map_fn)r_plf_funcs_p[188 / 4])(region);
    return rd16(base + offset);
}

static inline uint32_t list_count(uintptr_t head)
{
    uint32_t count = 0;
    while (head != 0 && count < 1001) {
        ++count;
        head = rd32(head);
    }
    return count;
}

static inline void dump_txdesc(uint32_t activity, uint32_t count)
{
    ets_printf(" T");

    uint32_t offset = activity * 126;
    uint32_t limit = count < 9 ? count : 9;
    uint32_t j = 0;
    do {
        unsigned a = exchange_read16(0x1400, offset);
        unsigned b = exchange_read16(0x1400, offset + 2);
        unsigned c = exchange_read16(0x1400, offset + 4);
        ets_printf(" %d:%04x,%04x,%04x", j, a, b, c);
        offset += 14;
        ++j;
    } while (j < limit);

    ets_printf("\n");
}

uint32_t ble_debug_controller_snap(void)
{
    typedef uintptr_t (*addr_fn)(void);
    typedef uint64_t (*clock_fn)(void);
    typedef void (*assert_fn)(int, const char *, int);

    uintptr_t config = ((addr_fn)r_plf_funcs_p[56 / 4])();
    unsigned activity_count = rd8(config + 13);
    uint64_t clock_words = ((clock_fn)r_modules_funcs_p[708 / 4])();
    uint32_t now = (uint32_t)clock_words;
    uint32_t clock_high = (uint32_t)(clock_words >> 32);

    uintptr_t env = (uintptr_t)p_lld_env;
    unsigned next = rd8(env + 218);
    unsigned tail = rd8(env + 217);
    unsigned head = rd8(env + 216);
    ets_printf("\n>S %x.%d %d %d %d\n", now, clock_high, head, tail, next);

    for (unsigned i = 0; i < activity_count; ++i) {
        uint32_t offset = i * 90;
        unsigned kind = exchange_read16(0x400, offset) & 31u;
        if (kind == 0)
            continue;

        unsigned a = exchange_read16(0x400, offset + 2);
        unsigned b = exchange_read16(0x400, offset + 24);
        unsigned c = exchange_read16(0x400, offset + 4);
        unsigned d = exchange_read16(0x400, offset + 22);
        unsigned e = exchange_read16(0x400, offset + 28);
        ets_printf(">%d %x %04x %04x %04x %04x %04x\n", i, kind, a, b, c, d, e);

        uintptr_t p;
        switch (kind) {
        case 2:
        case 3: {
            unsigned v0 = exchange_read16(0x400, offset + 34);
            unsigned v1 = exchange_read16(0x400, offset + 80);
            unsigned v2 = exchange_read16(0x400, offset + 40);
            unsigned v3 = exchange_read16(0x400, offset + 42);
            unsigned v4 = exchange_read16(0x400, offset + 32);
            unsigned v5 = exchange_read16(0x400, offset + 26);
            unsigned v6 = exchange_read16(0x400, offset + 86);
            ets_printf(" %04x %04x %04x %04x %04x %04x %04x\n", v0, v1, v2, v3, v4, v5, v6);

            p = rd32((uintptr_t)lld_con_env + 4 * i);
            if (p == 0)
                break;

            unsigned flags = rd16(p + 132);
            ets_printf(" C%d %c %d %lu %d %lu %d %d %d %d %04x\n", i, (flags & 1u) ? 'S' : 'M',
                       rd8(p + 143), rd32(p + 100), rd16(p + 114),
                       rd32(p + 104), rd16(p + 124), (int8_t)rd8(p + 149),
                       rd8(p + 148), rd8(p + 147), flags);

            uint32_t count = list_count(rd32(p + 40));
            ets_printf("  %d %d %d %d %d\n", rd8(p + 70), rd16(p + 68), count,
                       rd32(p + 36) != 0, rd8((uintptr_t)g_event_empty + i));

            uint32_t t0 = rd32(p + 72);
            uint32_t dt0 = snap_elapsed_ms(now, t0);
            uint32_t t1 = rd32(p + 84);
            uint32_t dt1 = snap_elapsed_ms(now, t1);
            uint32_t t2 = rd32(p + 80);
            uint32_t dt2 = snap_elapsed_ms(now, t2);
            uint32_t t3 = rd32(p + 88);
            uint32_t dt3 = snap_elapsed_ms(now, t3);
            ets_printf("  %lx(%ld) %lx(%ld) %lx(%ld) %lx(%ld)\n", t0, dt0, t1, dt1, t2, dt2, t3, dt3);

            uint32_t t4 = rd32(p + 4);
            uint32_t dt4 = snap_elapsed_ms(now, t4);
            ets_printf("  %lx.%lu(%ld) %d %lu %d\n", t4, rd32(p + 8), dt4, (int16_t)rd16(p + 108),
                       rd32(p + 76), rd16(p + 116));

            uintptr_t llc = rd32((uintptr_t)llc_env + 4 * i);
            if (llc != 0) {
                uint32_t pending = list_count(rd32(llc + 40));
                ets_printf("  %d %d %d %d %d %d %04x %d %d\n", rd16(llc + 14), rd16(llc + 16), rd16(llc + 18),
                           rd8(llc + 28), rd8(llc + 29), rd8(llc + 68),
                           rd16(llc + 66), pending, rd8(llc + 69));
            }

            dump_txdesc(i, 2);
            break;
        }

        case 4:
        case 5:
        case 6:
            p = rd32((uintptr_t)lld_adv_env + 4 * i);
            if (p != 0) {
                uint32_t t = rd32(p + 4);
                uint32_t dt = snap_elapsed_ms(now, t);
                ets_printf(" V%d %d %04x %lu %d %d %d %d %d %lx(%ld)\n", i, rd8(p + 137), rd16(p + 116), rd32(p + 100),
                           rd16(p + 130), rd16(p + 132), (int8_t)rd8(p + 141),
                           rd8(p + 142), rd8(p + 144), t, dt);
                unsigned n = rd8(p + 146);
                if (n != 0)
                    dump_txdesc(i, n);
            }
            p = rd32((uintptr_t)lld_per_adv_env + 4 * i);
            if (p != 0) {
                ets_printf(" P%d %d %lu %d %d %d %d\n", i, rd8(p + 83), rd32(p + 64), rd16(p + 76),
                           (int8_t)rd8(p + 86), rd8(p + 85), rd8(p + 88));
            }
            break;

        case 8:
        case 9:
        case 10:
        case 11:
            p = rd32((uintptr_t)lld_scan_env);
            if (p != 0 && rd8(p + 13) == i) {
                uint32_t t = rd32(p + 8);
                uint32_t dt = snap_elapsed_ms(now, t);
                ets_printf(" S%d %x %d %lx(%ld)\n", i, rd8(p + 12), rd8(p + 21), t, dt);
            }
            dump_txdesc(i, 1);
            break;

        case 14:
        case 15:
            ets_printf(" I%d\n", i);
            dump_txdesc(i, 1);
            break;

        case 28:
        case 29:
        case 30:
            /* Retail's switch table sends kinds 28..30 to their own line (.L19,
               lld_debug_snap.o +0x8c2), not to the default one. */
            ets_printf(" X%d\n", i);
            break;

        default:
            /* Retail passes the kind as the second argument (a2, +0x4d0). */
            ets_printf(" ?%d %x\n", i, kind);
            break;
        }

        p = rd32((uintptr_t)lld_sync_env + 4 * i);
        if (p != 0) {
            uint32_t t0 = rd32(p + 4);
            uint32_t dt0 = snap_elapsed_ms(now, t0);
            uint32_t t1 = rd32(p + 56);
            uint32_t dt1 = snap_elapsed_ms(now, t1);
            ets_printf(" Y%d %d %d %d %d %lu %lx(%ld) %lx(%ld)\n", i, rd8(p + 91), rd8(p + 89), rd16(p + 74),
                       rd8(p + 87), rd32(p + 64), t0, dt0, t1, dt1);
        }
    }

    env = (uintptr_t)p_lld_env;
    tail = rd8(env + 217);
    head = rd8(env + 216);
    ets_printf(">R %d %d\n", head, tail);

    for (unsigned i = 0; i < 10; ++i) {
        uint32_t offset = i * 20;
        uint16_t status = exchange_read16(0x1000, offset);
        unsigned a = exchange_read16(0x1000, offset + 2);
        unsigned b = exchange_read16(0x1000, offset + 4);
        unsigned c = exchange_read16(0x1000, offset + 6);
        unsigned d = exchange_read16(0x1000, offset + 12);
        uint32_t hi = exchange_read16(0x1000, offset + 10);

        if ((hi & 0xf000u) != 0) {
            ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_debug_snap.c", 1000);
        }

        uint32_t lo = exchange_read16(0x1000, offset + 8);
        unsigned fine = exchange_read16(0x1000, offset + 12);
        uint32_t t = (hi << 16) | lo;
        uint16_t remaining = (uint16_t)(624 - (int)(fine & 1023u));
        uint32_t dt = snap_elapsed_ms(now, t);
        ets_printf(" %d:%c %02x %04x %04x %x %lx.%d(%ld)\n", i, (status & 0x8000u) ? 'D' : '_',
                   a & 0xffu, b, c, d >> 11, t, remaining, dt);
    }

    uintptr_t buffers = (uintptr_t)p_ble_util_buf_env;
    if (buffers != 0) {
        uint32_t a = list_count(rd32(buffers));
        uint32_t b = list_count(rd32(buffers + 8));
        uint32_t c = list_count(rd32(buffers + 16));
        uint32_t d = list_count(rd32(buffers + 24));
        ets_printf(">B %d/%d %d/%d %d/%d %d/%d\n", a, 20, b, 9, c, 12, d, 10);
    }

    uintptr_t kernel = (uintptr_t)ke_env;
    uint32_t a = list_count(rd32(kernel));
    uint32_t b = list_count(rd32(kernel + 8));
    uint32_t c = list_count(rd32(kernel + 16));
    ets_printf(">K %d %d %d\n", a, b, c);

    uintptr_t arb = (uintptr_t)sch_arb_env;
    a = list_count(rd32(arb));
    c = list_count(rd32(arb + 12));
    b = rd32(arb + 8) != 0;
    ets_printf(">Q %d %d %d\n", a, b, c);

    uintptr_t hci = (uintptr_t)hci_tl_env;
    ets_printf(">H %d", list_count(rd32(hci)));
    ets_printf(" %d", list_count(rd32(hci + 8)));
    ets_printf(" %d\n", (int8_t)rd8(hci + 21));

    volatile uint32_t *const selector = (volatile uint32_t *)(uintptr_t)0x60031050u;
    volatile uint32_t *const data = (volatile uint32_t *)(uintptr_t)0x60031054u;
    uint32_t saved = *selector;
    *selector = 0x83828180u;
    uint32_t first = *data;
    *selector = 0x838295a8u;
    uint32_t second = *data;
    *selector = saved;
    ets_printf(">D %08lx %08lx\n", first, second);

    uintptr_t stats = ((addr_fn)r_ip_funcs_p[2332 / 4])();
    int printed_header = 0;
    for (unsigned i = 0; i < activity_count; ++i) {
        if (rd32((uintptr_t)lld_con_env + 4 * i) == 0)
            continue;

        uintptr_t words = stats + 40 + 2 * i;
        uintptr_t bytes = stats + 4 * i;
        uintptr_t empty = (uintptr_t)g_event_empty + i;
        if (rd16(words) == 0 && rd8(bytes) == 0 &&
            rd8(words + 21) == 0 && rd8(empty) == 0)
            continue;

        if (!printed_header)
            ets_printf(">E");

        unsigned x = rd8(words + 21);
        unsigned y = rd8(empty);
        unsigned z = rd8(bytes + 3);
        unsigned w = rd8(bytes);
        unsigned v = rd16(words);
        ets_printf(" %d:%d %d %d %d %d", i, v, w, z, x, y);
        printed_header = 1;
    }

    if (printed_header)
        ets_printf(" %lx\n", rd32(stats + 80));

    return (uint32_t)ets_printf(">.\n");
}

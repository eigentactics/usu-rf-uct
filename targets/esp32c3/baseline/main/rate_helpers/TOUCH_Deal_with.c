/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern void *pTouchGlob;
extern void *pAPListHead;
extern void *SC_EVENT;
extern void *SC_TAG;
extern void **g_osi_funcs_p;
extern uint8_t *g_wifi_nvs;
extern uint8_t SnifGlob[32];
extern uint8_t ET_Multicast_bssid[6];
extern uint8_t ET_Broadcast_bssid[6];
extern uint8_t TouchRestart_ht20_timer[20];
extern uint8_t TouchRestart_ht40_timer[20];
extern uint8_t Restart_delay_timer[20];
extern uint8_t sc_restart_flag;
extern uint8_t sc_enc_evt[216];
extern uint32_t g_pwd_max_len;
extern uint32_t g_encrypt_enable;

extern uint32_t TOUCH_Find_sync_ht20(uint8_t *, uint32_t);
extern uint32_t TOUCH_Find_sync_ht40(uint8_t *, uint32_t);
extern uint32_t esp_crc8(const uint8_t *, uint32_t);
extern uint32_t esp_wifi_set_channel(uint8_t, int);
extern uint32_t esp_wifi_set_promiscuous(bool);
extern uint32_t chm_get_band_from_chan(uint8_t);
extern void restart_delay_cb(void *);

/* Keep the library calls explicit, including calls with a zero byte count. */
extern void *touch_copy(void *, const void *, size_t) __asm__("memcpy");
extern void *touch_fill(void *, int, size_t) __asm__("memset");
extern int touch_cmp(const void *, const void *, size_t) __asm__("memcmp");
extern size_t touch_len(const char *) __asm__("strlen");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define U16(p, off) (*(alias_u16 *)((uint8_t *)(p) + (off)))
#define U32(p, off) (*(alias_u32 *)((uint8_t *)(p) + (off)))
#define S16(p, off) ((int16_t)U16(p, off))
#define TOUCH ((uint8_t *)pTouchGlob)
#define AP_NEXT(p) ((uint8_t *)(uintptr_t)U32(p, 88))
#define AP_FIRST() AP_NEXT(pAPListHead)
#define STR(p) ((const char *)(p))
#define VALUE(p, i) ((p)[190 + 2 * (i)])
#define COUNT(p, i) ((p)[191 + 2 * (i)])

/*
 * The common machine-code exit leaves a0 unchanged. Track the ABI result
 * of calls and the explicit a0 assignments that can reach that exit.
 */
#define COPY(d, s, n) (r = (uint32_t)(uintptr_t)touch_copy((d), (s), (n)))
#define CLEAR(d, n) (r = (uint32_t)(uintptr_t)touch_fill((d), 0, (n)))
#define CMP(a, b, n) (r = (uint32_t)touch_cmp((a), (b), (n)))
#define LEN(p) (r = (uint32_t)touch_len(STR(p)))
#define CRC(p, n) (r = esp_crc8((p), (n)))

typedef uint32_t (*osi_log_fn)(int, void *, const char *, ...);
typedef uint32_t (*osi_time_fn)(void);
typedef uint32_t (*osi_timer_fn)(void *);
typedef uint32_t (*osi_timer_cb_fn)(void *, void (*)(void *), void *);
typedef uint32_t (*osi_timer_arm_fn)(void *, uint32_t, bool);
typedef uint32_t (*osi_event_fn)(void *, int32_t, const void *, size_t, uint32_t);

#define LOG(level, fmt, ...) do {                                            \
    void **table_ = g_osi_funcs_p;                                             \
    if (table_ != NULL && table_[83] != NULL) {                                \
        osi_log_fn logger_ = (osi_log_fn)table_[83];                           \
        void *tag_ = SC_TAG;                                                   \
        int time_ = (int)((osi_time_fn)table_[85])();                          \
        r = logger_((level), tag_, (fmt), time_, (const char *)SC_TAG,          \
                    ##__VA_ARGS__);                                          \
    }                                                                        \
} while (0)

uint32_t TOUCH_Deal_with(uint8_t *packet, uint32_t mode)
{
    uint32_t r = (uint32_t)(uintptr_t)packet;
    int rssi = (int8_t)packet[0];
    uint8_t *t, *ap;
    uint8_t code[2];
    bool ht40;
    unsigned limit_off, known_off, ssid_off, mac_off;
    unsigned rhs, total, pass;
    _Alignas(4) uint8_t event[116];

    if (rssi < -84)
        return r;

    if (mode == 3) {
        ht40 = true;
        uint32_t rx = U32(packet, 44);

        if (U32(packet, 4) & UINT32_C(0x08000000)) {
            rx = (rx & UINT32_C(0xfffff000)) | ((rx - 4) & 0xfff);
            U32(packet, 44) = rx;
        }

        t = TOUCH;
        uint32_t state = U32(t, 4);
        if (state == 0)
            return TOUCH_Find_sync_ht40(packet, mode);
        if (state == 2) {
            U32(t, 0) = 2;
            return r;
        }
        if (state != 1)
            return r;

        ap = AP_FIRST();
        unsigned delta = (uint16_t)((rx & 0xfff) - U16(t, 116) - 40);
        if (delta > 360 || (t[121] == 1 && delta > 256u + t[41]))
            return r;
        if (!t[418] && (unsigned)(rssi - S16(t, 114) + 15) > 30)
            return r;
        if (U16(t, 186) == delta)
            return r;

        U16(t, 186) = delta;
        U16(t, 188) = (uint16_t)rssi;
        for (unsigned off = 158; off != 186; off += 4) {
            U16(t, off) = U16(t, off + 4);
            U16(t, off + 2) = U16(t, off + 6);
        }
        if (S16(t, 170) <= 255)
            return r;

        for (int left = 2; left >= 0; --left) {
            t = TOUCH;
            if (S16(t, 158 + 4 * left) > 255)
                return r;
            for (int right = 4; right < 7; ++right) {
                t = TOUCH;
                int y = S16(t, 158 + 4 * right);
                if (y > 255)
                    break;
                int x = S16(t, 158 + 4 * left);
                code[0] = (uint8_t)(((uint16_t)x << 4) | (y & 15));
                code[1] = t[170];
                unsigned expected = (x & 240) | (((unsigned)y >> 4) & 15);
                if (CRC(code, 2) != expected)
                    continue;
                if (code[1] > 104)
                    return r;
                if (SnifGlob[24] == 1) {
                    LOG(3, code[1] <= 8 ? "I (%d) %s: F|%d-%d\n"
                                         : "I (%d) %s: F|%c-%d\n",
                        code[0], code[1]);
                }
                t = TOUCH;
                t[114] = t[114]; /* The RSSI update is a signed halfword. */
                (void)S16(t, 114);
                U16(t, 114) = (uint16_t)((S16(t, 160 + 4 * left) +
                                          S16(t, 160 + 4 * right) +
                                          S16(t, 172) + S16(t, 114)) / 4);
                goto got_code;
            }
        }
        return r;
    }

    if (mode != 2)
        return r;

    ht40 = false;
    t = TOUCH;
    uint32_t state = U32(t, 0);
    if (state == 0)
        return TOUCH_Find_sync_ht20(packet, mode);
    if (CMP(packet + 58, t + 9, 6))
        return r;
    if (CMP(t + 15, ET_Multicast_bssid, 3) == 0) {
        if (CMP(packet + 52, ET_Multicast_bssid, 3) &&
            CMP(packet + 52, ET_Broadcast_bssid, 3))
            return r;
    } else if (CMP(packet + 52, t + 15, 3)) {
        return r;
    }

    if (state != 1) {
        if (state == 2) {
            U32(t, 4) = 2;
            U32(t, 0) = 2;
        }
        return r;
    }

    unsigned delta = (uint16_t)((U32(packet, 44) & 0xfff) - t[8] - 40);
    unsigned seq = U16(packet, 70) >> 4;
    if (packet[48] == 136 && t[28] == 1 &&
        U16(t, 30) != ((unsigned)packet[72] << 8 | packet[73]))
        return r;
    if (delta > 360)
        return r;

    unsigned middle = U16(t, 36);
    if (U16(t, 38) == seq || middle == delta) {
        U16(t, 38) = seq;
        return r;
    }

    unsigned left = U16(t, 34);
    U16(t, 38) = seq;
    U16(t, 32) = left;
    U16(t, 34) = middle;
    U16(t, 36) = delta;
    if ((uint16_t)(middle - 256) > 104 ||
        (t[121] == 1 && middle > 256u + t[40]))
        return r;

    code[0] = (uint8_t)((left << 4) | (delta & 15));
    code[1] = (uint8_t)middle;
    if (CRC(code, 2) != ((left & 240) | ((delta >> 4) & 15)))
        return r;
    if (code[1] > 104)
        return r;
    if (SnifGlob[24] == 1) {
        LOG(3, code[1] <= 8 ? "I (%d) %s: T|%d-%d\n"
                             : "I (%d) %s: T|%c-%d\n",
            code[0], code[1]);
    }

    sc_restart_flag = 1;
    r = ((osi_timer_fn)g_osi_funcs_p[57])(Restart_delay_timer);
    r = ((osi_timer_fn)g_osi_funcs_p[58])(Restart_delay_timer);
    r = ((osi_timer_cb_fn)g_osi_funcs_p[59])(Restart_delay_timer,
                                            restart_delay_cb, NULL);
    r = ((osi_timer_arm_fn)g_osi_funcs_p[56])(Restart_delay_timer, 3000, false);
    t = TOUCH;
    ap = NULL;

got_code:
    limit_off = ht40 ? 41 : 40;
    known_off = ht40 ? 112 : 111;
    ssid_off = ht40 ? 78 : 45;
    mac_off = ht40 ? 412 : 406;

    if (t[121] == 0) {
        switch (code[1]) {
        case 0:
            if (ht40) {
                t[120] = code[0];
                t[122] = 1;
            } else {
                t[122] = 1;
                t[120] = code[0];
            }
            break;
        case 1:
            t[123] = 1;
            t[119] = code[0];
            break;
        case 2:
        case 3:
            t[122 + code[1]] = 1;
            t[40 + code[1]] = code[0];
            break;
        }

        if (U16(t, 124) == 0x0101 &&
            (U32(t, 120) & UINT32_C(0xffff0000)) == UINT32_C(0x01010000)) {
            total = t[120];
            pass = t[119];
            if ((uint8_t)(total - 10) > 95 ||
                pass > (uint16_t)g_pwd_max_len ||
                (int)total - (int)pass > 41 || pass + 9 >= total) {
                U16(t, 122) = 0;
                U16(t, 124) = 0;
                return r;
            }

            unsigned ssid_len = total - pass - 9;
            t[121] = 1;

            if (ht40) {
                if (t[111] == 1) {
                    size_t n = LEN(t + 45);
                    COPY(t + 78, t + 45, n);
                    COPY(t + 412, t + 406, 6);
                    t[112] = t[111];
                } else {
                    uint8_t matches = 0;
                    for (; ap != NULL; ap = AP_NEXT(ap)) {
                        uint8_t *current = TOUCH;
                        if (LEN(ap + 51) != ssid_len || !ap[51])
                            continue;
                        rhs = current[42];
                        if (CRC(ap + 51, ssid_len) != rhs)
                            continue;
                        rhs = TOUCH[43];
                        if (CRC(ap, 6) == rhs)
                            ++matches;
                    }
                    if (matches == 1) {
                        for (ap = AP_FIRST(); ap != NULL; ap = AP_NEXT(ap)) {
                            uint8_t *current = TOUCH;
                            if (LEN(ap + 51) != ssid_len || !ap[51])
                                continue;
                            rhs = current[42];
                            if (CRC(ap + 51, ssid_len) != rhs)
                                continue;
                            rhs = TOUCH[43];
                            if (CRC(ap, 6) != rhs)
                                continue;

                            current = TOUCH;
                            size_t n = LEN(current + 78);
                            CLEAR(current + 78, n);
                            n = LEN(ap + 51);
                            COPY(current + 78, ap + 51, n);
                            COPY(current + 412, ap, 6);
                            if (ap[84] != current[26] && ap[84] &&
                                !current[24]) {
                                r = esp_wifi_set_channel(ap[84], ap[46]);
                                TOUCH[418] = 1;
                                if (SnifGlob[24] == 1) {
                                    LOG(3, "I (%d) %s: F|reset ch %d\n",
                                        ap[84]);
                                    goto log_ht40_ssid;
                                }
                            }
                            if (SnifGlob[24] == 1) {
log_ht40_ssid:
                                LOG(3, "I (%d) %s: F|SCAN SSID: %s\n",
                                    STR(TOUCH + 78));
                            }
                            TOUCH[112] = 1;
                        }
                    }
                }

                t = TOUCH;
                t[41] = t[112] == 1 ? (uint8_t)(t[119] + 9) : t[120];
                if (!t[112]) {
                    uint8_t matches = 0, channel = 1, width = 0;

                    for (ap = AP_FIRST(); ap != NULL; ap = AP_NEXT(ap)) {
                        if (ap[51])
                            continue;
                        rhs = TOUCH[43];
                        if (CRC(ap, 6) == rhs) {
                            channel = ap[84];
                            width = ap[46];
                            ++matches;
                        }
                    }
                    if (matches == 1) {
                        t = TOUCH;
                        if ((t[26] != channel || t[27] != width) &&
                            channel && !t[24]) {
                            r = esp_wifi_set_channel(channel, width);
                            TOUCH[418] = 1;
                            if (SnifGlob[24] != 1)
                                goto store_code;
                            LOG(3, "I (%d) %s: F|hide reset ch:%d,width:%d\n",
                                channel, width);
                            goto log_ht40_header;
                        }
                    }
                }
                if (SnifGlob[24] == 1) {
log_ht40_header:
                    LOG(3, "I (%d) %s: F|all lenth: %d,pswd lenth: %d\n",
                        TOUCH[120], TOUCH[119]);
                    LOG(3, "I (%d) %s: F|SCAN CRC SSID: %d\n", TOUCH[112]);
                }
            } else {
                uint8_t band1_candidates = 0, band2_candidates = 0;

                for (ap = AP_FIRST(); ap != NULL; ap = AP_NEXT(ap)) {
                    uint8_t *current = TOUCH;
                    if (CMP(ap, ET_Multicast_bssid, 3) == 0 ||
                        CMP(ap, ET_Broadcast_bssid, 6) == 0)
                        continue;
                    if (LEN(ap + 51) != ssid_len)
                        continue;
                    rhs = current[42];
                    if (CRC(ap + 51, ssid_len) != rhs)
                        continue;

                    current = TOUCH;
                    if (current[23] != 1) {
                        if (CMP(current + 15, ap, 6))
                            continue;
                    } else {
                        rhs = current[43];
                        uint32_t crc = CRC(ap, 6);
                        current = TOUCH;
                        if (crc == rhs) {
                            if (CMP(current + 9, ap, 6)) {
                                if ((r = chm_get_band_from_chan(ap[84])) == 2)
                                    ++band2_candidates;
                                else
                                    ++band1_candidates;
                                TOUCH[111] = 0;
                                continue;
                            }
                        } else {
                            if (U32(g_wifi_nvs, 1480) - 1u > 1u ||
                                CMP(current + 9, ap, 6))
                                continue;
                        }
                    }

                    size_t n = LEN(current + 45);
                    CLEAR(current + 45, n);
                    n = LEN(ap + 51);
                    COPY(current + 45, ap + 51, n);
                    COPY(current + 406, ap, 6);
                    if (SnifGlob[24] == 1)
                        LOG(3, "I (%d) %s: T|SCAN SSID: %s\n", STR(TOUCH + 45));
                    TOUCH[111] = 1;
                    break;
                }

                if (U32(g_wifi_nvs, 1480) == 3) {
                    unsigned band = 0;
                    if ((r = chm_get_band_from_chan(TOUCH[24])) == 1 &&
                        band2_candidates == 1)
                        band = 2;
                    else if ((r = chm_get_band_from_chan(TOUCH[24])) == 2 &&
                             band1_candidates == 1)
                        band = 1;

                    if (band) {
                        for (ap = AP_FIRST(); ap != NULL; ap = AP_NEXT(ap)) {
                            rhs = TOUCH[43];
                            if (CRC(ap, 6) != rhs ||
                                (r = chm_get_band_from_chan(ap[84])) != band)
                                continue;
                            uint8_t *current = TOUCH;
                            size_t n = LEN(current + 45);
                            CLEAR(current + 45, n);
                            n = LEN(ap + 51);
                            COPY(current + 45, ap + 51, n);
                            COPY(current + 406, ap, 6);
                            current[111] = 1;
                            break;
                        }
                    }
                }

                t = TOUCH;
                t[40] = t[111] == 1 ? (uint8_t)(t[119] + 9) : t[120];
                if (SnifGlob[24] == 1) {
                    LOG(3, "I (%d) %s: T|all len:%d,pass len:%d\n",
                        TOUCH[120], TOUCH[119]);
                    LOG(3, "I (%d) %s: T|scan ap: %d\n", TOUCH[111]);
                }
            }
        }
    }

store_code:
    t = TOUCH;
    unsigned index = code[1];
    unsigned count = COUNT(t, index);
    if (!count) {
        VALUE(t, index) = code[0];
        COUNT(t, index) = 1;
    } else if (VALUE(t, index) == code[0]) {
        COUNT(t, index) = (uint8_t)(count + 1);
    } else if (count == 1) {
        COUNT(t, index) = 0;
        VALUE(t, index) = 0;
    } else {
        COUNT(t, index) = (uint8_t)(count - 1);
        return r;
    }

    if (t[121] != 1)
        return r;

    bool missing = false;
    for (uint8_t i = 4; i < t[limit_off]; ++i) {
        r = COUNT(t, i);
        if (!r)
            missing = true;
    }
    if (missing)
        return r;

    t[44] = 0;
    total = t[120];
    if (t[known_off] == 1) {
        pass = t[119];
        r = ht40 ? pass + 8 : pass;
        for (uint8_t i = 0; i <= pass + 8; ++i)
            if (i != 4)
                t[44] ^= VALUE(t, i);
        for (uint8_t i = 0; (int)i < (int)total - (int)pass - 9; ++i)
            t[44] ^= t[ssid_off + i];
    } else {
        r = 4;
        for (uint8_t i = 0; i != total; ++i)
            if (i != 4)
                t[44] ^= VALUE(t, i);
    }

    if (t[44] != VALUE(t, 4)) {
        if (SnifGlob[24] == 1)
            LOG(3, ht40 ? "I (%d) %s: F|XOR\n" : "I (%d) %s: T|XOR\n");
        t = TOUCH;
        for (unsigned i = 0; i < 4; ++i) {
            if (COUNT(t, i) <= 1) {
                t[122 + i] = 0;
                t[121] = 0;
                U16(t, 190 + 2 * i) = 0;
                t[known_off] = 0;
                CLEAR(t + ssid_off, 33);
            }
        }
        unsigned end = t[limit_off];
        for (uint8_t i = 4; i < end; ++i) {
            if (COUNT(t, i) <= 1) {
                VALUE(t, i) = 0;
                COUNT(t, i) = 0;
            }
        }
        return r;
    }

    if (!ht40)
        U16(t, 38) = 0;
    if (SnifGlob[24] == 1) {
        for (uint8_t i = 0; i < TOUCH[limit_off]; ++i) {
            const char *fmt = ht40
                ? (i <= 8 ? "I (%d) %s: F|%d-%d-%d\n"
                          : "I (%d) %s: F|%d-%c-%d\n")
                : (i <= 8 ? "I (%d) %s: T|%d-%d-%d\n"
                          : "I (%d) %s: T|%d-%c-%d\n");
            LOG(3, fmt, i, VALUE(TOUCH, i), COUNT(TOUCH, i));
        }
    }

    CLEAR(event, sizeof event);
    CLEAR(sc_enc_evt, sizeof sc_enc_evt);
    t = TOUCH;
    pass = t[119];
    unsigned max_index = (uint16_t)g_pwd_max_len + 9u;
    bool encrypted = (uint8_t)g_encrypt_enable != 0;
    for (uint8_t i = 9; i <= pass + 8 && i <= max_index; ++i) {
        if (encrypted)
            sc_enc_evt[116 + i - 9] = VALUE(t, i);
        else
            event[32 + i - 9] = VALUE(t, i);
    }
    if (t[known_off] == 1) {
        size_t n = LEN(t + ssid_off);
        COPY(event, t + ssid_off, n);
    } else {
        total = t[120];
        for (unsigned i = (uint8_t)(pass + 9);
             (uint8_t)i < total && i <= pass + 41; ++i)
            event[i - pass - 9] = VALUE(t, (uint8_t)i);
    }

    for (unsigned i = 0; i < 4; ++i)
        t[400 + i] = VALUE(t, 5 + i);
    t[405] = t[120];
    if (t[known_off] == 1) {
        event[96] = 1;
        COPY(event + 97, t + mac_off, 6);
    } else {
        event[96] = 0;
    }

    LOG(3, ht40 ? "I (%d) %s: F|pswd: %s\n" : "I (%d) %s: T|pswd: %s\n",
        STR(event + 32));
    LOG(3, ht40 ? "I (%d) %s: F|ssid: %s\n" : "I (%d) %s: T|ssid: %s\n",
        STR(event));
    if (event[96]) {
        LOG(3, ht40 ? "I (%d) %s: F|bssid: %02x:%02x:%02x:%02x:%02x:%02x\n"
                     : "I (%d) %s: T|bssid: %02x:%02x:%02x:%02x:%02x:%02x\n",
            (unsigned)event[97], (unsigned)event[98], (unsigned)event[99],
            (unsigned)event[100], (unsigned)event[101], (unsigned)event[102]);
    }
    if (esp_wifi_set_promiscuous(false) != 0)
        LOG(1, "E (%d) %s: promiscuous close fail\n");

    r = ((osi_timer_fn)g_osi_funcs_p[57])(TouchRestart_ht40_timer);
    r = ((osi_timer_fn)g_osi_funcs_p[57])(TouchRestart_ht20_timer);
    r = ((osi_timer_fn)g_osi_funcs_p[58])(TouchRestart_ht40_timer);
    r = ((osi_timer_fn)g_osi_funcs_p[58])(TouchRestart_ht20_timer);

    t = TOUCH;
    U32(t, ht40 ? 4 : 0) = 2;
    U32(event, 104) = 0;
    event[108] = t[405];
    COPY(event + 109, t + 400, 4);
    if (event[0]) {
        osi_event_fn post = (osi_event_fn)g_osi_funcs_p[45];
        void *base = SC_EVENT;
        if ((uint8_t)g_encrypt_enable) {
            COPY(sc_enc_evt, event, sizeof event);
            r = post(base, 2, sc_enc_evt, sizeof sc_enc_evt, UINT32_MAX);
        } else {
            r = post(base, 2, event, sizeof event, UINT32_MAX);
        }
    }
    return r;
}

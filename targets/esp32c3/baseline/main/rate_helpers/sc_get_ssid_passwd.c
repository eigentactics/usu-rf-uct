/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

extern void *g_config_data;
extern uint8_t sc_v2_mask_data;
extern uint8_t SnifGlob[32];
extern void **g_osi_funcs_p;
extern void *SC_TAG;
extern void *SC_EVENT;
extern void *pAPListHead;
extern uint32_t g_change_ap;
extern uint8_t zero_mac[6];
extern uint8_t restart_ht40_timer[20];
extern uint8_t restart_ht20_timer[20];
extern void *wpa_crypto_funcs[];

extern int sc_printf(const char *, ...);
extern void sc_set_mask_status(uint8_t, uint8_t);
extern uint32_t sc_zero_ssid(const uint8_t *);
extern uint32_t sc_decode_data(uint32_t, uint8_t, uint8_t *, uint32_t);
extern uint8_t esp_crc8(const uint8_t *, uint32_t);
extern void sc_dec_to_bin(uint16_t);
extern void sc_get_key(uint8_t *, uint32_t);
extern int esp_wifi_set_promiscuous(bool);
extern int esp_wifi_set_channel(uint8_t, int);

/* Keep these as external calls, including copies of constant size. */
extern void *ext_copy(void *, const void *, size_t) __asm__("memcpy");
extern void *ext_fill(void *, int, size_t) __asm__("memset");
extern int ext_compare(const void *, const void *, size_t) __asm__("memcmp");
extern int ext_puts(const char *) __asm__("puts");
extern int ext_putchar(int) __asm__("putchar");

enum {
    CHANNEL = 0xa36,
    FLAGS = 0xa3a,
    PWD_LEN = 0xa3b,
    PWD_FIVE = 0xa3c,
    ENC_LEN = 0xa3d,
    PWD_SEQS = 0xa3e,
    SSID_LEN = 0xa3f,
    SSID_FIVE = 0xa40,
    RVD_LEN = 0xa41,
    RVD_FIVE = 0xa42,
    BSSID_CRC = 0xa43,
    SSID_XOR = 0xa45,
    PWD = 0xa4a,
    SSID = 0xa8b,
    RVD = 0xaac,
    BSSID = 0xaee,
    ENC_TYPE = 0xaf4,
    IV = 0xaf6
};

typedef void (*log_fn)(int, const void *, const char *, ...);
typedef uint32_t (*timestamp_fn)(void);
typedef void (*timer_disarm_fn)(void *);
typedef int (*event_post_fn)(void *, int32_t, const void *, size_t, uint32_t);
typedef int (*decrypt_fn)(const uint8_t *, const uint8_t *, uint8_t *, size_t);

#define CFG ((uint8_t *)g_config_data)
#define DEBUG_ENABLED (SnifGlob[24] == 1)

#define LOG(level, format, ...)                                             \
    do {                                                                   \
        void **osi_ = g_osi_funcs_p;                                       \
        if (osi_ != NULL && osi_[83] != NULL) {                             \
            log_fn log_ = (log_fn)osi_[83];                                 \
            const void *tag_ = SC_TAG;                                     \
            uint32_t time_ = ((timestamp_fn)osi_[85])();                    \
            log_((level), tag_, (format), time_, SC_TAG, ##__VA_ARGS__);     \
        }                                                                  \
    } while (0)

static const char seq_format[] =
    "I (%d) %s: seq[%d]:%d, %d, %d, %d, %d, %d, %d\n";
static const char hex_format[] = " %02X";
static const uint8_t zero_seq[7];

static uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((unsigned)p[0] | ((unsigned)p[1] << 8));
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void clear_seq(uint8_t p[7])
{
    p[0] = p[1] = p[2] = p[3] = p[4] = p[5] = p[6] = 0;
}

static unsigned blocks(unsigned len, unsigned width)
{
    return (len + width - 1) / width;
}

/* Each sequence has eight four-byte records, starting at offset 44. */
static uint8_t *seq_records(uint32_t slot, unsigned seq)
{
    return (uint8_t *)((uintptr_t)CFG + 1248u * slot + 32u * (seq - 1u));
}

static void print_records(uint32_t slot, unsigned seq, bool newline_each)
{
    for (unsigned i = 1; i <= 8; ++i) {
        const uint8_t *record = seq_records(slot, seq) + 40 + 4 * i;
        sc_printf("l: 0x%3x, s: %d ", (unsigned)load_le16(record),
                  (int)record[2]);
        ext_puts("0b");
        record = seq_records(slot, seq) + 40 + 4 * i;
        sc_dec_to_bin(load_le16(record));
        if (newline_each)
            ext_puts("\r");
    }
}

static void mark_records(uint8_t *base)
{
    for (unsigned i = 0; i < 8; ++i)
        base[46 + 4 * i] = 101;
}

static void log_seq(unsigned seq, const uint8_t p[7])
{
    if (DEBUG_ENABLED)
        LOG(3, seq_format, seq, p[0], p[1], p[2], p[3], p[4], p[5], p[6]);
}

uint32_t sc_get_ssid_passwd(uint32_t slot)
{
    uint8_t seq_data[7];
    uint8_t key[16];
    uint8_t iv_data[20] = {0};
    uint8_t work[128];
    uint8_t data[132];
    uint8_t *cfg;

    ext_copy(seq_data, zero_seq, sizeof seq_data);
    ext_fill(data, 0, sizeof data);

    if (!(sc_v2_mask_data & 2)) {
        unsigned count, mode, seq;
        size_t offset = 0;

        cfg = CFG;
        if (cfg[ENC_TYPE] != 0) {
            count = blocks(cfg[ENC_LEN], 5);
            mode = 0;
        } else {
            unsigned pwd_width = cfg[PWD_FIVE] ? 5 : 6;
            unsigned rvd_width = cfg[RVD_FIVE] ? 5 : 6;
            if (pwd_width == 6 && rvd_width == 6)
                count = blocks(cfg[PWD_LEN] + cfg[RVD_LEN], 6);
            else
                count = blocks(cfg[PWD_LEN], pwd_width) +
                        blocks(cfg[RVD_LEN], rvd_width);
            mode = pwd_width == 6 || rvd_width == 6;
        }

        cfg[PWD_SEQS] = (uint8_t)count;
        if (DEBUG_ENABLED)
            LOG(3, "I (%d) %s: seq_count: %d\n", CFG[PWD_SEQS]);

        if (CFG[PWD_SEQS] == 0) {
            sc_set_mask_status(0, 2);
            LOG(3, "I (%d) %s: pwd and rvd_data is none\n");
            goto get_ssid;
        }

        for (seq = 2; ; ++seq) {
            unsigned crc;

            cfg = CFG;
            if (seq > (unsigned)cfg[PWD_SEQS] + 1)
                break;

            if (cfg[ENC_TYPE] == 0) {
                if (cfg[PWD_FIVE] == 1 && cfg[RVD_FIVE] == 0)
                    mode = seq > blocks(cfg[PWD_LEN], 5) + 1;
                else if (cfg[PWD_FIVE] == 0 && cfg[RVD_FIVE] == 1)
                    mode = seq <= blocks(cfg[PWD_LEN], 6) + 1;
            }
            if (DEBUG_ENABLED)
                LOG(3, "I (%d) %s: ascii: %d\n", mode);

            clear_seq(seq_data);
            if (sc_decode_data(slot, (uint8_t)seq, seq_data, mode) == 0)
                return UINT32_MAX;
            if (DEBUG_ENABLED)
                print_records(slot, seq, false);

            if (mode == 0) {
                ext_copy(data + offset, seq_data, 5);
                seq_data[6] = seq_data[5];
                crc = esp_crc8(seq_data, 5);
                offset += 5;
            } else {
                ext_copy(data + offset, seq_data, 6);
                crc = esp_crc8(seq_data, 6) & 63u;
                offset += 6;
            }

            uint8_t *records = seq_records(slot, seq);
            if (seq_data[6] != crc) {
                for (unsigned i = 0; i < 8; ++i)
                    records[46 + 4 * i] >>= 1;
                if (DEBUG_ENABLED)
                    LOG(3, "I (%d) %s: seq[%d]crc error, get data_crc %x, seq_crc: %x\n",
                        seq, (unsigned)seq_data[6], crc);
                return UINT32_MAX;
            }

            mark_records(records);
            log_seq(seq, seq_data);
        }

        if (!(sc_v2_mask_data & 16)) {
            if (cfg[ENC_TYPE] == 1) {
                ext_fill(cfg + IV, 0, 16);
            } else if (cfg[ENC_TYPE] == 2) {
                for (;;) {
                    unsigned crc;

                    cfg = CFG;
                    if (seq > (unsigned)cfg[PWD_SEQS] + 5) {
                        ext_copy(cfg + IV, iv_data, 16);
                        break;
                    }

                    clear_seq(seq_data);
                    if (sc_decode_data(slot, (uint8_t)seq, seq_data, 0) == 0)
                        return UINT32_MAX;
                    if (DEBUG_ENABLED)
                        print_records(slot, seq, true);

                    ext_copy(iv_data + 5 * ((int)seq - 2 - CFG[PWD_SEQS]),
                             seq_data, 5);
                    crc = esp_crc8(seq_data, 5);
                    if (seq_data[5] != crc) {
                        LOG(3, "I (%d) %s: seq[%d]crc error, data_crc %x, seq_crc: %x\n",
                            seq, (unsigned)seq_data[6], crc);
                        seq_records(slot, seq)[46] >>= 1;
                        return UINT32_MAX;
                    }
                    mark_records(seq_records(slot, seq));
                    log_seq(seq, seq_data);
                    ++seq;
                }
            }
            sc_set_mask_status(0, 16);
        }

        cfg = CFG;
        unsigned pwd_len = cfg[PWD_LEN];
        if (pwd_len != 0 || cfg[RVD_LEN] != 0) {
            unsigned type = cfg[ENC_TYPE];
            if (type == 0) {
                unsigned split = pwd_len;
                if (cfg[PWD_FIVE])
                    split = 5 * blocks(pwd_len, 5);
                else if (cfg[RVD_FIVE])
                    split = 6 * blocks(pwd_len, 6);
                ext_copy(cfg + PWD, data, pwd_len);
                ext_copy(cfg + RVD, data + split, cfg[RVD_LEN]);
            } else if (type <= 2) {
                ext_fill(work, 0, sizeof work);
                ext_copy(work, data, cfg[ENC_LEN]);
                sc_get_key(key, sizeof key);
                if (DEBUG_ENABLED) {
                    LOG(3, "I (%d) %s: key:\n");
                    for (unsigned i = 0; i < sizeof key; ++i)
                        sc_printf(hex_format, (unsigned)key[i]);
                    ext_putchar('\n');

                    LOG(3, "I (%d) %s: enc_data:\n");
                    for (unsigned i = 0; i < CFG[ENC_LEN]; ++i)
                        sc_printf(hex_format, (unsigned)work[i]);
                    ext_putchar('\n');
                }

                if (wpa_crypto_funcs[5] != NULL) {
                    cfg = CFG;
                    ((decrypt_fn)wpa_crypto_funcs[5])(key, cfg + IV, work,
                                                      cfg[ENC_LEN]);
                }
                if (DEBUG_ENABLED) {
                    LOG(3, "I (%d) %s: dec_data:\n");
                    for (unsigned i = 0; i < CFG[ENC_LEN]; ++i)
                        sc_printf(hex_format, (unsigned)work[i]);
                    ext_putchar('\n');
                }

                cfg = CFG;
                pwd_len = cfg[PWD_LEN];
                ext_copy(cfg + PWD, work, pwd_len);
                ext_copy(cfg + RVD, work + pwd_len, cfg[RVD_LEN]);
                if (DEBUG_ENABLED)
                    LOG(3, "I (%d) %s: pwd: %s, rvd_data: %s\n",
                        (const char *)CFG + PWD, (const char *)CFG + RVD);
            } else {
                LOG(1, "E (%d) %s: error encypt******\n");
                return UINT32_MAX;
            }
        }
        sc_set_mask_status(0, 2);
    }

get_ssid:
    if (!(sc_v2_mask_data & 8)) {
        cfg = CFG;
        uint32_t mode = sc_zero_ssid(cfg + SSID);
        if (mode != 0) {
            unsigned count, seq, end;
            uint8_t *out5 = data;
            uint8_t *out6 = data;

            ext_fill(data, 0, sizeof data);
            if (cfg[SSID_FIVE]) {
                count = blocks(cfg[SSID_LEN], 5);
                mode = 0;
            } else {
                count = blocks(cfg[SSID_LEN], 6);
            }
            if (DEBUG_ENABLED)
                LOG(3, "I (%d) %s: ssid seq_count: %d\n", count);

            cfg = CFG;
            seq = (uint8_t)(cfg[PWD_SEQS] + (cfg[ENC_TYPE] == 2 ? 6 : 2));
            end = (uint8_t)(seq + count);
            for (; seq < end; ++seq, out5 += 5, out6 += 6) {
                unsigned crc;

                clear_seq(seq_data);
                if (sc_decode_data(slot, (uint8_t)seq, seq_data, mode) == 0)
                    return UINT32_MAX;
                if (DEBUG_ENABLED)
                    print_records(slot, seq, true);

                if (CFG[SSID_FIVE]) {
                    ext_copy(out5, seq_data, 5);
                    crc = esp_crc8(seq_data, 5);
                    seq_data[6] = seq_data[5];
                } else {
                    ext_copy(out6, seq_data, 6);
                    crc = esp_crc8(seq_data, 6) & 63u;
                }

                uint8_t *records = seq_records(slot, seq);
                if (seq_data[6] != crc) {
                    records[46] >>= 1;
                    return UINT32_MAX;
                }
                mark_records(records);
                log_seq(seq, seq_data);
            }

            cfg = CFG;
            unsigned len = cfg[SSID_LEN];
            uint8_t *ssid = ext_copy(cfg + SSID, data, len);
            ssid[len] = 0;
        }

        sc_set_mask_status(0, 8);
        for (unsigned i = 0; ; ++i) {
            cfg = CFG;
            bool debug = DEBUG_ENABLED;
            if (i >= cfg[SSID_LEN]) {
                if (!debug)
                    goto finish_reception;
                ext_puts("\r");
                break;
            }
            uint8_t ch = cfg[SSID + i];
            cfg[SSID_XOR] ^= ch;
            if (debug)
                sc_printf("%d ", (int)cfg[SSID + i]);
        }
    }

    if (DEBUG_ENABLED)
        LOG(3, "I (%d) %s: ssid: %s, pwd: %s\n",
            (const char *)CFG + SSID, (const char *)CFG + PWD);

finish_reception:
    if (esp_wifi_set_promiscuous(false) != 0)
        LOG(1, "E (%d) %s: promiscuous close fail\n");
    ((timer_disarm_fn)g_osi_funcs_p[57])(restart_ht40_timer);
    ((timer_disarm_fn)g_osi_funcs_p[57])(restart_ht20_timer);
    sc_set_mask_status(255, 0);

    if (sc_zero_ssid(CFG + SSID) != 0) {
        LOG(1, "E (%d) %s: error, ssid is none\n");
        cfg = CFG;
        ext_fill(cfg + PWD, 0, 65);
        ext_fill(cfg + RVD, 0, 65);
        return UINT32_MAX;
    }

    if (((uint8_t *)&g_change_ap)[0] != 0) {
        uint8_t *ap = (uint8_t *)(uintptr_t)
            load_le32((const uint8_t *)pAPListHead + 88);

        while (ap != NULL) {
            unsigned expected = CFG[BSSID_CRC];
            if (esp_crc8(ap, 6) == expected) {
                cfg = CFG;
                if (ext_compare(ap + 51, cfg + SSID, cfg[SSID_LEN]) == 0)
                    break;
            }
            ap = (uint8_t *)(uintptr_t)load_le32(ap + 88);
        }

        cfg = CFG;
        if (ext_compare(ap, cfg + BSSID, 6) != 0) {
            ext_copy(cfg + BSSID, ap, 6);
            uint8_t channel = ap[84];
            if (channel != cfg[CHANNEL])
                esp_wifi_set_channel(channel, 0);
        }
        ((uint8_t *)&g_change_ap)[0] = 0;
    }

    ext_fill(work, 0, 116);
    cfg = CFG;
    ext_copy(work, cfg + SSID, cfg[SSID_LEN]);
    ext_copy(work + 32, cfg + PWD, cfg[PWD_LEN]);
    work[104] = 3;
    work[105] = work[106] = work[107] = 0;
    work[108] = (cfg[FLAGS] >> 3) & 3u;
    if (DEBUG_ENABLED || work[108] != 0)
        LOG(3, "I (%d) %s: ACK port: %d\n", 18266 + 10000 * work[108]);

    cfg = CFG;
    if (ext_compare(cfg + BSSID, zero_mac, 6) != 0) {
        work[96] = 1;
        ext_copy(work + 97, cfg + BSSID, 6);
    }
    ext_fill(work + 109, 255, 4);
    ((event_post_fn)g_osi_funcs_p[45])(SC_EVENT, 2, work, 116, UINT32_MAX);

    cfg = CFG;
    ext_fill(cfg + SSID, 0, 33);
    ext_fill(cfg + PWD, 0, 65);
    ext_fill(cfg + RVD, 0, 65);
    return 0;
}

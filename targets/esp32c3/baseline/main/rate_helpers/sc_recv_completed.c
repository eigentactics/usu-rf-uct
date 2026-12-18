/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *g_config_data;
extern uint8_t *g_wifi_nvs;
extern uint32_t g_change_ap;
extern uint8_t sc_v2_mask_ssid;
extern uint8_t zero_mac[6];
extern uint8_t SnifGlob[32];
extern void *SC_TAG;
extern void **g_osi_funcs_p;

extern uint32_t sc_decode_data_clone(uint32_t, uint32_t, uint8_t *, uint32_t)
    __asm__("sc_decode_data.part.0");
extern uint32_t esp_crc8(const uint8_t *, uint32_t);
extern uint32_t sc_zero_ssid(const uint8_t *);
extern uint8_t *sc_get_apinfo(const uint8_t *);
extern uint8_t *sc_cmp_bssid_crc(uint32_t);
extern uint32_t sc_get_encode_len(void);
extern void sc_dec_to_bin(uint32_t);
extern int sc_printf(const char *, ...);

/* Keep these as external calls even when their sizes are constant. */
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *call_memset(void *, int, size_t) __asm__("memset");
extern int call_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern size_t call_strlen(const char *) __asm__("strlen");
extern int call_puts(const char *) __asm__("puts");

enum {
    SEQ_STRIDE = 1248,
    SEQ_VALUE = 44,
    SEQ_STATE = 46,
    SEQ_HEADER_COUNT = 8,
    POSITION_STRIDE = 20,
    MAX_POSITION = 4,
    TOTAL_LEN = 2616,
    OPTIONS = 2618,
    PWD_LEN = 2619,
    PWD_PACKING = 2620,
    PADDED_LEN = 2621,
    SSID_LEN = 2623,
    SSID_PACKING = 2624,
    RVD_LEN = 2625,
    RVD_PACKING = 2626,
    BSSID_CRC = 2627,
    SSID = 2699,
    BSSID = 2798,
    METHOD = 2804,
    SSID_MISMATCH = 2805,
    AP_SSID = 51,
    SSID_SIZE = 33,
    NVS_BAND_MODE = 1480, /* wifi_nvs_cfg_init "band_mode" (wifi_band_mode_t; [1, 1] on the C3) */
    DEBUG_FLAG = 24,
    LOG_SLOT = 83,
    TIMESTAMP_SLOT = 85,
    COMPLETE_STATE = 101
};

typedef void (*sc_log_fn)(int, const char *, const char *, ...);
typedef uint32_t (*sc_timestamp_fn)(void);

#define CFG ((uint8_t *)g_config_data)
#define DEBUG_ENABLED (SnifGlob[DEBUG_FLAG] == 1)

/* The timestamp call precedes the loads of the format arguments. */
#define SC_LOG(level, format, ...)                                           \
    do {                                                                     \
        void **osi_ = g_osi_funcs_p;                                          \
        if (osi_ != NULL && osi_[LOG_SLOT] != NULL) {                         \
            sc_log_fn log_ = (sc_log_fn)osi_[LOG_SLOT];                       \
            const char *tag_ = SC_TAG;                                        \
            uint32_t time_ = ((sc_timestamp_fn)osi_[TIMESTAMP_SLOT])();        \
            log_((level), tag_, (format), (int)time_,                         \
                 (const char *)SC_TAG, __VA_ARGS__);                          \
        }                                                                    \
    } while (0)

#define MAC_BYTES(p)                                                         \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2],                      \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]
#define SEQ_BYTES(p) MAC_BYTES(p), (unsigned)(p)[6]

static const uint8_t empty_header[7] = {0};
static const char log_bssid[] =
    "I (%d) %s: bssid:%02x:%02x:%02x:%02x:%02x:%02x\n";
static const char log_crc[] =
    "I (%d) %s: [seq1]crc error, seq_tmp: 0x%x, seq_clc: 0x%x\n";
static const char log_bad_header[] =
    "I (%d) %s: error, data1:%x, %x, %x, %x, %x, %x, %x\n";
static const char log_ap[] =
    "I (%d) %s: ssid: %s, bssid:%02x:%02x:%02x:%02x:%02x:%02x\n";
static const char log_padded_len[] =
    "I (%d) %s: dec_pwd_len: %d\n";
static const char log_bad_method[] =
    "I (%d) %s: encryption method: %d is not supported\n";
static const char log_bad_lengths[] =
    "I (%d) %s: len error, ssid_len: %d, pwd_len: %d, rvd_len: %d \n";
static const char log_lengths[] =
    "I (%d) %s: pwd_len: %d, rvd_len: %d, ssid_len: %d\n";
static const char log_no_ap[] =
    "W (%d) %s: found none, invald AP, tmp_crc: %d\n";
static const char log_header[] =
    "I (%d) %s: seq[1]:%d, %d, %d, %d, %d, %d, %d\n";
static const char log_ssid_mismatch[] =
    "I (%d) %s: not match! ssid:%s != %d\n";
static const char log_ssid_range[] =
    "I (%d) %s: ssid start position: %d, end position: %d\n";
static const char log_encrypted_ssid[] =
    "I (%d) %s: encrypt pwd and rvd_data, get ssid: %s\n";
static const char log_expected_len[] =
    "I (%d) %s: expect len = %d, max position = %d\n";

static uint32_t read_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t read_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void age_header(uint32_t offset)
{
    uint8_t *p = CFG + offset + SEQ_STATE;

    for (unsigned i = 0; i < SEQ_HEADER_COUNT; ++i)
        p[4 * i] >>= 1;
}

uint32_t sc_recv_completed(uint32_t index)
{
    uint8_t header[7];
    uint8_t *cfg;
    const uint32_t offset = index * SEQ_STRIDE;

    call_memcpy(header, empty_header, sizeof header);
    cfg = CFG;

    if (cfg[TOTAL_LEN] == 0) {
        uint8_t *seq = cfg + offset;
        uint32_t bssid_crc = 0;
        uint32_t header_crc;
        int had_bssid;
        unsigned ssid_len, pwd_len, rvd_len, method;

        for (unsigned i = 0; i < SEQ_HEADER_COUNT; ++i) {
            if (seq[SEQ_STATE + 4 * i] == 0)
                return 0;
        }

        if (!sc_decode_data_clone(index, 1, header, 0))
            return 0;

        had_bssid = call_memcmp(CFG + BSSID, zero_mac, 6) != 0;
        if (had_bssid) {
            if (DEBUG_ENABLED)
                SC_LOG(3, log_bssid, MAC_BYTES(CFG + BSSID));
            bssid_crc = esp_crc8(CFG + BSSID, 6);
        }

        header_crc = esp_crc8(header, 5);
        if (header[5] != header_crc) {
            SC_LOG(3, log_crc, (unsigned)header[5], (unsigned)header_crc);
            age_header(offset);
            if (had_bssid && DEBUG_ENABLED)
                SC_LOG(3, log_bad_header, SEQ_BYTES(header));
            return 0;
        }

        if (!had_bssid) {
            unsigned wanted_crc = header[3];
            uint8_t *ap = sc_cmp_bssid_crc(wanted_crc);

            if (ap == NULL) {
                SC_LOG(2, log_no_ap, (int)wanted_crc);
                age_header(offset);
                return 0;
            }

            cfg = CFG;
            call_memcpy(cfg + SSID, ap + AP_SSID, SSID_SIZE);
            call_memcpy(cfg + BSSID, ap, 6);
            if (DEBUG_ENABLED)
                SC_LOG(3, log_ap, (const char *)(CFG + SSID), MAC_BYTES(ap));
        } else if (header[3] != bssid_crc) {
            unsigned wanted_crc = header[3];
            uint32_t mode;

            cfg = CFG;
            mode = read_le32(g_wifi_nvs + NVS_BAND_MODE); /* 3: WIFI_BAND_MODE_AUTO */
            if (mode == 1 || mode == 2) {
                if (sc_zero_ssid(cfg + SSID)) {
                    uint8_t *ap = sc_get_apinfo(cfg + BSSID);
                    if (ap != NULL)
                        call_memcpy(CFG + SSID, ap + AP_SSID, SSID_SIZE);
                }
            } else if (mode == 3) {
                call_memset(cfg + SSID, 0, SSID_SIZE);
                *(uint8_t *)&g_change_ap = 1;
                uint8_t *ap = sc_cmp_bssid_crc(wanted_crc);
                if (ap != NULL) {
                    call_memcpy(CFG + SSID, ap + AP_SSID, SSID_SIZE);
                    if (DEBUG_ENABLED) {
                        SC_LOG(3, log_ap, (const char *)(CFG + SSID),
                               MAC_BYTES(CFG + BSSID));
                    }
                }
            }
        }

        cfg = CFG;
        ssid_len = header[0] & 127u;
        cfg[SSID_PACKING] = header[0] >> 7;
        cfg[SSID_LEN] = (uint8_t)ssid_len;
        pwd_len = header[1] & 127u;
        cfg[PWD_PACKING] = header[1] >> 7;
        cfg[PWD_LEN] = (uint8_t)pwd_len;
        rvd_len = header[2] & 127u;
        cfg[RVD_PACKING] = header[2] >> 7;
        cfg[RVD_LEN] = (uint8_t)rvd_len;
        cfg[BSSID_CRC] = header[3];
        cfg[OPTIONS] = header[4];
        method = (header[4] >> 1) & 3u;
        cfg[METHOD] = (uint8_t)method;

        if (method == 3) {
            SC_LOG(3, log_bad_method, (int)CFG[METHOD]);
            return 0;
        }

        if (method != 0) {
            cfg[TOTAL_LEN] = (uint8_t)(ssid_len + pwd_len + rvd_len +
                                       (method == 2 ? 16u : 0u));
            cfg[PADDED_LEN] = (uint8_t)((pwd_len + rvd_len + 16u) & 496u);
            if (DEBUG_ENABLED)
                SC_LOG(3, log_padded_len, (int)CFG[PADDED_LEN]);
        }

        cfg = CFG;
        if ((uint8_t)(cfg[SSID_LEN] - 1) > 31 ||
            cfg[PWD_LEN] > 64 || cfg[RVD_LEN] > 64) {
            if (had_bssid) {
                SC_LOG(3, log_bad_lengths, (int)CFG[SSID_LEN],
                       (int)CFG[PWD_LEN], (int)CFG[RVD_LEN]);
                age_header(offset);
            }
            return 0;
        }

        if (DEBUG_ENABLED) {
            SC_LOG(3, log_lengths, (int)CFG[PWD_LEN],
                   (int)CFG[RVD_LEN], (int)CFG[SSID_LEN]);
        }

        seq = CFG + offset;
        for (unsigned i = 0; i < SEQ_HEADER_COUNT; ++i)
            seq[SEQ_STATE + 4 * i] = COMPLETE_STATE;

        if (DEBUG_ENABLED) {
            for (unsigned i = 0; i < SEQ_HEADER_COUNT; ++i) {
                uint32_t pos = offset + SEQ_VALUE + 4 * i;
                sc_printf("0x%3x 0b", (unsigned)read_le16(CFG + pos));
                sc_dec_to_bin(read_le16(CFG + pos));
                call_puts("\r");
            }
            SC_LOG(3, log_header, (int)header[0], (int)header[1],
                   (int)header[2], (int)header[3], (int)header[4],
                   (int)header[5], (int)header[6]);
        }
    }

    cfg = CFG;
    if (!sc_zero_ssid(cfg + SSID) &&
        cfg[SSID_MISMATCH] == 0 && sc_v2_mask_ssid == 0) {
        unsigned len = (uint8_t)call_strlen((const char *)(cfg + SSID));
        unsigned method = cfg[METHOD];
        unsigned start, span, end;

        if (len > 32)
            len = 32;

        if (method == 0 && cfg[SSID_LEN] != len) {
            SC_LOG(3, log_ssid_mismatch, (const char *)(CFG + SSID),
                   (int)CFG[SSID_LEN]);
            cfg = CFG;
            call_memset(cfg + SSID, 0, SSID_SIZE);
            cfg[SSID_MISMATCH] = 1;
        } else {
            unsigned width = cfg[SSID_PACKING] ? 5u : 6u;

            if (method == 0) {
                unsigned pwd = cfg[PWD_LEN];
                unsigned rvd = cfg[RVD_LEN];
                unsigned pwd_width = cfg[PWD_PACKING] ? 5u : 6u;
                unsigned rvd_width = cfg[RVD_PACKING] ? 5u : 6u;
                unsigned groups;

                if (pwd_width == 6 && rvd_width == 6) {
                    groups = (pwd + rvd + 5u) / 6u;
                } else {
                    groups = (pwd + pwd_width - 1u) / pwd_width +
                             (rvd + rvd_width - 1u) / rvd_width;
                }
                start = (uint8_t)(8u * groups);
            } else {
                start = (uint8_t)(8u * ((cfg[PADDED_LEN] + 4u) / 5u));
                if (method == 2)
                    start = (uint8_t)(start + 32u);
            }

            span = (uint8_t)(8u * ((uint8_t)(len + width - 1u) / width));
            if (method != 0 && width == 6 && DEBUG_ENABLED)
                SC_LOG(3, log_encrypted_ssid, (const char *)(CFG + SSID));

            end = start + 8u + span;
            if (DEBUG_ENABLED)
                SC_LOG(3, log_ssid_range, (int)(start + 8u), (int)end);

            uint8_t *seq = CFG + offset;
            for (unsigned i = start + 1u; i + 7u < end; ++i)
                seq[74u + 4u * i] = COMPLETE_STATE;
            sc_v2_mask_ssid = 1;
        }
    }

    uint32_t expected = sc_get_encode_len();
    cfg = CFG;
    uint32_t position_offset = index * POSITION_STRIDE + MAX_POSITION;
    if (cfg[position_offset] < expected)
        return 0;

    const uint8_t *seq = cfg + offset;
    for (uint32_t i = 0; i < expected; ++i) {
        if (seq[SEQ_STATE + 4 * i] == 0)
            return 0;
    }

    if (DEBUG_ENABLED)
        SC_LOG(3, log_expected_len, (int)expected, (int)CFG[position_offset]);
    return 1;
}

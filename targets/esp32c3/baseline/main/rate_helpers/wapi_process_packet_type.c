/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Use non-builtin names so fixed-size operations remain external calls. */
extern void *wapi_copy(void *, const void *, size_t) __asm__("memcpy");
extern void *wapi_fill(void *, int, size_t) __asm__("memset");
extern int wapi_compare(const void *, const void *, size_t) __asm__("memcmp");

extern int wapi_sm_check_header(uint8_t *, uint8_t *, uint8_t *, uint16_t);
extern int wapi_validate_pdu(uint8_t *, uint8_t *, uint32_t);
extern int wapi_unicast_1_3(uint8_t *, uint8_t *, uint32_t);
extern int wapi_check_addid(uint8_t *, uint8_t *, const char *);
extern int wapi_check_mic(uint8_t *, uint8_t *, uint32_t, uint8_t,
                          uint8_t *, const char *);
extern int check_uskid(uint8_t, const char *)
    __asm__("wapi_check_uskid.constprop.0.isra.0");
extern void make_mic(uint8_t *, uint8_t *, uint32_t, uint8_t *)
    __asm__("wapi_mk_mic.constprop.0.isra.0");
extern void wapi_sm_wpi_encrypt(uint8_t *, uint8_t *, uint32_t, uint8_t *, uint8_t *);
extern void key_derivation_hmac_sha256(const uint8_t *, uint32_t,
                                       const char *, uint32_t,
                                       uint8_t *, uint32_t);
extern void wapi_sm_set_header(uint8_t *, uint16_t, uint32_t);

typedef uint16_t state_u16 __attribute__((__may_alias__));
typedef uint32_t state_u32 __attribute__((__may_alias__));
typedef uint8_t *state_bytes __attribute__((__may_alias__));
typedef void **state_ops __attribute__((__may_alias__));

#define U16(offset) (*(state_u16 *)(sm + (offset)))
#define U32(offset) (*(state_u32 *)(sm + (offset)))
#define PTR(offset) (*(state_bytes *)(sm + (offset)))
#define OPS (*(state_ops *)sm)

typedef void (*free_fn)(void *);
typedef void *(*alloc_fn)(size_t);
typedef void (*address_fn)(uint8_t *, uint8_t *);
typedef void (*install_fn)(uint8_t *, unsigned, uint8_t *, uint32_t,
                           unsigned, uint8_t *, unsigned, uint8_t *, unsigned);
typedef int (*send_fn)(uint8_t *, uint8_t *, unsigned, uint8_t *, unsigned);

static uint16_t read_be16(const uint8_t *p)
{
    return (uint16_t)(((unsigned)p[0] << 8) | p[1]);
}

int wapi_process_packet_type(uint8_t *sm, uint8_t *packet, uint32_t length)
{
    static const char stage_33[] = "3/3";
    static const char stage_12[] = "1/2";
    static const char key_label[] =
        "multicast or station key expansion for station unicast and multicast and broadcast";
    static const char initial_pn[] = "6\\6\\6\\6\\6\\6\\6\\6\\";

    _Alignas(8) uint8_t scratch[88];
    uint8_t *address = scratch;
    uint8_t *pn = scratch + 8;
    uint8_t *work = scratch + 24;

    uint32_t n = read_be16(packet + 6);
    int result = wapi_sm_check_header(sm, packet, packet, (uint16_t)length);
    if (result == -1) {
        wifi_log(1, 4, 1, "WAPI: seems not WAI packet\n");
        return -1;
    }

    n = (uint16_t)(n - 12u);
    if (sm[427] &&
        (U16(368) != read_be16(packet + 8) || packet[10] == 0)) {
        ((free_fn)g_osi_funcs_p[44])(PTR(408));
        PTR(408) = NULL;
        U32(412) = 0;
        wapi_fill(sm + 416, 0, 12);
    }

    if (packet[11]) {
        if (PTR(408) == NULL) {
            wifi_log(1, 4, 2, "WAPI: fragmentation first fragment: %d\n", (int)n);
            uint8_t *buffer = ((alloc_fn)g_osi_funcs_p[90])(16384);
            PTR(408) = buffer;
            wapi_copy(buffer, packet + 12, n);
        } else {
            if (wapi_validate_pdu(sm, packet, n) < 0)
                return -1;
            wifi_log(1, 4, 2, "WAPI: fragmentation next fragment %d\n", (int)n);
            wapi_copy(PTR(408) + U32(412), packet + 12, n);
            n += U32(412);
        }
        U32(412) = n;
        wapi_copy(sm + 416, packet, 12);
        return 0;
    }

    uint8_t *body = packet + 12;
    if (sm[427]) {
        if (wapi_validate_pdu(sm, packet, n) < 0)
            return -1;
        wifi_log(1, 4, 2, "WAPI: fragmentation last fragment %d\n", (int)n);
        wapi_copy(PTR(408) + U32(412), body, n);
        n = (uint16_t)(U32(412) + n);
        body = PTR(408);
        wapi_fill(sm + 416, 0, 12);
        U32(412) = 0;
    }

    unsigned subtype = packet[3];
    switch (subtype) {
    case 1:
    case 5:
    case 9:
    case 12:
        break;

    case 2:
        wifi_log(1, 4, 2, "WAPI: receive ignore frame stype %u", 2u);
        goto reject;

    case 8:
        result = wapi_unicast_1_3(sm, body, n);
        break;

    case 10: {
        wapi_copy(pn, initial_pn, 16);

        uint32_t state = U32(4);
        if (state != 6) {
            wifi_log(1, 4, 1, "WAPI: 3/3: Incorrect state: %d.\n", (int)state);
            goto reject;
        }

        uint32_t mic_offset = U32(300) + 62u;
        if (n != mic_offset + 20u) {
            wifi_log(1, 4, 1, "WAPI: 3/3: Invalid length.\n");
            goto reject;
        }

        if (wapi_compare(body + 1, sm + 320, 16) != 0) {
            wifi_log(1, 4, 1, "WAPI: %s: Base Key ID generated and reported by AP differs.", stage_33);
            goto reject;
        }
        if (check_uskid(body[17], stage_33) != 0)
            goto reject;
        if (wapi_check_addid(sm, body + 18, stage_33) != 0)
            goto reject;

        if (wapi_compare(sm + 224, body + 30, 32) != 0) {
            wifi_log(1, 4, 1, "WAPI: %s: Invalid ASUE challenge [%s]-(%d), schlg [%s]-(%d).", stage_33, sm + 224, 32, body + 30, 32);
            goto reject;
        }

        uint8_t *saved_ie = PTR(296);
        uint32_t ie_len = U32(300);
        if (wapi_compare(saved_ie, body + 62, ie_len) != 0) {
            wifi_log(1, 4, 1, "WAPI: %s: Invalid IE %s(%d) ie %s(%d).", stage_33, saved_ie, (int)ie_len,
                     body + 62, (int)ie_len);
            goto reject;
        }

        result = wapi_check_mic(sm, body, mic_offset, body[17],
                                body + mic_offset, stage_33);
        if (result != 0)
            goto reject;

        ((address_fn)OPS[2])(sm, address);
        uint32_t key_offset = 96u * U32(216);
        wapi_copy(work, sm + key_offset + 12u, 16);
        wapi_copy(work + 16, sm + key_offset + 28u, 16);
        for (unsigned i = 0; i < 8; ++i) {
            uint8_t t = work[i];
            work[i] = work[15 - i];
            work[15 - i] = t;
            t = work[16 + i];
            work[16 + i] = work[31 - i];
            work[31 - i] = t;
        }

        ((install_fn)OPS[1])(sm, U32(372) == 1024u ? 4u : 0u,
                             address, U32(384), 1, pn, 16, work, 32);
        U32(4) = 0;
        U32(384) = 0;
        break;
    }

    case 11: {
        uint32_t state = U32(4);
        if (state != 0) {
            wifi_log(1, 4, 1, "WAPI: 1/2: Incorrect state: %d.\n", (int)state);
            goto reject;
        }
        if (n != 84) {
            wifi_log(1, 4, 1, "WAPI: 1/2: Invalid length.\n");
            goto reject;
        }

        if (body[0] & 0x10u) {
            sm[389] = 1;
            wifi_log(1, 4, 2, "WAPI: 1/2 USK Rekey process.\n");
        }
        if (body[0] & 0x20u) {
            wifi_log(1, 4, 1, "WAPI: 1/2: STAKey is not supported.\n");
            goto reject;
        }

        if (check_uskid(body[1], stage_12) != 0)
            goto reject;
        if (check_uskid(body[2], stage_12) != 0)
            goto reject;
        if (wapi_check_mic(sm, body, 64, body[2], body + 64, stage_12) != 0)
            goto reject;

        wapi_copy(sm + 390, body + 31, 16);
        if (body[47] != 16)
            goto reject;

        uint32_t key_offset = 96u * body[2];
        wapi_copy(pn, body + 48, 16);
        wapi_copy(work, body + 31, 16);
        wifi_log(1, 4, 2, "WAPI-Fk annoying mskid(%d)!", (int)body[1]);
        U32(220) = body[1];
        wapi_sm_wpi_encrypt(work, pn, 16, sm + key_offset + 60u, pn);
        key_derivation_hmac_sha256(pn, 16, key_label, 82, sm + 336, 32);

        uint16_t seq = (uint16_t)(U16(370) + 1u);
        U16(370) = seq;
        wapi_sm_set_header(work, seq, 12);
        work[6] = 0;
        work[7] = 63;
        wapi_copy(work + 12, body, 15);
        wapi_copy(work + 27, body + 31, 16);
        make_mic(sm + 96u * U32(216) + 44u, work + 12, 31, work + 43);

        ((address_fn)OPS[2])(sm, address);
        if (sm[389]) {
            sm[389] = 0;
            ++work[42];
            ++sm[405];
        }

        result = ((send_fn)OPS[3])(sm, address, 0x88b4, work, 63) != 0
                     ? -1 : 0;
        break;
    }

    default:
        wifi_log(1, 4, 2, "WAPI: receive unknown frame stype %u", subtype);
        break;
    }

    goto release;

reject:
    result = -1;

release: {
        uint8_t *buffer = PTR(408);
        if (buffer != NULL) {
            ((free_fn)g_osi_funcs_p[44])(buffer);
            PTR(408) = NULL;
        }
        return result;
    }
}

#undef OPS
#undef PTR
#undef U32
#undef U16

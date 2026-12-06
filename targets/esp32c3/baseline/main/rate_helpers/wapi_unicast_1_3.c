/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int key_derivation_hmac_sha256(const uint8_t *, size_t,
                                      const uint8_t *, size_t,
                                      uint8_t *, size_t);
extern int wapi_check_addid(uint8_t *, const uint8_t *, const char *);
extern void wapi_sm_asue_challenge(uint8_t *, size_t);
extern void wapi_sm_set_header(uint8_t *, uint16_t, uint8_t);

extern int check_uskid(uint8_t, const char *)
    __asm__("wapi_check_uskid.constprop.0.isra.0");
extern void make_mic(const uint8_t *, const uint8_t *, size_t, uint8_t *)
    __asm__("wapi_mk_mic.constprop.0.isra.0");

/* Use non-builtin C names to retain the original external calls. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");
extern void *set_bytes(void *, int, size_t) __asm__("memset");
extern int compare_bytes(const void *, const void *, size_t) __asm__("memcmp");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef void (*get_address_fn)(uint8_t *, uint8_t *);
typedef int (*send_frame_fn)(uint8_t *, const uint8_t *, unsigned,
                             const uint8_t *, size_t);

static inline uint32_t load32(const void *p)
{
    return *(const alias_u32 *)p;
}

static inline void store32(void *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static inline void get_address(uint8_t *sm, uint8_t *address)
{
    const uint8_t *ops = (const uint8_t *)(uintptr_t)load32(sm);
    get_address_fn fn = (get_address_fn)(uintptr_t)load32(ops + 8);
    fn(sm, address);
}

int wapi_unicast_1_3(uint8_t *sm, uint8_t *packet, uint32_t length)
{
    static const char labels[] =
        "1/3\0"
        "pairwise key expansion for unicast and additional keys and nonce";
    struct {
        uint32_t reserved;
        uint8_t destination[8];
        uint8_t derivation_input[140];
        uint8_t frame[150];
    } scratch;

    uint32_t state = load32(sm + 4);
    if (state > 6u || ((0x6du >> state) & 1u) == 0u) {
        wifi_log(1, 4, 1, "WAPI: 1/3: Incorrect state: %d.\n", state);
        return -1;
    }
    if (length != 62u) {
        wifi_log(1, 4, 1, "WAPI: 1/3: Invalid length.\n");
        return -1;
    }

    uint8_t *base_key = sm + 304;
    uint8_t *base_key_id = sm + 320;
    if (((load32(sm + 380) - 0x1000u) & 0xffffefffu) == 0u) {
        get_address(sm, scratch.frame);
        copy_bytes(scratch.frame + 6, sm + 204, 6);
        key_derivation_hmac_sha256(base_key, 16, scratch.frame, 12,
                                   base_key_id, 16);
    }

    if (compare_bytes(packet + 1, base_key_id, 16) != 0) {
        wifi_log(1, 4, 1, "WAPI: %s: Base Key ID generated and reported by AP differs.", labels);
        return -1;
    }
    if (check_uskid(packet[17], labels) != 0)
        return -2;

    const uint8_t *addid = packet + 18;
    if (wapi_check_addid(sm, addid, labels) != 0)
        return -3;

    state = load32(sm + 4);
    if (state != 0u && state != 6u && (packet[0] & 0x10u) != 0u) {
        wifi_log(1, 4, 1, "WAPI: 1/3: Rekeying when not IDLE. State=%d.\n", state);
        return -4;
    }

    uint8_t *asue_challenge = sm + 224;
    uint8_t *ae_challenge = sm + 256;
    wapi_sm_asue_challenge(asue_challenge, 32);
    copy_bytes(ae_challenge, packet + 30, 32);

    uint32_t key_id = packet[17];
    store32(sm + 384, key_id & 1u);
    store32(sm + 216, key_id);

    copy_bytes(scratch.derivation_input, addid, 12);
    copy_bytes(scratch.derivation_input + 12, ae_challenge, 32);
    copy_bytes(scratch.derivation_input + 44, asue_challenge, 32);
    copy_bytes(scratch.derivation_input + 76, labels + 4, 64);
    key_derivation_hmac_sha256(base_key, 16, scratch.derivation_input, 140,
                               sm + (12u + 96u * key_id), 96);

    store32(sm + 4, 6);
    set_bytes(scratch.frame, 0, 150);

    alias_u16 *sequence = (alias_u16 *)(sm + 370);
    uint16_t next_sequence = (uint16_t)(*sequence + 1u);
    *sequence = next_sequence;
    wapi_sm_set_header(scratch.frame, next_sequence, 9);
    *(alias_u16 *)(scratch.frame + 6) = 0x9600u;

    copy_bytes(scratch.frame + 12, packet, 30);
    copy_bytes(scratch.frame + 42, asue_challenge, 32);
    copy_bytes(scratch.frame + 74, ae_challenge, 32);
    size_t extra_length = load32(sm + 292);
    const void *extra = (const void *)(uintptr_t)load32(sm + 288);
    copy_bytes(scratch.frame + 106, extra, extra_length);

    uint32_t mic_key_offset = 44u + 96u * load32(sm + 216);
    make_mic(sm + mic_key_offset, scratch.frame + 12, 118,
             scratch.frame + 130);

    get_address(sm, scratch.destination);
    const uint8_t *ops = (const uint8_t *)(uintptr_t)load32(sm);
    send_frame_fn send_frame = (send_frame_fn)(uintptr_t)load32(ops + 12);
    if (send_frame(sm, scratch.destination, 0x88b4u, scratch.frame, 150) != 0) {
        wifi_log(1, 4, 1, "wapi snd 2_3 pkts fail.\n");
        return -1;
    }
    return 0;
}

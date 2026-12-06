/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Software-key state shared by the ordinary 802.11 cipher wrappers.  The
 * layout is pinned by the CCMP/TKIP/WEP encap and decap bodies and by the
 * retail 24-byte cipher descriptors in ieee80211_crypto_cipher_data.c.
 */
#ifndef NET80211_CRYPTO_H
#define NET80211_CRYPTO_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct net80211_ebuf;
struct net80211_key;

typedef int (*net80211_cipher_encap_fn)(struct net80211_key *,
                                        struct net80211_ebuf *, uint8_t);
typedef int (*net80211_cipher_decap_fn)(struct net80211_key *,
                                        struct net80211_ebuf *, uint32_t);

struct net80211_pn {
    uint32_t lo;
    uint32_t hi;
};

/* Eight-byte CCMP header following the 802.11 header. */
struct net80211_ccmp_header {
    uint8_t pn0;
    uint8_t pn1;
    uint8_t reserved;
    uint8_t key_id;
    uint8_t pn2;
    uint8_t pn3;
    uint8_t pn4;
    uint8_t pn5;
};

#define IEEE80211_KEYID_EXT_IV      0x20u
#define IEEE80211_KEYID_INDEX_SHIFT 6u

struct net80211_cipher {
    uint32_t id;
    uint32_t header_len;
    uint32_t trailer_len;
    uint32_t reserved_0c;
    net80211_cipher_encap_fn encap;
    net80211_cipher_decap_fn decap;
};

struct net80211_key {
    uint8_t reserved_00[8];
    struct net80211_pn replay[18];  /* +0x08: receive PN, indexed by TID */
    struct net80211_pn tx_pn;      /* +0x98: transmit IV/PN counter */
    const struct net80211_cipher *cipher; /* +0xa0 */
    uint8_t reserved_a4[4];
    uint8_t key_data[];            /* +0xa8: software cipher key bytes */
};

/*
 * wpa_crypto_funcs_t (ESP-IDF v6.1.1 esp_wifi_crypto_types.h): the
 * wifi_init_config_t crypto callbacks, which wpa_crypto_funcs_init() copies
 * into the library's global wpa_crypto_funcs.
 */
struct net80211_wpa_crypto_funcs {
    uint32_t size;
    uint32_t version;
    int (*hmac_sha256_vector)(const unsigned char *key, int key_len, int num_elem,
                              const unsigned char *addr[], const int *len,
                              unsigned char *mac);
    int (*pbkdf2_sha1)(const char *passphrase, const char *ssid, unsigned int ssid_len,
                       int iterations, unsigned char *buf, unsigned int buflen);
    int (*aes_128_encrypt)(const unsigned char *key, const unsigned char *iv,
                           unsigned char *data, int data_len);
    int (*aes_128_decrypt)(const unsigned char *key, const unsigned char *iv,
                           unsigned char *data, int data_len);
    int (*omac1_aes_128)(const uint8_t *key, const uint8_t *data, size_t data_len,
                         uint8_t *mic);
    uint8_t *(*ccmp_decrypt)(const uint8_t *tk, const uint8_t *ieee80211_hdr,
                             const uint8_t *data, size_t data_len,
                             size_t *decrypted_len, bool espnow_pkt);
    uint8_t *(*ccmp_encrypt)(const uint8_t *tk, uint8_t *frame, size_t len, size_t hdrlen,
                             uint8_t *pn, int keyid, size_t *encrypted_len);
    int (*aes_gmac)(const uint8_t *key, size_t keylen, const uint8_t *iv, size_t iv_len,
                    const uint8_t *aad, size_t aad_len, uint8_t *mic);
    int (*sha256_vector)(size_t num_elem, const uint8_t *addr[], const size_t *len,
                         uint8_t *buf);
    int (*aes_wrap)(const unsigned char *kek, size_t kek_len, int n,
                    const unsigned char *plain, unsigned char *cipher);
    int (*aes_unwrap)(const unsigned char *kek, size_t kek_len, int n,
                      const unsigned char *cipher, unsigned char *plain);
};

extern struct net80211_wpa_crypto_funcs wpa_crypto_funcs;

/*
 * Integrity group key returned by ieee80211w_get_igtk_from_keyidx(). The
 * BIP paths keep the IPN at +2 ("BIP replay detected" compares it with the
 * MMIE's) and pass +8 to the CMAC/GMAC callbacks as the key.
 */
struct net80211_igtk {
    uint8_t reserved_00[2];
    uint8_t ipn[6];          /* +0x2: packet number, as copied to and from the MMIE */
    uint8_t key[];           /* +0x8: 16 bytes, or 32 for BIP-GMAC-256 */
};

struct __attribute__((packed)) net80211_cmac_mmie {
    uint8_t id;
    uint8_t len;
    uint16_t key_id;
    uint8_t ipn[6];
    uint8_t mic[8];
};

struct __attribute__((packed)) net80211_gmac_mmie {
    uint8_t id;
    uint8_t len;
    uint16_t key_id;
    uint8_t ipn[6];
    uint8_t mic[16];
};

/* Management MIC element (IEEE 802.11 element 76) after the frame body. */
#define IEEE80211_ELEMID_MMIE      76u
#define IEEE80211_MMIE_IPN_OFF     4u   /* after ID, length and the 2-byte key ID */
#define IEEE80211_MMIE_MIC_OFF     10u
#define IEEE80211_MMIE_IPN_LEN     6u
#define IEEE80211_IGTK_KEYID_MIN   4u
#define IEEE80211_IGTK_KEYID_MAX   5u

/*
 * Group management cipher codes the BIP paths receive (and that
 * g_ic.sta_security.mgmt_group_cipher holds): 9 selects AES-128-CMAC with an
 * 8-byte MIC (the omac1_aes_128 callback); every other code selects
 * BIP-GMAC with a 16-byte MIC, and 14 the 32-byte GMAC-256 key.
 */
#define NET80211_BIP_CIPHER_CMAC_128 9u
#define NET80211_BIP_CIPHER_GMAC_256 14u

/* AAD of a protected management frame: FC (masked) plus the three addresses. */
#define IEEE80211_BIP_AAD_LEN      20u
#define IEEE80211_BIP_AAD_FC1_MASK 0xc7u /* clear Retry, Power Management and More Data */

_Static_assert(sizeof(struct net80211_pn) == 8, "packet number size");
_Static_assert(offsetof(struct net80211_ccmp_header, key_id) == 3,
               "CCMP key ID octet");
_Static_assert(offsetof(struct net80211_ccmp_header, pn2) == 4,
               "CCMP PN2");
_Static_assert(sizeof(struct net80211_ccmp_header) == 8,
               "CCMP header size");
_Static_assert(offsetof(struct net80211_key, replay) == 0x08, "key replay PN");
_Static_assert(offsetof(struct net80211_key, tx_pn) == 0x98, "key transmit PN");
_Static_assert(offsetof(struct net80211_key, cipher) == 0xa0, "key cipher");
_Static_assert(offsetof(struct net80211_key, key_data) == 0xa8, "key bytes");
_Static_assert(offsetof(struct net80211_cipher, header_len) == 0x04,
               "cipher header length");
_Static_assert(offsetof(struct net80211_cipher, trailer_len) == 0x08,
               "cipher trailer length");
_Static_assert(offsetof(struct net80211_cipher, encap) == 0x10,
               "cipher encap callback");
_Static_assert(offsetof(struct net80211_cipher, decap) == 0x14,
               "cipher decap callback");
_Static_assert(sizeof(struct net80211_cipher) == 24, "cipher descriptor size");
_Static_assert(offsetof(struct net80211_wpa_crypto_funcs, omac1_aes_128) == 24, "omac1_aes_128 slot");
_Static_assert(offsetof(struct net80211_wpa_crypto_funcs, ccmp_decrypt) == 28, "ccmp_decrypt slot");
_Static_assert(offsetof(struct net80211_wpa_crypto_funcs, ccmp_encrypt) == 32, "ccmp_encrypt slot");
_Static_assert(offsetof(struct net80211_wpa_crypto_funcs, aes_gmac) == 36, "aes_gmac slot");
_Static_assert(sizeof(struct net80211_wpa_crypto_funcs) == 52, "wpa_crypto_funcs_t size");
_Static_assert(offsetof(struct net80211_igtk, ipn) == 2, "igtk ipn");
_Static_assert(offsetof(struct net80211_igtk, key) == 8, "igtk key");
_Static_assert(offsetof(struct net80211_cmac_mmie, key_id) == 2,
               "CMAC MMIE key ID");
_Static_assert(offsetof(struct net80211_cmac_mmie, ipn) ==
                   IEEE80211_MMIE_IPN_OFF,
               "CMAC MMIE IPN");
_Static_assert(offsetof(struct net80211_cmac_mmie, mic) ==
                   IEEE80211_MMIE_MIC_OFF,
               "CMAC MMIE MIC");
_Static_assert(sizeof(struct net80211_cmac_mmie) == 18,
               "CMAC MMIE size");
_Static_assert(offsetof(struct net80211_gmac_mmie, mic) ==
                   IEEE80211_MMIE_MIC_OFF,
               "GMAC MMIE MIC");
_Static_assert(sizeof(struct net80211_gmac_mmie) == 26,
               "GMAC MMIE size");

#endif

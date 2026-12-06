/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

typedef uint32_t (*random_word_fn)(void);

struct osi_funcs_layout {
    unsigned char reserved[136];
    random_word_fn random_word;
};

extern const volatile struct osi_funcs_layout *volatile r_osi_funcs_p;

_Static_assert(sizeof(uintptr_t) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct osi_funcs_layout, random_word) == 136,
               "incorrect random-word callback offset");

/* AES request allocated by r_aes_alloc(56, ...) in r_rw_crypto_aes_encrypt.part.0. */
struct aes_rand_request {
    unsigned char header[24];
    unsigned char key[16];   /* RV32 offset 24 */
    unsigned char value[16]; /* RV32 offset 40 */
};

_Static_assert(offsetof(struct aes_rand_request, key) == 24, "key offset");
_Static_assert(offsetof(struct aes_rand_request, value) == 40, "value offset");
_Static_assert(sizeof(struct aes_rand_request) == 56, "request size");

extern struct aes_rand_request *r_aes_alloc(uint32_t size, uint32_t mode,
                                            uintptr_t callback, uintptr_t param);
extern uintptr_t r_aes_start(struct aes_rand_request *request,
                             const unsigned char *key, const unsigned char *value);

/*
 * The retail body ends in a call to the local cold tail
 * r_rw_crypto_aes_encrypt.part.0, which the archive rewrite removes; its
 * work (allocate, copy key and value, start) is done here.
 */
uintptr_t r_rw_crypto_aes_rand(uintptr_t callback, uintptr_t param)
{
    _Alignas(16) uint32_t words[8];

    for (unsigned int i = 0; i < 8; ++i) {
        random_word_fn next = r_osi_funcs_p->random_word;
        words[i] = next();
    }

    struct aes_rand_request *request = r_aes_alloc(sizeof *request, 0, callback, param);
    memcpy(request->key, &words[0], sizeof request->key);
    memcpy(request->value, &words[4], sizeof request->value);
    return r_aes_start(request, request->key, request->value);
}

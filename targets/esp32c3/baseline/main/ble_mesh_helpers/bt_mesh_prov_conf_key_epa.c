/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_hmac_span {
    const uint8_t *data;
    size_t len;
};

extern int bt_mesh_ext_hmac_sha_256(const uint8_t *key,
                                  const struct bt_mesh_hmac_span *spans,
                                  size_t span_count,
                                  uint8_t *out);

/* Keep both copies as external memcpy calls. */
extern void *mesh_external_memcpy(void *dst, const void *src, size_t len)
    __asm__("memcpy");

int bt_mesh_prov_conf_key_epa(const uint8_t *dhkey,
                             const uint8_t *auth,
                             const uint8_t *conf_salt,
                             uint8_t *conf_key)
{
    static const uint8_t label[] = "prck256";
    uint8_t material[64];
    struct bt_mesh_hmac_span span;
    int ret;

    mesh_external_memcpy(material, dhkey, 32);
    mesh_external_memcpy(material + 32, auth, 32);

    span.data = material;
    span.len = sizeof material;
    ret = bt_mesh_ext_hmac_sha_256(conf_salt, &span, 1, conf_key);
    if (ret < 0) {
        return ret;
    }

    span.data = label;
    span.len = sizeof label - 1;
    return bt_mesh_ext_hmac_sha_256(conf_key, &span, 1, conf_key);
}

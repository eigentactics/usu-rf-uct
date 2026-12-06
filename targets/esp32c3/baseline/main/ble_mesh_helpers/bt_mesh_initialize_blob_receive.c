/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

/*
 * The listing does not contain the bytes of the four log formats or the
 * implementation of receive_blob_timeout. When linking this replacement,
 * expose the original callback and provide these four arrays with the
 * exact NUL-terminated contents of the corresponding original constants.
 * The original object-local .LC labels are not cross-object symbols.
 */

extern void receive_blob_timeout(void *);
extern void *bt_mesh_ext_model_get_user_data(void *, unsigned int);
extern int bt_mesh_timer_alloc(void *, void (*)(void *));
extern void bt_mesh_lib_log_error(const char *, ...);

/* Use a separate C identifier so the compiler retains the memset calls. */
extern void *blob_receive_memset(void *, int, size_t) __asm__("memset");

typedef void *model_word_t __attribute__((__may_alias__));
typedef uint16_t halfword_t __attribute__((__may_alias__));

int bt_mesh_initialize_blob_receive(const void *arg)
{
    const volatile unsigned char *in = arg;
    volatile unsigned char *state;
    void *model;
    void *user_data;
    unsigned int mode;
    unsigned int phase;
    int rc;
    unsigned char b4, b5, b6, b7, b8, b9, b10, b11, flags;
    uint16_t value;

    if (in == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    model = *(const volatile model_word_t *)in;
    if (model == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    mode = in[14];
    if ((mode ^ 128u) < 127u || mode == 1u) {
        bt_mesh_lib_log_error("Invalid Transfer TTL 0x%02x", mode);
        return -22;
    }

    user_data = bt_mesh_ext_model_get_user_data(model, mode);
    if (user_data == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Server state provided");
        return -22;
    }

    state = user_data;
    phase = state[54];
    if (phase != 0u && phase != 4u && phase != 5u) {
        bt_mesh_lib_log_error("Invalid Transfer Phase 0x%02x", phase);
        return -22;
    }

    rc = bt_mesh_timer_alloc((unsigned char *)user_data + 104,
                             receive_blob_timeout);
    if (rc != 0) {
        bt_mesh_lib_log_error("Failed to create timer");
        return rc;
    }

    blob_receive_memset((unsigned char *)user_data + 4, 0, 24);
    blob_receive_memset((unsigned char *)user_data + 28, 0, 20);

    /* Keep the load/store order even if the two objects overlap. */
    b7 = in[7];
    b8 = in[8];
    b9 = in[9];
    b10 = in[10];
    b4 = in[4];
    b5 = in[5];
    b6 = in[6];

    state[59] = b8;
    state[61] = b10;
    state[55] = b4;
    state[56] = b5;
    state[57] = b6;
    state[58] = b7;
    state[60] = b9;

    b11 = in[11];
    flags = state[53];
    state[62] = b11;
    value = *(const volatile halfword_t *)(in + 12);
    *(volatile halfword_t *)(state + 80) = value;
    mode = in[14];

    state[54] = 1;
    state[98] = 1;
    state[52] = (unsigned char)mode;
    state[53] = (unsigned char)(flags & 0xfcu);
    *(volatile halfword_t *)(state + 28) = UINT16_MAX;
    *(volatile halfword_t *)(state + 36) = UINT16_MAX;

    return rc;
}

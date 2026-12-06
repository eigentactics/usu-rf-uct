/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct ble_log_channel {
    uint8_t reserved_0[8];
    uint32_t volatile buffer_size;
    uint8_t reserved_12[8];
    void *volatile buffer;
    uint8_t volatile flags;
    uint8_t reserved_25[3];
};

struct ble_log_env {
    uint8_t volatile state;
    uint8_t reserved_1[3];
    uint32_t volatile status;
    void *volatile scratch;
    struct ble_log_channel *volatile *volatile channels;
};

struct ble_log_osi_table {
    uint8_t reserved_0[116];
    void *(*allocate)(size_t);
};

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4, "RV32 ILP32 required");
_Static_assert(sizeof(struct ble_log_env) == 16, "environment size");
_Static_assert(offsetof(struct ble_log_env, status) == 4, "status offset");
_Static_assert(offsetof(struct ble_log_env, scratch) == 8, "scratch offset");
_Static_assert(offsetof(struct ble_log_env, channels) == 12, "channels offset");
_Static_assert(sizeof(struct ble_log_channel) == 28, "channel size");
_Static_assert(offsetof(struct ble_log_channel, buffer_size) == 8, "size offset");
_Static_assert(offsetof(struct ble_log_channel, buffer) == 20, "buffer offset");
_Static_assert(offsetof(struct ble_log_channel, flags) == 24, "flags offset");
_Static_assert(offsetof(struct ble_log_osi_table, allocate) == 116, "allocator offset");

extern struct ble_log_env *volatile ble_log_async_env;
extern const struct ble_log_osi_table *volatile r_osi_funcs_p;
extern void r_ble_log_async_env_deinit(void);

/* Use a distinct C identifier so the compiler retains the external call. */
extern void *ble_log_memset(void *, int, size_t) __asm__("memset");

int r_ble_log_async_env_init(uint32_t enabled, const uint32_t *sizes)
{
    struct ble_log_env *env = r_osi_funcs_p->allocate(16);
    ble_log_async_env = env;
    if (env == NULL)
        goto fail;
    ble_log_memset(env, 0, 16);

    const struct ble_log_osi_table *osi = r_osi_funcs_p;
    struct ble_log_env *before = ble_log_async_env;
    void *p = osi->allocate(300);
    env = ble_log_async_env;
    before->scratch = p;
    p = env->scratch;
    if (p == NULL)
        goto fail;
    ble_log_memset(p, 0, 300);

    osi = r_osi_funcs_p;
    before = ble_log_async_env;
    p = osi->allocate(12);
    env = ble_log_async_env;
    before->channels = p;
    p = (void *)env->channels;
    if (p == NULL)
        goto fail;
    ble_log_memset(p, 0, 12);

    env = ble_log_async_env;
    env->status = 0;
    env->state = 0;

    for (unsigned i = 0; i < 3; ++i, enabled >>= 1) {
        struct ble_log_channel *volatile *slots = ble_log_async_env->channels;
        struct ble_log_channel *channel = r_osi_funcs_p->allocate(28);
        env = ble_log_async_env;
        slots[i] = channel;
        channel = env->channels[i];
        if (channel == NULL)
            goto fail;
        ble_log_memset(channel, 0, 28);

        channel = ble_log_async_env->channels[i];
        uint8_t flags = channel->flags;
        if (enabled & 1u) {
            channel->flags = (uint8_t)(flags | 3u);
            channel->buffer_size = sizes[i];
        } else {
            channel->buffer_size = 0;
            channel->flags = (uint8_t)(flags & ~3u);
        }
    }

    for (unsigned i = 0; i < 3; ++i) {
        struct ble_log_channel *channel = ble_log_async_env->channels[i];
        uint8_t flags = channel->flags;
        if (flags & 2u) {
            osi = r_osi_funcs_p;
            uint32_t size = channel->buffer_size;
            p = osi->allocate(size);
            env = ble_log_async_env;
            channel->buffer = p;
            p = env->channels[i]->buffer;
            if (p == NULL)
                goto fail;
            ble_log_memset(p, 0, size);
        } else {
            channel->buffer_size = 0;
            channel->buffer = NULL;
            channel->flags = (uint8_t)(flags & ~3u);
        }
    }

    return 0;

fail:
    r_ble_log_async_env_deinit();
    return -1;
}

/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_is_nwk_inited(void);
extern uint32_t esp_mesh_is_nwk_running(void *);
extern uint32_t mesh_switch_channel(void *request);
extern uint32_t mesh_set_io_process(void *message);

typedef uint32_t (*osi_timestamp_fn)(uint32_t);
typedef void (*osi_log_fn)(unsigned, const char *, const char *, ...);
typedef void (*osi_hook_fn)(uint32_t);

static const char mesh_tag[] = "mesh";
static const char invalid_channel[] =
    "I (%d) %s: invalid channel:%d\n";
static const char invalid_csa_count[] =
    "I (%d) %s: invalid csa_count:%d\n";

struct channel_request {
    uint32_t first;
    uint8_t channel;
    uint8_t csa_count;
    /* Two trailing padding bytes, not initialized by the original. */
};

struct channel_operation {
    struct channel_request request;
    uint32_t message[5];
};

_Static_assert(sizeof(struct channel_request) == 8, "request layout");

static uint32_t reject_channel_request(const char *format, int32_t value)
{
    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            osi_log_fn log = (osi_log_fn)osi[332 / 4];
            if (log != 0) {
                osi_timestamp_fn timestamp = (osi_timestamp_fn)osi[340 / 4];
                uint32_t time = timestamp(0x4008u);
                log(3u, mesh_tag, format, (int32_t)time, mesh_tag, value);
            }
        }
    }
    return 0x4008u;
}

static __attribute__((used, noinline))
uint32_t switch_channel_impl(uint32_t first, uint32_t channel,
                             uint32_t csa_count)
{
    if (*(const unsigned char *)&g_mesh_is_root == 0)
        return 0x4006u;

    if (channel - 1u > 13u)
        return reject_channel_request(invalid_channel, (int32_t)channel);

    if ((csa_count & UINT32_C(0x80000000)) != 0)
        return reject_channel_request(invalid_csa_count, (int32_t)csa_count);

    struct channel_operation op;
    for (unsigned i = 0; i < 5; ++i)
        op.message[i] = 0;

    op.request.first = first;
    op.request.channel = (uint8_t)channel;
    op.request.csa_count = csa_count != 0 ? (uint8_t)csa_count : 15u;

    uint32_t inited = esp_mesh_is_nwk_inited();
    if (inited != 0) {
        void *task = ((void *(*)(uint32_t))g_osi_funcs_p[164 / 4])(inited);
        if (esp_mesh_is_nwk_running(task) == 0) {
            op.message[0] = 10;
            __builtin_memcpy(&op.message[1], &op.request, sizeof op.request);
            return mesh_set_io_process(op.message);
        }
    }

    return mesh_switch_channel(&op.request);
}

/*
 * The supplied declaration names only a0 and a1, but the binary also
 * consumes incoming a2. Tail-transfer before a C prologue can reuse it.
 */
__attribute__((naked))
uint32_t esp_mesh_switch_channel(uint32_t first __attribute__((unused)),
                                 uint32_t channel __attribute__((unused)))
{
    __asm__("tail switch_channel_impl");
}

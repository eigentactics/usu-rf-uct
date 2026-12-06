/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_ie[58];
extern void *g_mesh_chain;
extern uint32_t g_mesh_self_organized;
extern uint8_t g_mesh_manual_nwk[8];
extern uint32_t g_mesh_topology;
extern uint16_t g_mesh_max_layer;
extern uint32_t g_mesh_is_root;
extern uint16_t s_mesh_last_layer;
extern uint8_t vote_log_time_stop[8];
extern uint32_t g_mesh_cfg_vote_percent;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void mesh_nwk_process_rootless(uint32_t);
extern void esp_mesh_send_event_internal(uint32_t, void *, size_t);
extern void mesh_nwk_check_layer(uint32_t, uint32_t, uint32_t);
extern void esp_mesh_nvs_set_layer(uint32_t);
extern void esp_wifi_vnd_mesh_set(void *, void *);

/* Keep these as external calls even when the length is constant. */
extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *mesh_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t mesh_u16 __attribute__((__may_alias__));
typedef uint32_t mesh_u32 __attribute__((__may_alias__));

static inline uint16_t load16(const void *p)
{
    return *(const mesh_u16 *)p;
}

static inline uint32_t load32(const void *p)
{
    return *(const mesh_u32 *)p;
}

static inline void store16(void *p, uint16_t value)
{
    *(mesh_u16 *)p = value;
}

static inline void store32(void *p, uint32_t value)
{
    *(mesh_u32 *)p = value;
}

static inline uint16_t current_layer(uint32_t topology)
{
    return topology == 0
        ? g_mesh_ie[15]
        : load16((const uint8_t *)&g_mesh_chain + 2);
}

typedef uint64_t (*mesh_clock_fn)(void);
typedef uint32_t (*mesh_log_time_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static inline uint64_t read_vote_clock(void)
{
    return ((mesh_clock_fn)g_osi_funcs_p[264 / 4])();
}

static inline uint64_t read_vote_stop(void)
{
    return ((uint64_t)load32(vote_log_time_stop + 4) << 32)
         | load32(vote_log_time_stop);
}

uint32_t mesh_nwk_process_ie_change(void *change, uint32_t source,
                                    uint32_t result_addr)
{
    uint8_t *in = change;
    uint8_t *out = (uint8_t *)(uintptr_t)result_addr;
    uint8_t *chain = (uint8_t *)&g_mesh_chain;
    union {
        uint8_t byte;
        uint16_t half;
        uint32_t word;
    } event;

    if (load32(in) & 0x10u)
        mesh_nwk_process_rootless((in[9] >> 3) & 1u);

    if ((load32(in) & 0x20u) && ((in[9] ^ g_mesh_ie[30]) & 0x40u)) {
        event.byte = (in[9] >> 6) & 1u;
        esp_mesh_send_event_internal(18, &event, 1);
        g_mesh_ie[30] = (g_mesh_ie[30] & 0xbfu) | (in[9] & 0x40u);
    }

    uint32_t flags = load32(in);
    if ((flags & 0x40u) && ((in[9] ^ g_mesh_ie[30]) & 0x20u))
        g_mesh_ie[30] = (g_mesh_ie[30] & 0xdfu) | (in[9] & 0x20u);

    if ((flags & 2u) && in[18] != g_mesh_ie[57]) {
        event.word = in[18];
        esp_mesh_send_event_internal(11, &event, 4);
        g_mesh_ie[57] = in[18];
    }

    if (load32(in) & 1u) {
        uint16_t layer = load16(in + 4);
        if (*(const uint8_t *)&g_mesh_self_organized == 0 &&
            layer == load16(g_mesh_manual_nwk + 4))
            goto publish;

        if (layer == current_layer(g_mesh_topology))
            goto publish;

        event.half = layer;
        esp_mesh_send_event_internal(10, &event, 2);

        uint32_t topology = g_mesh_topology;
        layer = load16(in + 4);
        if (topology == 0) {
            layer = (uint8_t)layer;
            g_mesh_ie[15] = (uint8_t)layer;
            g_mesh_ie[14] = (uint8_t)(g_mesh_max_layer - layer);
        } else {
            store16(chain, (uint16_t)(g_mesh_max_layer - layer));
            store16(chain + 2, layer);
        }

        uint8_t is_root = *(const uint8_t *)&g_mesh_is_root;
        g_mesh_ie[7] = current_layer(topology) >= g_mesh_max_layer
                     ? 3u : (uint8_t)(2 - is_root);
        mesh_nwk_check_layer(current_layer(topology), source, result_addr);

        layer = current_layer(g_mesh_topology);
        s_mesh_last_layer = layer;
        esp_mesh_nvs_set_layer(layer);
    }

    if (load32(in) & 4u) {
        const uint64_t sign = UINT64_C(1) << 63;
        uint64_t now = read_vote_clock();
        uint64_t stop = read_vote_stop();
        int before_stop = (now ^ sign) < (stop ^ sign);

        now = read_vote_clock();
        stop = read_vote_stop();

        uint64_t elapsed;
        if (before_stop) {
            /* Retail complements only the low word: now + hi:~lo + 1
             * (= now + hi:0 + 2^32 - lo). */
            elapsed = now + ((stop & UINT64_C(0xffffffff00000000)) |
                             (uint32_t)~(uint32_t)stop) + 1u;
        } else {
            elapsed = now - stop;
        }

        if (elapsed < sign && elapsed >= UINT64_C(1000) * 1024) {
            store32(out, 31);
            uint32_t vote = in[17];
            out[8] = 0;
            store32(out + 20, vote);
            store32(out + 4, g_mesh_cfg_vote_percent);
            store32(out + 12, 500);
            store32(out + 24, 2);
            goto publish;
        }

        g_mesh_ie[50] = in[17];
    }

    if (load32(in) & 8u) {
        const uint8_t *root = in + 10;
        if (in[19] == 0 && mesh_memcmp(g_mesh_ie + 31, root, 6) == 0)
            goto publish;

        store32(out, 26);
        store16(out + 4, load16(in + 4));
        mesh_memcpy(out + 7, root, 6);
        out[6] = 1;

        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
                if (log != NULL) {
                    static const char tag[] = "mesh";
                    static const char format[] =
                        "I (%d) %s: <MESH_NWK_ROOT_ADDR>from %s, layer:%d, "
                        "root_addr:%02x:%02x:%02x:%02x:%02x:%02x, root_cap:%d\n";
                    uint32_t timestamp = ((mesh_log_time_fn)osi[340 / 4])();
                    const char *origin = in[19] ? "assoc" : "system";
                    log(3, tag, format, (int32_t)timestamp, tag, origin,
                        (int)load16(in + 4),
                        (unsigned)root[0], (unsigned)root[1], (unsigned)root[2],
                        (unsigned)root[3], (unsigned)root[4], (unsigned)root[5],
                        (int)load16(in + 6));
                }
            }
        }

        if (in[19] == 0) {
            uint32_t topology = g_mesh_topology;
            uint16_t max_layer = g_mesh_max_layer;
            uint16_t layer = load16(in + 4);
            if (topology == 0) {
                layer = (uint8_t)layer;
                g_mesh_ie[14] = (uint8_t)(max_layer - layer);
                g_mesh_ie[15] = (uint8_t)layer;
            } else {
                store16(chain, (uint16_t)(max_layer - layer));
                store16(chain + 2, layer);
            }
        }
        mesh_memcpy(g_mesh_ie + 31, root, 6);
    }

publish:
    esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
    return 0;
}

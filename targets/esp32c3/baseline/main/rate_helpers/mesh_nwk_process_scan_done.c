/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern uint32_t g_mesh_self_organized;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_ext_vote_state[28];
extern void **g_osi_funcs_p;

extern void esp_mesh_flush_scan_result(void);
extern void esp_mesh_scan_done_get_channel(void *, uint8_t *, uint8_t *, uint8_t);
extern const char *nwk_event_id2str(uint32_t);

typedef uint32_t word32 __attribute__((__may_alias__));
typedef void (*log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*timestamp_fn)(void);

enum {
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

static const char mesh_tag[] = "mesh";
static const char unexpected_fmt[] =
    "I (%d) %s: <MESH_NWK_SCAN_DONE>unexpected, disconnected, "
    "flush scan results of %s\n";
static const char unexpected_vote_fmt[] =
    "I (%d) %s: <MESH_NWK_SCAN_DONE>unexpected, disconnected, "
    "flush scan results of %s%s%s%s\n";
static const char pandora_fmt[] = "E (%d) %s: [%s,%d] pandora\n\n";
static const char source_file[] = "mesh_parent.c";
static const char no_suffix[] = "";
static const char vote_started[] = ", vote started";
static const char vote_stopped[] = ", vote stopped";
static const char from_scan[] = ", from scan";

uint32_t mesh_nwk_process_scan_done(void *event, uint32_t output_addr)
{
    uint8_t *in = event;
    uint32_t event_id = *(const word32 *)(in + 8);

    if (event_id == 43) {
        if (*(const unsigned char *)&g_mesh_self_organized == 0) {
            esp_mesh_flush_scan_result();
        } else {
            uint8_t *out = (uint8_t *)(uintptr_t)output_addr;
            uint8_t channel_flag = 0;

            esp_mesh_scan_done_get_channel(event, out + 5, &channel_flag,
                                           in[2]);
            if (out[5] == 0) {
                out[4] = 2;
                if (in[1] != 0)
                    out[5] = in[1];
                if (((g_mesh_ext_cfg[196] & 2u) | channel_flag) == 0)
                    out[4] = 3;
            }
            *(word32 *)out = 43;
        }
        return 0;
    }

    esp_mesh_flush_scan_result();
    uint32_t level = g_log_level;
    int vote_event = event_id == 31 || event_id == 32;

    if (vote_event) {
        uint8_t *out = (uint8_t *)(uintptr_t)output_addr;
        *(word32 *)(out + 4) = 6;
        *(word32 *)out = 32;
    }

    if (level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            log_fn log = (log_fn)osi[OSI_LOG_WRITE];
            if (log != 0) {
                uint32_t time = ((timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
                const char *name = nwk_event_id2str(*(const word32 *)(in + 8));

                if (vote_event) {
                    uint8_t flags = g_mesh_ext_vote_state[0];
                    log(3, mesh_tag, unexpected_vote_fmt, time, mesh_tag, name,
                        (flags & 1u) ? vote_started : no_suffix,
                        (flags & 4u) ? vote_stopped : no_suffix,
                        (flags & 2u) ? from_scan : no_suffix);
                } else {
                    log(3, mesh_tag, unexpected_fmt, time, mesh_tag, name);
                }
            }
        }
    }

    if (!vote_event && event_id != 23) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            log_fn log = (log_fn)osi[OSI_LOG_WRITE];
            if (log != 0) {
                uint32_t time = ((timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
                log(1, mesh_tag, pandora_fmt, time, mesh_tag, source_file, 3344);
            }
        }
    }

    return 0;
}

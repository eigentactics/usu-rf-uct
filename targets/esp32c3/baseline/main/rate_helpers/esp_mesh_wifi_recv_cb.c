/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t MESH_BCAST_ADDR[6];
extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t g_is_mesh_started;
extern uint8_t g_is_wifi_connected;
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern uint16_t mesh_w50_parent_last_mac_seqno_2;
extern uint8_t mesh_rx_mbox[12];
extern void **g_osi_funcs_p;

/* Word-return declarations preserve the RV32 a0 value on direct exits. */
extern uint32_t mesh_topo_get_ttl(uint8_t *, uint8_t *);
extern uint32_t esp_mesh_match_self(const uint8_t *);
extern uint32_t esp_mesh_operation_rxseqno(uint32_t, const uint8_t *,
                                         const uint8_t *, void *, void *);
extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);
extern uint8_t *esp_mesh_create_context(uint32_t, const char *, uint32_t);
extern uint32_t esp_mesh_push_to_rx_queue(uint8_t **, uint32_t);
extern void esp_mesh_free_context(uint8_t *, const char *, uint32_t);
extern void esp_mesh_print_txQ_waiting(void);
extern void esp_mesh_print_rxQ_waiting(void);
extern uint32_t esp_mesh_tx_tid_flush(void);

/* Keep these as external calls rather than compiler memory builtins. */
extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *mesh_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*log_fn)(uint32_t, const char *, const char *, ...);
typedef uint32_t (*get_word_fn)(void);
typedef uint32_t (*queue_fn)(uint32_t);

enum {
    OSI_QUEUE_WAITING = 120 / 4,
    OSI_QUEUE_ARG = 160 / 4,
    OSI_FREE_HEAP = 184 / 4,
    OSI_LOG = 332 / 4,
    OSI_LOG_TIME = 340 / 4
};

static const char name[] = "esp_mesh_wifi_recv_cb";
static const char tag[] = "mesh";
static const char source_file[] = "mesh_wifi.c";
static const char unknown_version_fmt[] =
    "I (%d) %s: %d[recv]unknown version:%d\n";
static const char ttl_zero_fmt[] = "I (%d) %s: %d[recv]ttl 0\n";
static const char ttl_detail_fmt[] =
    "I (%d) %s: %d[recv]ifx:%s TA:%02x:%02x:%02x:%02x:%02x:%02x, "
    "%02x:%02x:%02x:%02x:%02x:%02x-->%02x:%02x:%02x:%02x:%02x:%02x, "
    "[hdr:%d,%d], ttl:%d, mac_seq:%d, len:%d, opt:%d\n";
static const char pandora_fmt[] = "E (%d) %s: [%s,%d] pandora\n\n";
static const char alloc_seq_fmt[] =
    "I (%d) %s: %d<alloc>fail, recv ctx, heap:%d, "
    "from %02x:%02x:%02x:%02x:%02x:%02x, xseqno:%d\n";
static const char alloc_fmt[] = "I (%d) %s: %d<alloc>fail, recv ctx, heap:%d\n";
static const char queue_fmt[] =
    "I (%d) %s: %d[recv]push to rx q fail, "
    "ifx:%s%02x:%02x:%02x:%02x:%02x:%02x, "
    "len:%d<hlen:%d, xseqno:%d, ttl:%d>, pending:%d, err:0x%x\n";

#define MAC_ARGS(p) \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

static uint32_t load16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load32(const uint8_t *p)
{
    return load16(p) | (load16(p + 2) << 16);
}

static void store16(uint8_t *p, uint32_t n)
{
    p[0] = (uint8_t)n;
    p[1] = (uint8_t)(n >> 8);
}

static void store32(uint8_t *p, uint32_t n)
{
    store16(p, n);
    store16(p + 2, n >> 16);
}

static int is_group_destination(const uint8_t *frame)
{
    return (frame[22] & 1u) != 0 && (frame[14] & 0x20u) == 0;
}

static int has_reportable_seq(const uint8_t *frame)
{
    if ((load32(frame + 18) & UINT32_C(0x0100c000)) !=
        UINT32_C(0x01000000))
        return 0;

    uint32_t seq = load32(frame + 38);
    return seq != 0 && seq != UINT32_C(0x0fffffff);
}

static uint32_t log_pandora(void **osi, uint32_t line)
{
    log_fn log = (log_fn)osi[OSI_LOG];
    uint32_t time = ((get_word_fn)osi[OSI_LOG_TIME])();
    return log(1, tag, pandora_fmt, time, tag, source_file, line);
}

uint32_t esp_mesh_wifi_recv_cb(uint32_t ifx, uint32_t frame_addr,
                              uint32_t len, uint32_t ta_addr,
                              uint32_t mac_seq)
{
    uint8_t *frame = (uint8_t *)(uintptr_t)frame_addr;
    const uint8_t *ta = (const uint8_t *)(uintptr_t)ta_addr;
    uint8_t *ctx = NULL;
    void **osi;
    log_fn log;
    uint32_t ret = ifx;

    if (ifx > 2 || frame == NULL || len <= 13)
        return ret;
    if (len < (g_mesh_topology == 0 ? 42u : 47u))
        return ret;
    if (!g_is_mesh_started && frame[42] == 3)
        return ret;

    if ((frame[14] & 15u) != 1) {
        if (g_log_level > 2 && (osi = g_osi_funcs_p) != NULL &&
            (log = (log_fn)osi[OSI_LOG]) != NULL) {
            uint32_t time = ((get_word_fn)osi[OSI_LOG_TIME])();
            ret = log(3, tag, unknown_version_fmt, time, tag, 305,
                      load32(frame + 14) & 15u);
        }
        return ret;
    }

    uint32_t ttl = mesh_topo_get_ttl(frame + 14, frame + 42);
    uint8_t *dst = frame + 22;
    ret = ttl;

    if (ttl == 0) {
        ret = (uint32_t)mesh_memcmp(dst, MESH_BCAST_ADDR, 6);
        if (ret != 0 && !is_group_destination(frame) &&
            !(load32(frame + 18) & UINT32_C(0x08000000))) {
            ret = esp_mesh_match_self(dst);
            if (ret == 0) {
                if (g_log_level > 2) {
                    osi = g_osi_funcs_p;
                    if (osi != NULL && (log = (log_fn)osi[OSI_LOG]) != NULL) {
                        uint32_t time = ((get_word_fn)osi[OSI_LOG_TIME])();
                        ret = log(3, tag, ttl_zero_fmt, time, tag, 317);
                    }

                    if (g_log_level > 2 && (osi = g_osi_funcs_p) != NULL &&
                        (log = (log_fn)osi[OSI_LOG]) != NULL) {
                        uint32_t time = ((get_word_fn)osi[OSI_LOG_TIME])();
                        uint32_t flags = load32(frame + 18);
                        uint32_t hlen = (uint32_t)frame[15] * 4u;
                        uint32_t extra = hlen - (g_mesh_topology == 0 ? 28u : 33u);
                        int opt = -1;

                        if (((flags & UINT32_C(0x01000000)) && extra > 3) ||
                            ((flags & UINT32_C(0x00800000)) && extra > 2))
                            opt = frame[42];

                        ret = log(3, tag, ttl_detail_fmt, time, tag, 318,
                                  ifx == 0 ? "STA" : "AP", MAC_ARGS(ta),
                                  MAC_ARGS(frame + 28), MAC_ARGS(dst),
                                  hlen, load16(frame + 16), 0, mac_seq, len, opt);
                    }
                }

                if (!g_is_wifi_connected)
                    return ret;
                if (*(const uint8_t *)&g_mesh_is_root != 0) {
                    ret = (uint32_t)mesh_memcmp(dst, MESH_ZERO_ADDR, 6);
                    if (ret == 0)
                        return ret;
                }

                uint32_t event[49];
                event[0] = 22;
                return esp_mesh_push_to_nwk_queue(event, 0);
            }
        }
    }

    uint32_t flags = load32(frame + 18);
    if (!(flags & UINT32_C(0x08000000))) {
        ret = (uint32_t)mesh_memcmp(dst, MESH_BCAST_ADDR, 6);
        if (ret != 0 && !is_group_destination(frame)) {
            if (ifx == 0) {
                if ((flags & UINT32_C(0x01000000)) && mac_seq != 0 &&
                    mac_seq == mesh_w50_parent_last_mac_seqno_2)
                    return ret;
                mesh_w50_parent_last_mac_seqno_2 = (uint16_t)mac_seq;
            } else {
                uint16_t prev_mac_seq = 0;
                uint32_t prev_seq = 0;
                ret = esp_mesh_operation_rxseqno(0, ta, frame + 28,
                                                 &prev_mac_seq, &prev_seq);
                if (mac_seq != 0 && mac_seq == prev_mac_seq)
                    return ret;

                void *seq_arg = NULL;
                if (load32(frame + 18) & UINT32_C(0x01000000)) {
                    uint32_t seq = load32(frame + 38);
                    if (seq == prev_seq) {
                        if (seq == 0 && (osi = g_osi_funcs_p) != NULL &&
                            osi[OSI_LOG] != NULL)
                            ret = log_pandora(osi, 405);
                        return ret;
                    }
                    if (seq == 0 && (osi = g_osi_funcs_p) != NULL &&
                        osi[OSI_LOG] != NULL)
                        log_pandora(osi, 409);
                    seq_arg = frame + 38;
                }
                esp_mesh_operation_rxseqno(1, ta, frame + 28, &mac_seq, seq_arg);
            }
        }
    }

    if (esp_mesh_match_self(dst) == 0) {
        if (g_mesh_topology == 0) {
            ttl = (uint8_t)(frame[18] - 1u);
            frame[18] = (uint8_t)ttl;
        } else {
            --ttl;
            store16(frame + 45, ttl);
        }
    }

    ctx = esp_mesh_create_context(len, name, 493);
    if (ctx == NULL) {
        int report_seq = has_reportable_seq(frame);
        if (g_log_level > 2 && (osi = g_osi_funcs_p) != NULL &&
            (log = (log_fn)osi[OSI_LOG]) != NULL) {
            uint32_t time = ((get_word_fn)osi[OSI_LOG_TIME])();
            uint32_t heap = ((get_word_fn)g_osi_funcs_p[OSI_FREE_HEAP])();
            if (report_seq)
                log(3, tag, alloc_seq_fmt, time, tag, 495, heap,
                    MAC_ARGS(ta), load32(frame + 38));
            else
                log(3, tag, alloc_fmt, time, tag, 500, heap);
        }
        return esp_mesh_tx_tid_flush();
    }

    store16(ctx + 4, len);
    mesh_memcpy(ctx + 12, ta, 6);
    store32(ctx + 32, UINT32_MAX);
    uint32_t ctx_flags = (load32(ctx + 40) & UINT32_C(0xff807ffc)) |
                         UINT32_C(0x00158002);
    uint8_t *copy = (uint8_t *)(uintptr_t)load32(ctx);
    ctx[18] = (uint8_t)ifx;
    store32(ctx + 40, ctx_flags);
    mesh_memcpy(copy, frame, len);

    osi = g_osi_funcs_p;
    uint32_t queue_arg = ((queue_fn)osi[OSI_QUEUE_ARG])(load32(ctx + 36));
    uint32_t err = esp_mesh_push_to_rx_queue(&ctx, queue_arg);
    if (err == 0)
        return err;

    copy = (uint8_t *)(uintptr_t)load32(ctx);
    if (!has_reportable_seq(copy) && g_log_level > 2 &&
        (osi = g_osi_funcs_p) != NULL && (log = (log_fn)osi[OSI_LOG]) != NULL) {
        uint32_t time = ((get_word_fn)osi[OSI_LOG_TIME])();
        const char *role = ctx[18] == 1 ? "AP, child:" : "STA, parent:";
        uint32_t ctx_len = load16(ctx + 4);
        uint32_t hlen = (uint32_t)copy[15] * 4u;
        uint32_t queue = load32(mesh_rx_mbox);
        unsigned mac[6] = { MAC_ARGS(ta) };
        uint32_t seq = load32(copy + 38);
        uint32_t pending = 0;
        if (queue != 0)
            pending = ((queue_fn)g_osi_funcs_p[OSI_QUEUE_WAITING])(queue);

        log(3, tag, queue_fmt, time, tag, 526, role,
            mac[0], mac[1], mac[2], mac[3], mac[4], mac[5],
            ctx_len, hlen, seq, ttl, pending, err);
    }

    esp_mesh_free_context(ctx, name, 554);
    esp_mesh_print_txQ_waiting();
    esp_mesh_print_rxQ_waiting();
    return esp_mesh_tx_tid_flush();
}

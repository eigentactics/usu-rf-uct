/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* App A/B round 6: a CoAP (RFC 7252) node on raw lwIP UDP, written for this project.
 *
 * Station on the rig AP (apps/iot-common). Server on CONFIG_APP_COAP_PORT, member of the IPv4
 * "All CoAP Nodes" group 224.0.1.187 and, with lwIP IPv6, of ff02::fd. Resources:
 *   /.well-known/core   link format (RFC 6690)
 *   /sensor             GET, Observe (RFC 7641): a notification every CONFIG_APP_COAP_OBS_PERIOD_MS
 *                       carrying a sequence number and a CRC-32; every OBS_CON_EVERY-th is CON
 *   /echo               PUT/POST: returns the payload
 *   /blob               GET, Block2 (RFC 7959): CONFIG_APP_COAP_BLOB_KB of blob_byte(i), ETag = CRC-32
 *   /upload             PUT, Block1: checks every byte against blob_byte(offset) on the board
 *   /separate?ms=N      GET: empty ACK now, the response as a separate CON message after N ms
 * Messages: CON/NON, piggybacked and separate responses, message-ID deduplication with cached
 * responses (EXCHANGE_LIFETIME), RFC 7252 4.8 retransmission of the node's own CON messages,
 * CoAP ping (empty CON -> RST), 4.02 for unrecognized critical options, multicast leisure and no
 * error responses to multicast.
 * Client mode (CONFIG_APP_COAP_CLIENT): CON GET /hello, CON PUT /sink and Block1 uploads to
 * the host's server (CONFIG_APP_HOST_IP), one exchange at a time (NSTART 1).
 *
 * The whole CoAP engine runs in lwIP's tcpip thread (the raw UDP callback, sys_timeout timers
 * and esp_netif_tcpip_exec calls), so it needs no locks. The status task only reads counters.
 */
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "app_common.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_netif_net_stack.h"
#include "esp_random.h"
#include "esp_rom_crc.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/igmp.h"
#include "lwip/ip.h"
#include "lwip/ip_addr.h"
#include "lwip/netif.h"
#include "lwip/pbuf.h"
#include "lwip/timeouts.h"
#include "lwip/udp.h"
#if LWIP_IPV6
#include "lwip/mld6.h"
#endif
#include "sdkconfig.h"

#ifdef CONFIG_APP_COAP_CLIENT
#define CLIENT_MODE 1
#else
#define CLIENT_MODE 0
#endif
#ifndef ip_addr_eq
#define ip_addr_eq ip_addr_cmp
#endif

/* RFC 7252 4.8 */
#define ACK_TIMEOUT_MS 2000
#define ACK_RANDOM_FACTOR_PERMILLE 1500
#define MAX_RETRANSMIT 4
#define EXCHANGE_LIFETIME_MS 247000
#define NON_LIFETIME_MS 145000

#define T_CON 0
#define T_NON 1
#define T_ACK 2
#define T_RST 3

#define CODE(c, d) (((c) << 5) | (d))
#define C_GET 1
#define C_POST 2
#define C_PUT 3
#define C_DELETE 4
#define C_CREATED CODE(2, 1)
#define C_CHANGED CODE(2, 4)
#define C_CONTENT CODE(2, 5)
#define C_CONTINUE CODE(2, 31)
#define C_BAD_REQUEST CODE(4, 0)
#define C_BAD_OPTION CODE(4, 2)
#define C_NOT_FOUND CODE(4, 4)
#define C_NOT_ALLOWED CODE(4, 5)
#define C_INCOMPLETE CODE(4, 8)
#define C_TOO_LARGE CODE(4, 13)
#define C_SERVER_ERROR CODE(5, 0)

#define O_IF_MATCH 1
#define O_URI_HOST 3
#define O_ETAG 4
#define O_IF_NONE_MATCH 5
#define O_OBSERVE 6
#define O_URI_PORT 7
#define O_URI_PATH 11
#define O_CONTENT_FORMAT 12
#define O_MAX_AGE 14
#define O_URI_QUERY 15
#define O_ACCEPT 17
#define O_BLOCK2 23
#define O_BLOCK1 27
#define O_SIZE2 28
#define O_SIZE1 60

#define CF_TEXT 0
#define CF_LINK 40
#define CF_OCTETS 42

#define MAX_MSG 1280
#define BLOCK_SZX 6 /* 1024 bytes, the largest the node serves or accepts */
#define BLOB_BYTES (CONFIG_APP_COAP_BLOB_KB * 1024u)

typedef struct {
    ip_addr_t addr;
    u16_t port;
} endpoint_t;

typedef struct {
    uint8_t type, tkl, code;
    uint16_t mid;
    uint8_t token[8];
    bool has_observe, has_block1, has_block2, has_size1, has_cf, bad_critical;
    uint32_t observe, block1, block2, size1;
    uint16_t cf;
    char path[48], query[48];
    const uint8_t *payload;
    size_t plen;
} msg_t;

typedef struct {
    uint8_t *buf;
    size_t len, cap;
    uint16_t last;
    bool overflow;
} out_t;

/* counters (written in the tcpip thread, read by the status task) */
static volatile unsigned c_rx, c_req, c_rtx_tx, c_rtx_rx, c_dup, c_obs, c_obs_con, c_mcast_rx, c_mcast_tx,
    c_giveup, c_rst_rx, c_bad, c_sep, c_uploads, c_dedup_evict, c_mcast_drop;

static struct udp_pcb *s_pcb;
static uint16_t s_mid;
static uint32_t s_blob_crc;
static bool s_joined4, s_joined6;
static int64_t s_boot_ms;

static int64_t now_ms(void)
{
    return esp_timer_get_time() / 1000;
}

static bool ep_eq(const endpoint_t *a, const endpoint_t *b)
{
    return a->port == b->port && ip_addr_eq(&a->addr, &b->addr);
}

/* --- message codec ------------------------------------------------------------------------ */

static int read_ext(const uint8_t **p, const uint8_t *end, unsigned nibble, unsigned *value)
{
    if (nibble < 13) {
        *value = nibble;
    } else if (nibble == 13) {
        if (*p + 1 > end) return -1;
        *value = 13 + *(*p)++;
    } else if (nibble == 14) {
        if (*p + 2 > end) return -1;
        *value = 269 + ((*p)[0] << 8 | (*p)[1]);
        *p += 2;
    } else {
        return -1;
    }
    return 0;
}

static uint32_t opt_uint(const uint8_t *v, unsigned len)
{
    uint32_t x = 0;
    for (unsigned i = 0; i < len && i < 4; i++) x = x << 8 | v[i];
    return x;
}

static void append_segment(char *dst, size_t cap, char sep, const uint8_t *v, unsigned len)
{
    size_t at = strlen(dst);
    if (at + 1 + len + 1 > cap) return;
    if (sep == '/' || at) dst[at++] = sep;
    memcpy(dst + at, v, len);
    dst[at + len] = 0;
}

/* 0: parsed; -1: not CoAP version 1 (ignore); -2: format error (RST for CON). */
static int parse(const uint8_t *buf, size_t len, msg_t *m)
{
    memset(m, 0, sizeof *m);
    if (len < 4 || buf[0] >> 6 != 1) return -1;
    m->type = buf[0] >> 4 & 3;
    m->tkl = buf[0] & 15;
    m->code = buf[1];
    m->mid = buf[2] << 8 | buf[3];
    if (m->tkl > 8 || 4u + m->tkl > len) return -2;
    memcpy(m->token, buf + 4, m->tkl);
    if (m->code == 0 && (len > 4 || m->tkl)) return -2; /* an empty message is 4 bytes exactly */
    const uint8_t *p = buf + 4 + m->tkl, *end = buf + len;
    unsigned number = 0;
    while (p < end) {
        if (*p == 0xff) {
            p++;
            if (p == end) return -2; /* a marker with no payload */
            m->payload = p;
            m->plen = end - p;
            break;
        }
        unsigned delta, olen;
        uint8_t head = *p++;
        if (read_ext(&p, end, head >> 4, &delta) || read_ext(&p, end, head & 15, &olen)) return -2;
        if (p + olen > end) return -2;
        number += delta;
        switch (number) {
        case O_OBSERVE: m->has_observe = true; m->observe = opt_uint(p, olen); break;
        case O_URI_PATH: append_segment(m->path, sizeof m->path, '/', p, olen); break;
        case O_URI_QUERY: append_segment(m->query, sizeof m->query, '&', p, olen); break;
        case O_CONTENT_FORMAT: m->has_cf = true; m->cf = opt_uint(p, olen); break;
        case O_BLOCK2: m->has_block2 = true; m->block2 = opt_uint(p, olen); break;
        case O_BLOCK1: m->has_block1 = true; m->block1 = opt_uint(p, olen); break;
        case O_SIZE1: m->has_size1 = true; m->size1 = opt_uint(p, olen); break;
        case O_URI_HOST: case O_ETAG: case O_URI_PORT: case O_MAX_AGE: case O_ACCEPT: case O_SIZE2:
        case O_IF_MATCH: case O_IF_NONE_MATCH:
            break;
        default:
            if (number & 1) m->bad_critical = true; /* odd = critical (RFC 7252 5.4.6) */
        }
        p += olen;
    }
    if (!m->path[0]) strcpy(m->path, "/");
    return 0;
}

static void out_init(out_t *o, uint8_t *buf, size_t cap, uint8_t type, uint8_t code, uint16_t mid,
                     const uint8_t *token, uint8_t tkl)
{
    o->buf = buf;
    o->cap = cap;
    o->last = 0;
    o->overflow = false;
    buf[0] = 0x40 | type << 4 | tkl;
    buf[1] = code;
    buf[2] = mid >> 8;
    buf[3] = mid;
    memcpy(buf + 4, token, tkl);
    o->len = 4 + tkl;
}

static size_t put_ext(uint8_t *at, unsigned value, uint8_t *nibble)
{
    if (value < 13) {
        *nibble = value;
        return 0;
    }
    if (value < 269) {
        *nibble = 13;
        at[0] = value - 13;
        return 1;
    }
    *nibble = 14;
    at[0] = (value - 269) >> 8;
    at[1] = value - 269;
    return 2;
}

static void out_opt(out_t *o, uint16_t number, const void *value, size_t len)
{
    uint8_t ext[4], dn, ln;
    size_t n = put_ext(ext, number - o->last, &dn);
    n += put_ext(ext + n, len, &ln);
    if (o->len + 1 + n + len > o->cap) {
        o->overflow = true;
        return;
    }
    o->buf[o->len++] = dn << 4 | ln;
    memcpy(o->buf + o->len, ext, n);
    o->len += n;
    memcpy(o->buf + o->len, value, len);
    o->len += len;
    o->last = number;
}

static void out_uint(out_t *o, uint16_t number, uint32_t v)
{
    uint8_t b[4];
    size_t n = 0;
    for (int shift = 24; shift >= 0; shift -= 8) {
        if (n || (v >> shift & 0xff)) b[n++] = v >> shift;
    }
    out_opt(o, number, b, n);
}

static void out_payload(out_t *o, const void *data, size_t len)
{
    if (!len) return;
    if (o->len + 1 + len > o->cap) {
        o->overflow = true;
        return;
    }
    o->buf[o->len++] = 0xff;
    memcpy(o->buf + o->len, data, len);
    o->len += len;
}

static __attribute__((unused)) void out_path(out_t *o, const char *path)
{
    while (*path == '/') path++;
    while (*path) {
        const char *slash = strchr(path, '/');
        size_t n = slash ? (size_t)(slash - path) : strlen(path);
        out_opt(o, O_URI_PATH, path, n);
        path += n;
        while (*path == '/') path++;
    }
}

static bool query_int(const msg_t *m, const char *key, long *value)
{
    size_t klen = strlen(key);
    for (const char *q = m->query; *q;) {
        if (!strncmp(q, key, klen) && q[klen] == '=') {
            *value = strtol(q + klen + 1, NULL, 10);
            return true;
        }
        const char *amp = strchr(q, '&');
        if (!amp) break;
        q = amp + 1;
    }
    return false;
}

static uint16_t next_mid(void)
{
    return ++s_mid;
}

static void send_raw(const endpoint_t *to, const uint8_t *data, size_t len)
{
    struct pbuf *p = pbuf_alloc(PBUF_TRANSPORT, len, PBUF_RAM);
    if (!p) return;
    memcpy(p->payload, data, len);
    udp_sendto(s_pcb, p, &to->addr, to->port);
    pbuf_free(p);
}

static void send_empty(const endpoint_t *to, uint8_t type, uint16_t mid)
{
    uint8_t b[4] = {0x40 | type << 4, 0, mid >> 8, mid & 0xff};
    send_raw(to, b, 4);
}

static uint32_t blob_crc(uint32_t length)
{
    uint8_t chunk[256];
    uint32_t crc = 0;
    for (uint32_t at = 0; at < length; at += sizeof chunk) {
        uint32_t n = length - at < sizeof chunk ? length - at : sizeof chunk;
        for (uint32_t i = 0; i < n; i++) chunk[i] = blob_byte(at + i);
        crc = esp_rom_crc32_le(crc, chunk, n);
    }
    return crc;
}

/* --- deduplication (RFC 7252 4.5) ------------------------------------------------------- */

#define DEDUP_N 48
#define DEDUP_BYTES 24576
typedef struct {
    bool used, con;
    endpoint_t from;
    uint16_t mid;
    int64_t at;
    uint8_t *resp;
    uint16_t resp_len;
} dedup_t;
static dedup_t s_dedup[DEDUP_N];
static size_t s_dedup_bytes;

static void dedup_drop(dedup_t *d)
{
    s_dedup_bytes -= d->resp_len;
    free(d->resp);
    memset(d, 0, sizeof *d);
}

static dedup_t *dedup_find(const endpoint_t *from, uint16_t mid)
{
    int64_t now = now_ms();
    for (int i = 0; i < DEDUP_N; i++) {
        dedup_t *d = &s_dedup[i];
        if (d->used && now - d->at > (d->con ? EXCHANGE_LIFETIME_MS : NON_LIFETIME_MS)) dedup_drop(d);
        if (d->used && d->mid == mid && ep_eq(&d->from, from)) return d;
    }
    return NULL;
}

static dedup_t *dedup_add(const endpoint_t *from, uint16_t mid, bool con)
{
    dedup_t *slot = NULL;
    for (int i = 0; i < DEDUP_N && !slot; i++) {
        if (!s_dedup[i].used) slot = &s_dedup[i];
    }
    if (!slot) {
        slot = &s_dedup[0];
        for (int i = 1; i < DEDUP_N; i++) {
            if (s_dedup[i].at < slot->at) slot = &s_dedup[i];
        }
        dedup_drop(slot);
        c_dedup_evict++;
    }
    slot->used = true;
    slot->con = con;
    slot->from = *from;
    slot->mid = mid;
    slot->at = now_ms();
    return slot;
}

static void dedup_store(dedup_t *d, const uint8_t *resp, size_t len)
{
    if (!d || !len) return;
    while (s_dedup_bytes + len > DEDUP_BYTES) {
        dedup_t *oldest = NULL;
        for (int i = 0; i < DEDUP_N; i++) {
            if (s_dedup[i].used && s_dedup[i].resp && &s_dedup[i] != d && (!oldest || s_dedup[i].at < oldest->at))
                oldest = &s_dedup[i];
        }
        if (!oldest) break;
        /* Keep the MID (still deduplicated) but forget the cached reply. */
        s_dedup_bytes -= oldest->resp_len;
        free(oldest->resp);
        oldest->resp = NULL;
        oldest->resp_len = 0;
        c_dedup_evict++;
    }
    d->resp = malloc(len);
    if (!d->resp) return;
    memcpy(d->resp, resp, len);
    d->resp_len = len;
    s_dedup_bytes += len;
}

/* --- the node's own confirmable messages (RFC 7252 4.2, 4.8) ------------------------------ */

enum { DONE_ACK, DONE_RST, DONE_GIVEUP };
typedef struct pending pending_t;
typedef void (*done_fn)(pending_t *p, int how, const msg_t *ack);
struct pending {
    bool used;
    endpoint_t to;
    uint16_t mid;
    uint8_t token[8], tkl;
    uint8_t *buf;
    uint16_t len;
    uint32_t timeout_ms;
    uint8_t retransmits;
    int64_t first_ms;
    done_fn done;
    int tag;
};
#define PENDING_N 8
static pending_t s_pending[PENDING_N];

static void pending_free(pending_t *p)
{
    free(p->buf);
    memset(p, 0, sizeof *p);
}

static void pending_fire(void *arg)
{
    pending_t *p = arg;
    if (!p->used) return;
    if (p->retransmits >= MAX_RETRANSMIT) {
        c_giveup++;
        printf("APP coap giveup mid=%u tag=%d after_ms=%lld\n", p->mid, p->tag, now_ms() - p->first_ms);
        done_fn done = p->done;
        pending_t copy = *p;
        copy.buf = NULL;
        pending_free(p);
        if (done) done(&copy, DONE_GIVEUP, NULL);
        return;
    }
    p->retransmits++;
    p->timeout_ms *= 2;
    c_rtx_tx++;
    send_raw(&p->to, p->buf, p->len);
    printf("APP coap rtx mid=%u n=%u next_timeout_ms=%" PRIu32 " since_first_ms=%lld tag=%d\n", p->mid,
           p->retransmits, p->timeout_ms, now_ms() - p->first_ms, p->tag);
    sys_timeout(p->timeout_ms, pending_fire, p);
}

/* Send a CON message and retransmit it until it is acknowledged or rejected. */
static bool send_con(const endpoint_t *to, const uint8_t *data, size_t len, done_fn done, int tag)
{
    pending_t *p = NULL;
    for (int i = 0; i < PENDING_N && !p; i++) {
        if (!s_pending[i].used) p = &s_pending[i];
    }
    if (!p || !(p->buf = malloc(len))) return false;
    p->used = true;
    p->to = *to;
    p->mid = data[2] << 8 | data[3];
    p->tkl = data[0] & 15;
    memcpy(p->token, data + 4, p->tkl);
    memcpy(p->buf, data, len);
    p->len = len;
    /* initial timeout: uniform in [ACK_TIMEOUT, ACK_TIMEOUT * ACK_RANDOM_FACTOR) */
    p->timeout_ms = ACK_TIMEOUT_MS + esp_random() % (ACK_TIMEOUT_MS * (ACK_RANDOM_FACTOR_PERMILLE - 1000) / 1000);
    p->retransmits = 0;
    p->first_ms = now_ms();
    p->done = done;
    p->tag = tag;
    send_raw(to, data, len);
    sys_timeout(p->timeout_ms, pending_fire, p);
    return true;
}

static pending_t *pending_match(const endpoint_t *from, uint16_t mid)
{
    for (int i = 0; i < PENDING_N; i++) {
        pending_t *p = &s_pending[i];
        if (p->used && p->mid == mid && ep_eq(&p->to, from)) return p;
    }
    return NULL;
}

static void pending_complete(pending_t *p, int how, const msg_t *m)
{
    sys_untimeout(pending_fire, p);
    done_fn done = p->done;
    pending_t copy = *p;
    copy.buf = NULL;
    pending_free(p);
    if (done) done(&copy, how, m);
}

/* --- Observe (RFC 7641) ------------------------------------------------------------------- */

#define OBS_N 4
typedef struct {
    bool used;
    endpoint_t to;
    uint8_t token[8], tkl;
    uint16_t mids[4];
    uint32_t sent;
} observer_t;
static observer_t s_obs[OBS_N];
static uint32_t s_obs_seq;
static int64_t s_obs_next;
static unsigned s_observers;

static size_t sensor_payload(char *buf, size_t cap, uint32_t seq)
{
    int value = (int)((seq * 7919u) % 1000u);
    int n = snprintf(buf, cap, "seq=%" PRIu32 " uptime_ms=%lld value=%d", seq, now_ms(), value);
    uint32_t crc = esp_rom_crc32_le(0, (const uint8_t *)buf, n);
    n += snprintf(buf + n, cap - n, " crc=%08" PRIx32, crc);
    return n;
}

static void obs_remove(observer_t *o, const char *why)
{
    printf("APP coap observer removed why=%s sent=%" PRIu32 "\n", why, o->sent);
    memset(o, 0, sizeof *o);
    s_observers--;
}

static void obs_con_done(pending_t *p, int how, const msg_t *m)
{
    if (how == DONE_ACK) return;
    for (int i = 0; i < OBS_N; i++) {
        observer_t *o = &s_obs[i];
        if (o->used && ep_eq(&o->to, &p->to) && o->tkl == p->tkl && !memcmp(o->token, p->token, p->tkl))
            obs_remove(o, how == DONE_RST ? "rst" : "giveup");
    }
}

static void obs_tick(void *arg)
{
    s_obs_seq++;
    uint8_t buf[160];
    char text[96];
    size_t tlen = sensor_payload(text, sizeof text, s_obs_seq);
    bool con = CONFIG_APP_COAP_OBS_CON_EVERY > 0 && s_obs_seq % CONFIG_APP_COAP_OBS_CON_EVERY == 0;
    for (int i = 0; i < OBS_N; i++) {
        observer_t *o = &s_obs[i];
        if (!o->used) continue;
        out_t out;
        uint16_t mid = next_mid();
        out_init(&out, buf, sizeof buf, con ? T_CON : T_NON, C_CONTENT, mid, o->token, o->tkl);
        out_uint(&out, O_OBSERVE, s_obs_seq & 0xffffff);
        out_uint(&out, O_CONTENT_FORMAT, CF_TEXT);
        out_payload(&out, text, tlen);
        o->mids[o->sent % 4] = mid;
        o->sent++;
        c_obs++;
        if (con) {
            c_obs_con++;
            if (!send_con(&o->to, buf, out.len, obs_con_done, 2)) send_raw(&o->to, buf, out.len);
        } else {
            send_raw(&o->to, buf, out.len);
        }
    }
    /* A fixed schedule, so late wakeups do not accumulate. */
    int64_t now = now_ms();
    s_obs_next += CONFIG_APP_COAP_OBS_PERIOD_MS;
    if (s_obs_next < now) s_obs_next = now + CONFIG_APP_COAP_OBS_PERIOD_MS;
    sys_timeout((u32_t)(s_obs_next - now), obs_tick, NULL);
}

static observer_t *obs_find(const endpoint_t *from, const msg_t *m)
{
    for (int i = 0; i < OBS_N; i++) {
        observer_t *o = &s_obs[i];
        if (o->used && ep_eq(&o->to, from) && o->tkl == m->tkl && !memcmp(o->token, m->token, m->tkl)) return o;
    }
    return NULL;
}

/* --- resources ---------------------------------------------------------------------------- */

typedef struct {
    endpoint_t from;
    const msg_t *req;
    bool multicast;
    out_t *out;   /* the response being built (type and MID already set) */
    bool deferred; /* the handler replied with an empty ACK; a separate response follows */
} ctx_t;

static void respond_text(out_t *o, uint8_t code, const char *text)
{
    o->buf[1] = code;
    if (text) {
        out_uint(o, O_CONTENT_FORMAT, CF_TEXT);
        out_payload(o, text, strlen(text));
    }
}

static void res_core(ctx_t *c)
{
    char link[320];
    snprintf(link, sizeof link,
             "</sensor>;rt=\"c3ab.sensor\";if=\"core.s\";obs;ct=0,"
             "</echo>;rt=\"c3ab.echo\";ct=0,"
             "</blob>;rt=\"c3ab.blob\";sz=%u;ct=42,"
             "</upload>;rt=\"c3ab.upload\";ct=42,"
             "</separate>;rt=\"c3ab.separate\";ct=0",
             BLOB_BYTES);
    out_t *o = c->out;
    if (c->req->code != C_GET) return respond_text(o, C_NOT_ALLOWED, NULL);
    o->buf[1] = C_CONTENT;
    out_uint(o, O_CONTENT_FORMAT, CF_LINK);
    out_payload(o, link, strlen(link));
}

static void res_sensor(ctx_t *c)
{
    const msg_t *m = c->req;
    out_t *o = c->out;
    if (m->code != C_GET) return respond_text(o, C_NOT_ALLOWED, NULL);
    observer_t *existing = obs_find(&c->from, m);
    bool registered = false;
    if (m->has_observe && m->observe == 0 && !c->multicast) {
        if (!existing) {
            for (int i = 0; i < OBS_N && !existing; i++) {
                if (!s_obs[i].used) {
                    existing = &s_obs[i];
                    memset(existing, 0, sizeof *existing);
                    existing->used = true;
                    existing->to = c->from;
                    existing->tkl = m->tkl;
                    memcpy(existing->token, m->token, m->tkl);
                    s_observers++;
                    printf("APP coap observer added port=%u observers=%u\n", c->from.port, s_observers);
                }
            }
        }
        registered = existing != NULL;
    } else if (existing) {
        obs_remove(existing, m->has_observe && m->observe == 1 ? "deregister" : "plain-get");
    }
    char text[96];
    size_t n = sensor_payload(text, sizeof text, s_obs_seq);
    o->buf[1] = C_CONTENT;
    if (registered) out_uint(o, O_OBSERVE, s_obs_seq & 0xffffff);
    out_uint(o, O_CONTENT_FORMAT, CF_TEXT);
    out_payload(o, text, n);
}

static void res_echo(ctx_t *c)
{
    const msg_t *m = c->req;
    out_t *o = c->out;
    if (m->code != C_PUT && m->code != C_POST) return respond_text(o, C_NOT_ALLOWED, NULL);
    if (m->plen > 1024) {
        o->buf[1] = C_TOO_LARGE;
        out_uint(o, O_SIZE1, 1024);
        return;
    }
    o->buf[1] = C_CHANGED;
    if (m->has_cf) out_uint(o, O_CONTENT_FORMAT, m->cf);
    out_payload(o, m->payload, m->plen);
}

static void res_blob(ctx_t *c)
{
    const msg_t *m = c->req;
    out_t *o = c->out;
    if (m->code != C_GET) return respond_text(o, C_NOT_ALLOWED, NULL);
    uint32_t num = 0, szx = BLOCK_SZX;
    if (m->has_block2) {
        num = m->block2 >> 4;
        szx = m->block2 & 7;
        if (szx == 7) return respond_text(o, C_BAD_OPTION, "szx 7");
        if (szx > BLOCK_SZX) szx = BLOCK_SZX;
    }
    uint32_t size = 16u << szx, offset = num * size;
    if (offset >= BLOB_BYTES) return respond_text(o, C_BAD_OPTION, "block out of range");
    uint32_t n = BLOB_BYTES - offset < size ? BLOB_BYTES - offset : size;
    bool more = offset + n < BLOB_BYTES;
    uint8_t etag[4] = {s_blob_crc >> 24, s_blob_crc >> 16, s_blob_crc >> 8, s_blob_crc};
    o->buf[1] = C_CONTENT;
    out_opt(o, O_ETAG, etag, 4);
    out_uint(o, O_CONTENT_FORMAT, CF_OCTETS);
    out_uint(o, O_BLOCK2, num << 4 | (more ? 8 : 0) | szx);
    out_uint(o, O_SIZE2, BLOB_BYTES);
    if (o->len + 1 + n > o->cap) return respond_text(o, C_SERVER_ERROR, NULL);
    o->buf[o->len++] = 0xff;
    for (uint32_t i = 0; i < n; i++) o->buf[o->len++] = blob_byte(offset + i);
}

static struct {
    bool active;
    endpoint_t from;
    uint32_t next, bytes, crc, bad, size1;
    uint8_t szx;
    int64_t t0;
} s_up;

static void res_upload(ctx_t *c)
{
    const msg_t *m = c->req;
    out_t *o = c->out;
    if (m->code != C_PUT && m->code != C_POST) return respond_text(o, C_NOT_ALLOWED, NULL);
    uint32_t num = 0, szx = BLOCK_SZX;
    bool more = false;
    if (m->has_block1) {
        num = m->block1 >> 4;
        more = m->block1 & 8;
        szx = m->block1 & 7;
    }
    if (szx == 7) return respond_text(o, C_BAD_OPTION, "szx 7");
    if (szx > BLOCK_SZX) {
        /* Ask for smaller blocks (RFC 7959 2.5): 4.13 with our preferred size. */
        o->buf[1] = C_TOO_LARGE;
        out_uint(o, O_BLOCK1, BLOCK_SZX);
        return;
    }
    uint32_t size = 16u << szx;
    if (more && m->plen != size) return respond_text(o, C_BAD_REQUEST, "short block");
    if (num == 0) {
        memset(&s_up, 0, sizeof s_up);
        s_up.active = true;
        s_up.from = c->from;
        s_up.szx = szx;
        s_up.t0 = now_ms();
        s_up.size1 = m->has_size1 ? m->size1 : 0;
    } else if (!s_up.active || !ep_eq(&s_up.from, &c->from) || num != s_up.next || szx != s_up.szx) {
        o->buf[1] = C_INCOMPLETE;
        out_uint(o, O_CONTENT_FORMAT, CF_TEXT);
        char text[64];
        int n = snprintf(text, sizeof text, "expected block %" PRIu32, s_up.next);
        out_payload(o, text, n);
        return;
    }
    uint32_t offset = num * size;
    for (size_t i = 0; i < m->plen; i++) {
        if (m->payload[i] != blob_byte(offset + i)) s_up.bad++;
    }
    s_up.crc = esp_rom_crc32_le(s_up.crc, m->payload, m->plen);
    s_up.bytes += m->plen;
    s_up.next = num + 1;
    if (more) {
        o->buf[1] = C_CONTINUE;
        out_uint(o, O_BLOCK1, num << 4 | 8 | szx);
        return;
    }
    s_up.active = false;
    c_uploads++;
    char text[96];
    int n = snprintf(text, sizeof text, "bytes=%" PRIu32 " crc=%08" PRIx32 " bad=%" PRIu32 " ms=%lld", s_up.bytes,
                     s_up.crc, s_up.bad, now_ms() - s_up.t0);
    printf("APP coap upload %s size1=%" PRIu32 "\n", text, s_up.size1);
    o->buf[1] = C_CHANGED;
    out_uint(o, O_CONTENT_FORMAT, CF_TEXT);
    out_uint(o, O_BLOCK1, num << 4 | szx);
    out_payload(o, text, n);
}

/* /separate: the response comes later, in its own message. */
typedef struct {
    endpoint_t to;
    uint8_t token[8], tkl;
    bool con;
    int ms;
} separate_t;

static void separate_done(pending_t *p, int how, const msg_t *m)
{
}

static void separate_fire(void *arg)
{
    separate_t *s = arg;
    uint8_t buf[96];
    out_t o;
    char text[48];
    int n = snprintf(text, sizeof text, "separate ms=%d", s->ms);
    out_init(&o, buf, sizeof buf, s->con ? T_CON : T_NON, C_CONTENT, next_mid(), s->token, s->tkl);
    out_uint(&o, O_CONTENT_FORMAT, CF_TEXT);
    out_payload(&o, text, n);
    c_sep++;
    if (!s->con || !send_con(&s->to, buf, o.len, separate_done, 3)) send_raw(&s->to, buf, o.len);
    free(s);
}

static void res_separate(ctx_t *c)
{
    const msg_t *m = c->req;
    out_t *o = c->out;
    if (m->code != C_GET) return respond_text(o, C_NOT_ALLOWED, NULL);
    long ms = 500;
    query_int(m, "ms", &ms);
    if (ms < 0 || ms > 60000) return respond_text(o, C_BAD_REQUEST, "ms");
    separate_t *s = calloc(1, sizeof *s);
    if (!s) return respond_text(o, C_SERVER_ERROR, NULL);
    s->to = c->from;
    s->tkl = m->tkl;
    memcpy(s->token, m->token, m->tkl);
    s->con = m->type == T_CON;
    s->ms = ms;
    sys_timeout(ms, separate_fire, s);
    c->deferred = true;
}

static const struct {
    const char *path;
    void (*fn)(ctx_t *);
} s_resources[] = {
    {"/.well-known/core", res_core}, {"/sensor", res_sensor}, {"/echo", res_echo},
    {"/blob", res_blob},             {"/upload", res_upload}, {"/separate", res_separate},
};

/* --- multicast replies (RFC 7252 8.2) ----------------------------------------------------- */

typedef struct {
    endpoint_t to;
    uint16_t len;
    uint8_t buf[];
} delayed_t;

static void delayed_fire(void *arg)
{
    delayed_t *d = arg;
    send_raw(&d->to, d->buf, d->len);
    c_mcast_tx++;
    free(d);
}

/* --- client mode -------------------------------------------------------------------------- */

#if CLIENT_MODE
enum { PH_GET, PH_PUT, PH_UPLOAD, PH_DONE };
static struct {
    endpoint_t host;
    int phase, index, upload, ok, fail;
    uint32_t block, blocks, upload_crc;
    uint8_t token[4];
    uint16_t mid;
    int64_t t_send, t_upload, t_start;
    bool waiting_separate;
    unsigned rtx_at_send;
} s_cl;

static void client_next(void *arg);

static void client_finish(bool ok, int code, const char *detail)
{
    const char *kind = s_cl.phase == PH_GET ? "get" : s_cl.phase == PH_PUT ? "put" : "upload";
    int64_t ms = now_ms() - s_cl.t_send;
    unsigned rtx = c_rtx_tx - s_cl.rtx_at_send;
    s_cl.waiting_separate = false;
    if (s_cl.phase == PH_UPLOAD) {
        bool last = s_cl.block + 1 == s_cl.blocks;
        printf("APP coap req kind=block upload=%d block=%" PRIu32 " ms=%lld rtx=%u ok=%d code=%d.%02d%s%s\n",
               s_cl.upload, s_cl.block, ms, rtx, ok, code >> 5, code & 31, detail ? " detail=" : "",
               detail ? detail : "");
        if (!ok || last) {
            if (ok) s_cl.ok++;
            else s_cl.fail++;
            printf("APP coap req kind=%s i=%d ms=%lld ok=%d blocks=%" PRIu32 "\n", kind, s_cl.upload,
                   now_ms() - s_cl.t_upload, ok, s_cl.block + 1);
            s_cl.upload++;
            s_cl.block = 0;
            if (s_cl.upload >= CONFIG_APP_COAP_CLIENT_UPLOADS) s_cl.phase = PH_DONE;
        } else {
            s_cl.block++;
        }
    } else {
        printf("APP coap req kind=%s i=%d ms=%lld rtx=%u ok=%d code=%d.%02d%s%s\n", kind, s_cl.index, ms, rtx, ok,
               code >> 5, code & 31, detail ? " detail=" : "", detail ? detail : "");
        if (ok) s_cl.ok++;
        else s_cl.fail++;
        s_cl.index++;
        int limit = s_cl.phase == PH_GET ? CONFIG_APP_COAP_CLIENT_GETS : CONFIG_APP_COAP_CLIENT_PUTS;
        if (s_cl.index >= limit) {
            s_cl.phase++;
            s_cl.index = 0;
            if (s_cl.phase == PH_UPLOAD && CONFIG_APP_COAP_CLIENT_UPLOADS == 0) s_cl.phase = PH_DONE;
        }
    }
    sys_timeout(CONFIG_APP_COAP_CLIENT_GAP_MS, client_next, NULL);
}

/* The response, piggybacked or separate. */
static void client_response(const msg_t *m)
{
    int code = m->code;
    if (s_cl.phase == PH_GET) {
        client_finish(code == C_CONTENT && m->plen > 0, code, NULL);
    } else if (s_cl.phase == PH_PUT) {
        client_finish(code == C_CHANGED || code == C_CREATED, code, NULL);
    } else {
        bool last = s_cl.block + 1 == s_cl.blocks;
        uint32_t expect = s_cl.block << 4 | (last ? 0 : 8) | BLOCK_SZX;
        bool ok = m->has_block1 && (m->block1 & ~8u) == (expect & ~8u) && code == (last ? C_CHANGED : C_CONTINUE);
        const char *detail = NULL;
        char text[48];
        if (ok && last) {
            /* the host's verdict: "bytes=N crc=X bad=B" */
            char body[96] = {0};
            memcpy(body, m->payload, m->plen < sizeof body - 1 ? m->plen : sizeof body - 1);
            unsigned long bytes = 0, crc = 0, bad = 1;
            const char *b = strstr(body, "bytes="), *cr = strstr(body, "crc="), *bd = strstr(body, "bad=");
            if (b) bytes = strtoul(b + 6, NULL, 10);
            if (cr) crc = strtoul(cr + 4, NULL, 16);
            if (bd) bad = strtoul(bd + 4, NULL, 10);
            ok = bytes == CONFIG_APP_COAP_CLIENT_UPLOAD_KB * 1024u && crc == s_cl.upload_crc && bad == 0;
            if (!ok) {
                snprintf(text, sizeof text, "verdict");
                detail = text;
            }
        }
        client_finish(ok, code, detail);
    }
}

static void client_con_done(pending_t *p, int how, const msg_t *m)
{
    if (how == DONE_GIVEUP) return client_finish(false, 0, "giveup");
    if (how == DONE_RST) return client_finish(false, 0, "rst");
    if (memcmp(m->token, s_cl.token, sizeof s_cl.token) || m->tkl != sizeof s_cl.token) {
        if (m->code == 0) {
            s_cl.waiting_separate = true; /* empty ACK: a separate response follows */
            return;
        }
        return client_finish(false, m->code, "token");
    }
    if (m->code == 0) {
        s_cl.waiting_separate = true;
        return;
    }
    client_response(m);
}

static void client_next(void *arg)
{
    if (s_cl.phase == PH_DONE) {
        printf("APP coap client done ok=%d fail=%d rtx=%u giveups=%u ms=%lld\n", s_cl.ok, s_cl.fail, c_rtx_tx,
               c_giveup, now_ms() - s_cl.t_start);
        return;
    }
    uint8_t buf[MAX_MSG];
    out_t o;
    uint32_t r = esp_random();
    memcpy(s_cl.token, &r, 4);
    s_cl.mid = next_mid();
    uint8_t code = s_cl.phase == PH_GET ? C_GET : C_PUT;
    out_init(&o, buf, sizeof buf, T_CON, code, s_cl.mid, s_cl.token, 4);
    if (s_cl.phase == PH_GET) {
        out_path(&o, "/hello");
    } else if (s_cl.phase == PH_PUT) {
        out_path(&o, "/sink");
        out_uint(&o, O_CONTENT_FORMAT, CF_TEXT);
        char text[64];
        int n = snprintf(text, sizeof text, "i=%d ", s_cl.index);
        for (; n < 63; n++) text[n] = 'a' + n % 26;
        text[n] = 0;
        uint32_t crc = esp_rom_crc32_le(0, (const uint8_t *)text, 55);
        snprintf(text + 55, 9, "%08" PRIx32, crc);
        out_payload(&o, text, 63);
    } else {
        uint32_t total = CONFIG_APP_COAP_CLIENT_UPLOAD_KB * 1024u, bs = 16u << BLOCK_SZX;
        s_cl.blocks = (total + bs - 1) / bs;
        if (s_cl.block == 0) s_cl.t_upload = now_ms();
        uint32_t offset = s_cl.block * bs, n = total - offset < bs ? total - offset : bs;
        bool more = s_cl.block + 1 < s_cl.blocks;
        out_path(&o, "/upload");
        out_uint(&o, O_CONTENT_FORMAT, CF_OCTETS);
        out_uint(&o, O_BLOCK1, s_cl.block << 4 | (more ? 8 : 0) | BLOCK_SZX);
        if (s_cl.block == 0) out_uint(&o, O_SIZE1, total);
        o.buf[o.len++] = 0xff;
        for (uint32_t i = 0; i < n; i++) o.buf[o.len++] = blob_byte(offset + i);
    }
    s_cl.t_send = now_ms();
    s_cl.rtx_at_send = c_rtx_tx;
    if (!send_con(&s_cl.host, buf, o.len, client_con_done, 1)) client_finish(false, 0, "no-slot");
}

static esp_err_t client_start(void *arg)
{
    ipaddr_aton(CONFIG_APP_HOST_IP, &s_cl.host.addr);
    s_cl.host.port = CONFIG_APP_COAP_PORT;
    s_cl.upload_crc = blob_crc(CONFIG_APP_COAP_CLIENT_UPLOAD_KB * 1024u);
    s_cl.t_start = now_ms();
    printf("APP coap client start host=%s gets=%d puts=%d uploads=%d upload_kb=%d upload_crc=%08" PRIx32 "\n",
           CONFIG_APP_HOST_IP, CONFIG_APP_COAP_CLIENT_GETS, CONFIG_APP_COAP_CLIENT_PUTS,
           CONFIG_APP_COAP_CLIENT_UPLOADS, CONFIG_APP_COAP_CLIENT_UPLOAD_KB, s_cl.upload_crc);
    sys_timeout(10, client_next, NULL);
    return ESP_OK;
}
#endif

/* --- dispatch ----------------------------------------------------------------------------- */

static void handle_request(const endpoint_t *from, const msg_t *m, bool multicast)
{
    uint8_t buf[MAX_MSG];
    out_t o;
    bool con = m->type == T_CON;
    c_req++;
    out_init(&o, buf, sizeof buf, con ? T_ACK : T_NON, C_NOT_FOUND, con ? m->mid : next_mid(), m->token, m->tkl);
    ctx_t c = {.from = *from, .req = m, .multicast = multicast, .out = &o};
    if (m->bad_critical) {
        respond_text(&o, C_BAD_OPTION, NULL);
    } else {
        bool found = false;
        for (size_t i = 0; i < sizeof s_resources / sizeof s_resources[0]; i++) {
            if (!strcmp(m->path, s_resources[i].path)) {
                s_resources[i].fn(&c);
                found = true;
                break;
            }
        }
        (void)found;
    }
    if (o.overflow) {
        out_init(&o, buf, sizeof buf, con ? T_ACK : T_NON, C_SERVER_ERROR, con ? m->mid : next_mid(), m->token,
                 m->tkl);
    }
    dedup_t *d = multicast ? NULL : dedup_add(from, m->mid, con);
    if (c.deferred) {
        if (con) {
            uint8_t ack[4] = {0x40 | T_ACK << 4, 0, m->mid >> 8, m->mid & 0xff};
            send_raw(from, ack, 4);
            dedup_store(d, ack, 4);
        }
        return;
    }
    if (multicast) {
        /* No error responses to multicast; reply after a random leisure (RFC 7252 8.2). */
        if (buf[1] >> 5 != 2) {
            c_mcast_drop++;
            return;
        }
        delayed_t *dl = malloc(sizeof *dl + o.len);
        if (!dl) return;
        dl->to = *from;
        dl->len = o.len;
        memcpy(dl->buf, buf, o.len);
        sys_timeout(CONFIG_APP_COAP_LEISURE_MS ? esp_random() % CONFIG_APP_COAP_LEISURE_MS : 0, delayed_fire, dl);
        return;
    }
    send_raw(from, buf, o.len);
    dedup_store(d, buf, o.len);
}

static void on_udp(void *arg, struct udp_pcb *pcb, struct pbuf *p, const ip_addr_t *addr, u16_t port)
{
    static uint8_t buf[MAX_MSG];
    endpoint_t from = {.port = port};
    ip_addr_copy(from.addr, *addr);
    bool multicast = ip_addr_ismulticast(ip_current_dest_addr());
    size_t len = pbuf_copy_partial(p, buf, sizeof buf, 0);
    bool truncated = p->tot_len > sizeof buf;
    pbuf_free(p);
    c_rx++;
    msg_t m;
    int rc = parse(buf, len, &m);
    if (rc == -1) return;
    if (rc == -2 || truncated) {
        c_bad++;
        if (len >= 4 && (buf[0] >> 4 & 3) == T_CON && !multicast) send_empty(&from, T_RST, buf[2] << 8 | buf[3]);
        return;
    }
    if (multicast) {
        c_mcast_rx++;
        if (m.type != T_NON || m.code == 0 || m.code >= 32) return; /* multicast requests are NON */
        handle_request(&from, &m, true);
        return;
    }
    if (m.type == T_ACK || m.type == T_RST) {
        pending_t *pd = pending_match(&from, m.mid);
        if (m.type == T_RST) {
            c_rst_rx++;
            for (int i = 0; i < OBS_N; i++) {
                observer_t *o = &s_obs[i];
                if (!o->used || !ep_eq(&o->to, &from)) continue;
                for (int k = 0; k < 4; k++) {
                    if (o->sent && o->mids[k] == m.mid) {
                        obs_remove(o, "rst");
                        break;
                    }
                }
            }
        }
        if (pd) pending_complete(pd, m.type == T_ACK ? DONE_ACK : DONE_RST, &m);
        return;
    }
    if (m.code == 0) {
        if (m.type == T_CON) send_empty(&from, T_RST, m.mid); /* CoAP ping */
        return;
    }
    dedup_t *d = dedup_find(&from, m.mid);
    if (d) {
        c_dup++;
        if (m.type == T_CON) {
            c_rtx_rx++;
            if (d->resp) send_raw(&from, d->resp, d->resp_len);
        }
        return;
    }
    if (m.code >= 64) {
#if CLIENT_MODE
        /* a separate response to the client's request */
        if (s_cl.waiting_separate && m.tkl == sizeof s_cl.token && !memcmp(m.token, s_cl.token, m.tkl)) {
            d = dedup_add(&from, m.mid, m.type == T_CON);
            if (m.type == T_CON) {
                uint8_t ack[4] = {0x40 | T_ACK << 4, 0, m.mid >> 8, m.mid & 0xff};
                send_raw(&from, ack, 4);
                dedup_store(d, ack, 4);
            }
            client_response(&m);
            return;
        }
#endif
        if (m.type == T_CON) send_empty(&from, T_RST, m.mid); /* a response we did not ask for */
        return;
    }
    if (m.code >= 32) return; /* 1.xx: reserved */
    handle_request(&from, &m, false);
}

/* --- setup -------------------------------------------------------------------------------- */

static esp_err_t coap_start(void *arg)
{
    s_pcb = udp_new_ip_type(IPADDR_TYPE_ANY);
    if (!s_pcb || udp_bind(s_pcb, IP_ANY_TYPE, CONFIG_APP_COAP_PORT) != ERR_OK) {
        printf("APP coap bind failed\n");
        return ESP_FAIL;
    }
    udp_recv(s_pcb, on_udp, NULL);
    s_obs_next = now_ms() + CONFIG_APP_COAP_OBS_PERIOD_MS;
    sys_timeout(CONFIG_APP_COAP_OBS_PERIOD_MS, obs_tick, NULL);
    return ESP_OK;
}

static esp_err_t join_groups(void *arg)
{
    struct netif *netif = esp_netif_get_netif_impl(app_sta_netif());
    if (!netif) return ESP_FAIL;
    if (!s_joined4) {
        ip4_addr_t group;
        ip4addr_aton("224.0.1.187", &group);
        s_joined4 = igmp_joingroup_netif(netif, &group) == ERR_OK;
    }
#if LWIP_IPV6
    if (!s_joined6) {
        ip6_addr_t group;
        ip6addr_aton("ff02::fd", &group);
        ip6_addr_assign_zone(&group, IP6_MULTICAST, netif);
        s_joined6 = mld6_joingroup_netif(netif, &group) == ERR_OK;
    }
#endif
    return ESP_OK;
}

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_CONNECTED) {
#if LWIP_IPV6
        esp_netif_create_ip6_linklocal(app_sta_netif());
#endif
    } else if (base == IP_EVENT && id == IP_EVENT_GOT_IP6) {
        const ip_event_got_ip6_t *event = data;
        printf("APP ip6=" IPV6STR " index=%d\n", IPV62STR(event->ip6_info.ip), event->ip_index);
    }
}

static void status_extra(char *buf, size_t size)
{
    snprintf(buf, size,
             " coap_rx=%u coap_req=%u rtx_sent=%u rtx_recv=%u dup=%u obs_sent=%u obs_con=%u observers=%u"
             " mcast_rx=%u mcast_tx=%u giveups=%u rst_rx=%u sep=%u uploads=%u bad=%u evict=%u",
             c_rx, c_req, c_rtx_tx, c_rtx_rx, c_dup, c_obs, c_obs_con, s_observers, c_mcast_rx, c_mcast_tx, c_giveup,
             c_rst_rx, c_sep, c_uploads, c_bad, c_dedup_evict);
}

void app_main(void)
{
    s_boot_ms = now_ms();
    s_mid = esp_random();
    s_blob_crc = blob_crc(BLOB_BYTES);
    app_wifi_init(false);
    ESP_ERROR_CHECK(esp_event_handler_instance_register(WIFI_EVENT, WIFI_EVENT_STA_CONNECTED, on_event, NULL, NULL));
    ESP_ERROR_CHECK(esp_event_handler_instance_register(IP_EVENT, IP_EVENT_GOT_IP6, on_event, NULL, NULL));
    app_wifi_start();
    ESP_ERROR_CHECK(esp_netif_tcpip_exec(coap_start, NULL));
    app_status_start(5000, status_extra);
    app_wifi_wait_ip(-1);
    esp_netif_tcpip_exec(join_groups, NULL);
    printf("APP coap ready port=%d mcast4=%d mcast6=%d ipv6=%d blob_bytes=%u blob_crc=%08" PRIx32
           " obs_period_ms=%d obs_con_every=%d leisure_ms=%d client=%d\n",
           CONFIG_APP_COAP_PORT, s_joined4, s_joined6, LWIP_IPV6, BLOB_BYTES, s_blob_crc,
           CONFIG_APP_COAP_OBS_PERIOD_MS, CONFIG_APP_COAP_OBS_CON_EVERY, CONFIG_APP_COAP_LEISURE_MS,
           CLIENT_MODE);
#if CLIENT_MODE
    vTaskDelay(pdMS_TO_TICKS(CONFIG_APP_COAP_CLIENT_START_MS));
    esp_netif_tcpip_exec(client_start, NULL);
#endif
    /* Rejoin after reconnects (the groups normally survive on the netif). */
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(10000));
        if (app_wifi_has_ip()) esp_netif_tcpip_exec(join_groups, NULL);
    }
}

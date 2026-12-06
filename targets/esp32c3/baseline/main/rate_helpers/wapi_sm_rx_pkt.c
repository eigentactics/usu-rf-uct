/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *gWapiSm;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int wapi_process_packet_type(void *, uint8_t *, uint32_t);
extern int esp_wifi_deauthenticate_internal(unsigned);

static uint16_t read_be16(const uint8_t *p)
{
    return (uint16_t)(((unsigned)p[0] << 8) | p[1]);
}

int wapi_sm_rx_pkt(uint8_t *unused, uint8_t *pkt, uint32_t len)
{
    void *sm = gWapiSm;
    uint32_t key_mgmt;
    uint32_t state;
    unsigned prev_seq;
    unsigned seq;
    unsigned pkt_len;
    int ret = -1;

    (void)unused;

    if (sm == 0) {
        wifi_log(1, 4, 1, "WAPI: WAPI packet received when WAPI is disabled. Discarding.");
        goto finish;
    }

    __asm__ volatile ("lw %0, 380(%1)"
                      : "=r"(key_mgmt) : "r"(sm) : "memory");
    if (key_mgmt != 0x1000u && key_mgmt != 0x2000u) {
        wifi_log(1, 4, 1, "WAPI: WAPI packet received when not WAPI_PSK nor WAPI_CERT. key_mgmt: %d", key_mgmt);
        goto finish;
    }

    pkt_len = read_be16(pkt + 6);
    if (len < pkt_len || len <= 27u) {
        wifi_log(1, 4, 1, "WAPI: EAPOL frame payload size %u invalid (frame size %lu)", pkt_len, (unsigned long)len);
        goto finish;
    }

    seq = read_be16(pkt + 8);
    __asm__ volatile ("lhu %0, 368(%1)"
                      : "=r"(prev_seq) : "r"(sm) : "memory");
    if (seq < prev_seq)
        wifi_log(1, 4, 1, "WAPI: WAPI packet(%u) received with invalid SeqN(%u).", prev_seq, seq);

    seq = read_be16(pkt + 8);
    __asm__ volatile ("sh %0, 368(%1)"
                      : : "r"(seq), "r"(sm) : "memory");
    ret = wapi_process_packet_type(sm, pkt, len);

finish:
    /* The original loads state even on the null-state and success paths. */
    __asm__ volatile ("lw %0, 4(%1)"
                      : "=r"(state) : "r"(sm) : "memory");
    if (state > 2u && ret != 0)
        (void)esp_wifi_deauthenticate_internal(1);

    return ret;
}

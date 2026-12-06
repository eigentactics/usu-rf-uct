/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern void (*s_michael_mic_failure_cb)(uint32_t);

extern struct esf_buf *ppDequeueRxq_Locked(void);
extern void wDevCheckBlockError(struct esf_buf *);
extern uint32_t ppRxProtoProc(struct esf_buf *, uint8_t *);
extern struct esf_buf *ppRxFragmentProc(struct esf_buf *);
extern uint32_t is_fragmented_pkt(struct esf_buf *);
extern void ppRecycleRxPkt(struct esf_buf *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef void (*pp_rx_cb_t)(struct esf_buf *, int32_t rssi, uint32_t);

/* The RX control header at the start of each RX buffer's data. */
#define PP_RX_HDR_LEN 48u
#define PP_RX_STATUS_RX_CB0 UINT32_C(0x10000000)   /* deliver to rx_cb[0] */
#define PP_RX_STATUS_RX_CB1 UINT32_C(0x20000000)   /* deliver to rx_cb[1] */
/* RX header byte 47: rx_cb[0] frames are delivered only for these codes;
   PP_RX_CODE_MIC_FAILURE goes to the Michael MIC failure callback. */
#define PP_RX_CODE_OK 0u
#define PP_RX_CODE_MIC_FAILURE 245u
#define PP_RX_CODE_198 198u
/* TX descriptor word 0 bit 4 on an RX buffer: not a reassembly candidate. */
#define PP_RXDESC_NO_DEFRAG 16u

/* Drain the RX queue, delivering each frame to its RX callback or
   recycling it. */
uint32_t ppRxPkt(uint32_t arg)
{
    (void)arg;

    for (;;) {
        struct esf_buf *buf = ppDequeueRxq_Locked();
        if (buf == NULL)
            return 0;

        wDevCheckBlockError(buf);

        uint8_t *const hdr = buf->data;
        buf->desc->buf = hdr + PP_RX_HDR_LEN;

        uint32_t flags = buf->txdesc->word0;
        if (ppRxProtoProc(buf, hdr) != 0)
            goto recycle;

        if (flags & PP_RXDESC_NO_DEFRAG) {
            if (is_fragmented_pkt(buf) != 0)
                goto recycle;
        } else {
            buf = ppRxFragmentProc(buf);
            if (buf == NULL)
                continue;
        }

        uint32_t status = ((const uint32_t *)hdr)[0];
        uint32_t handler;

        if (status & PP_RX_STATUS_RX_CB0) {
            uint8_t code = hdr[47];
            if (code != PP_RX_CODE_OK && code != PP_RX_CODE_MIC_FAILURE &&
                code != PP_RX_CODE_198)
                goto recycle;

            handler = pTxRx->rx_cb[0];
            if (handler == 0)
                goto recycle;

            if (code == PP_RX_CODE_MIC_FAILURE) {
                void (*cb)(uint32_t) = s_michael_mic_failure_cb;
                if (cb != NULL)
                    cb((~((const uint32_t *)hdr)[2]) >> 31);
                else
                    wifi_log(6, 32, 1, "invalid micahel mic failure cb");
                goto recycle;
            }
        } else {
            if (!(status & PP_RX_STATUS_RX_CB1))
                goto recycle;

            handler = pTxRx->rx_cb[1];
            if (handler == 0)
                goto recycle;
        }

        int32_t rssi = *(const int8_t *)buf->data;
        ((pp_rx_cb_t)(uintptr_t)handler)(buf, rssi, 0);
        continue;

    recycle:
        ppRecycleRxPkt(buf);
    }
}

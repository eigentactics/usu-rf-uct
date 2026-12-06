/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/pp.h"
#include "pp/trc.h"

extern void *ppDequeueTxDone_Locked(void);
extern void ppProcTxCallback(void *buf, uint32_t arg);
extern void pp_coex_tx_release(void *buf);
extern void trc_onPPTxDone(void *node, void *buf);
extern void esf_buf_recycle(void *buf);
extern void pp_process_hmac_waiting_txq(void);
extern uint32_t pm_on_data_tx_done(uint32_t arg0, uint32_t arg1,
                                  uint32_t arg2);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

extern void *g_tx_done_cb_func;
extern uint8_t g_mesh_is_started;

typedef uint16_t pp_u16 __attribute__((__may_alias__));
typedef uint32_t pp_u32 __attribute__((__may_alias__));
typedef void (*pp_done_cb)(uint32_t, void *, void *, uint32_t);

static inline uint8_t pp_read8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static inline uint16_t pp_read16(const void *p)
{
    return *(const volatile pp_u16 *)p;
}

static inline uint32_t pp_read32(const void *p)
{
    return *(const volatile pp_u32 *)p;
}

static inline void pp_write16(void *p, uint16_t value)
{
    *(volatile pp_u16 *)p = value;
}

static inline void pp_write32(void *p, uint32_t value)
{
    *(volatile pp_u32 *)p = value;
}

static inline uint8_t *pp_read_ptr(const void *p)
{
    return (uint8_t *)(uintptr_t)pp_read32(p);
}

/* Retail reloads each field; the volatile views keep those accesses. */
#define EB(p)     ((volatile struct esf_buf *)(p))
#define TXDESC(p) ((volatile struct esf_txdesc *)EB(p)->txdesc)

uint32_t ppProcTxDone(void)
{
    uint32_t pm_arg0 = 0;
    uint32_t pm_arg1 = 0;
    uint32_t pm_arg2 = 0;
    uint32_t cb_status = 255;
    uint32_t process_waiting = 0;

    for (;;) {
        uint8_t *buf = ppDequeueTxDone_Locked();
        if (buf == 0)
            break;

        ppProcTxCallback(buf, 0);
        pp_coex_tx_release(buf);

        volatile struct esf_txdesc *info = TXDESC(buf);
        uint32_t flags = info->word0;

        if (flags & ESF_TXDESC_REPORT_DONE) {
            const volatile struct trc *node =
                (const volatile struct trc *)EB(buf)->trc;
            if (node != 0 && !(node->rc_flags & TRC_RC_DEFAULT)) {
                uint32_t status = info->word4;
                cb_status = PP_TXDESC_IFX(status);

                if (cb_status == 0) {
                    uint8_t result = info->tx_status;
                    pm_arg2 = 1;
                    if (result == 1) {
                        pm_arg0 = pp_read8(&g_mesh_is_started);
                        if (pm_arg0 == 0) {
                            pm_arg0 = 1;
                        } else {
                            /* A cipher is set (word 4 bits 11:8). */
                            pm_arg1 = (status & UINT32_C(0x00000f00)) != 0;
                            pm_arg2 = pm_arg0;
                        }
                    }
                }

                if ((flags & UINT32_C(0x00080008)) == 8u)
                    trc_onPPTxDone((void *)node, buf);
            }

            pp_done_cb cb = (pp_done_cb)g_tx_done_cb_func;
            if (cb != 0) {
                volatile struct esf_txdesc *cb_info = TXDESC(buf);
                volatile struct pp_lldesc *data_desc = EB(buf)->desc;
                uint32_t cb_flags = cb_info->word0;
                uint8_t *data = data_desc->buf;
                if (cb_flags & PP_TXDESC_PREFIXED)
                    data += 8;
                /* esp_wifi_internal_tx_done_cb_t(ifidx, data, data_len,
                   txStatus), esp_private/wifi.h. */
                uint32_t success = cb_info->tx_status == 1;
                cb(cb_status, data, buf + offsetof(struct esf_buf, len), success);
            }
        } else if (flags & ESF_TXDESC_TRIM_TAIL) {
            uint16_t len = EB(buf)->len;
            volatile struct pp_lldesc *desc = EB(buf)->desc_last;
            EB(buf)->len = (uint16_t)(len - 4u);

            uint32_t len_word = desc->ctrl;
            uint32_t keep_word = desc->ctrl;
            uint32_t desc_len = (len_word >> 12) & UINT32_C(0xfff);
            desc_len = (desc_len - 4u) & UINT32_C(0xfff);
            desc->ctrl = (keep_word & UINT32_C(0xff000fff)) | (desc_len << 12);
            info->word0 = flags & ~ESF_TXDESC_TRIM_TAIL;
            continue;
        } else if (EB(buf)->type == ESF_BUF_TYPE_HDR_ONLY) {
            wifi_log(6, 64, 3, "Ignore BAR free!");
            continue;
        }

        if (EB(buf)->type == ESF_BUF_TYPE_TX)
            process_waiting = 1;
        esf_buf_recycle(buf);
    }

    if (process_waiting)
        pp_process_hmac_waiting_txq();

    return pm_on_data_tx_done(pm_arg0, pm_arg1, pm_arg2);
}

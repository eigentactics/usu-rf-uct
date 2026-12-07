/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/wdev.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint32_t wdev_csi_len_align(void *);
extern void wdev_csi_rx_process(void *, uint32_t, uint32_t, uint32_t,
                                uint32_t, uint32_t);

/* Keep both copies as external calls, including the fixed-size copy. */
extern void *ctrl_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t ctrl_word __attribute__((__may_alias__));

static inline uint32_t ctrl_load_word(const void *p)
{
    return *(const ctrl_word *)p;
}

/* S3 (Xtensa): retail returns 1 on every exit, and wDev_ProcessRxSucData branches on it, so the Xtensa build
 * returns it (S3 port-glue audit L1). The RV32 body keeps its void prototype and sets a0 in asm. */
#ifndef __riscv
#define CTRL_FRAME_RESULT uint32_t
#else /* __riscv */
#define CTRL_FRAME_RESULT void
#endif /* __riscv */

CTRL_FRAME_RESULT wDev_IndicateCtrlFrame(void *arg0, uint32_t arg1,
                            uint32_t count, uint32_t arg3)
{
    (void)arg0;
    (void)arg1;
    (void)arg3;

    if (count != 1u) {
        wifi_log(6u, 32u, 2u, "rx control blocks=%d", count);
    } else {
        const uint8_t *desc =
            (const uint8_t *)(uintptr_t)ctrl_load_word(&wDevCtrl.rx_head);
        uint8_t *rx = (uint8_t *)(uintptr_t)ctrl_load_word(desc + offsetof(struct pp_lldesc, buf));
        const uint32_t csi_len = (uint16_t)wdev_csi_len_align(rx);

        if (csi_len == 0u)
            goto done;

        if (wDevCtrl.promis == 1u && (ctrl_load_word(rx) & UINT32_C(0x80000000)))
            goto done;

        uint32_t rx_len = (ctrl_load_word(desc + offsetof(struct pp_lldesc, ctrl)) & PP_LLDESC_LENGTH_MASK) >> PP_LLDESC_LENGTH_SHIFT;
        uint8_t *copy = g_osi_funcs_p->_wifi_malloc((size_t)(rx_len - csi_len));

        if (copy == NULL)
            goto done;

        rx = (uint8_t *)(uintptr_t)ctrl_load_word(desc + offsetof(struct pp_lldesc, buf));
        /* Rebuild wifi_pkt_rx_ctrl_t and the frame without the CSI bytes
           the hardware put ahead of its last word. */
        ctrl_memcpy(copy, rx, offsetof(struct wdev_rx_ctrl, sig_len_state));

        rx_len = (ctrl_load_word(desc + offsetof(struct pp_lldesc, ctrl)) & PP_LLDESC_LENGTH_MASK) >> PP_LLDESC_LENGTH_SHIFT;
        rx = (uint8_t *)(uintptr_t)ctrl_load_word(desc + offsetof(struct pp_lldesc, buf));
        ctrl_memcpy(copy + offsetof(struct wdev_rx_ctrl, sig_len_state),
                    rx + offsetof(struct wdev_rx_ctrl, sig_len_state) + csi_len,
                    (size_t)(rx_len - csi_len - offsetof(struct wdev_rx_ctrl, sig_len_state)));

        const uint32_t frame_len =
            ctrl_load_word(copy + offsetof(struct wdev_rx_ctrl, sig_len_state)) &
            WDEV_RX_CTRL_SIG_LEN_MASK;
        rx = (uint8_t *)(uintptr_t)ctrl_load_word(desc + offsetof(struct pp_lldesc, buf));
        wdev_csi_rx_process(rx + offsetof(struct wdev_rx_ctrl, sig_len_state), csi_len,
                            (uint32_t)(uintptr_t)copy,
                            (uint32_t)(uintptr_t)(copy + sizeof(struct wdev_rx_ctrl)),
                            frame_len, 0u);

        g_osi_funcs_p->_free(copy);
    }

done:
    /* The original sets a0 on every exit despite its void prototype. */
#ifndef __riscv
    return 1;
#else /* __riscv */
    __asm__ volatile ("li a0, 1" ::: "a0");
#endif /* __riscv */
}

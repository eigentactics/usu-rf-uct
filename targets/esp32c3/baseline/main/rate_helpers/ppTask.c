/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern void *g_intr_lock_mux;
extern void *xphyQueue;
extern void *s_wifi_queue;
extern void *pp_task_hdl;
extern void *s_pp_task_create_sem;
extern void *s_pp_task_del_sem;
extern void *g_net80211_tx_func;
extern void *g_config_func;
extern void *g_timer_func;
extern uint8_t pp_sig_cnt[33];

extern void ppProcessTxQ(uint8_t);
extern void pp_timer_do_process(uint32_t);
extern void ppProcessRxPktHdr(uint32_t);
extern void ppProcTxDone(uint32_t);
extern void ppRxPkt(void);
extern void ppResortTxAMPDU(uint8_t);
extern void lmacProcessTxTimeout(void);
extern void lmacProcessTxComplete(void);
extern void lmacProcessCollisions_task(void);
extern void wdevProcessRxSucDataAll(void);
extern void pm_on_tbtt(uint32_t);
extern void pm_on_tsf_timer(uint32_t);
extern void pm_on_beacon_rx(uint32_t, uint32_t, uint32_t, uint32_t);
extern void pp_default_event_handler(uint32_t, uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_gpio_debug(uint32_t, uint32_t);

typedef struct {
    uint32_t signal;
    uint32_t argument;
} PpEvent;

typedef int32_t (*OsiSemGive)(void *);
typedef int32_t (*OsiQueueReceive)(void *, PpEvent *, uint32_t);
typedef uint32_t (*OsiQueueCount)(void *);
typedef uint32_t (*OsiIntrLock)(void *);
typedef void (*OsiIntrUnlock)(void *, uint32_t);
typedef void (*OsiQueueDelete)(void *);
typedef uint32_t (*OsiTaskDelete)(void *);
typedef void (*PpCallback)(uint32_t);

#define OSI_FN(type, offset) ((type)g_osi_funcs_p[(offset) / 4u])

uint32_t ppTask(void)
{
    PpEvent event;
    int delete_pending = 0;

    OSI_FN(OsiSemGive, 64)(s_pp_task_create_sem);

    for (;;) {
        if (OSI_FN(OsiQueueReceive, 116)(xphyQueue, &event, UINT32_MAX) == 1) {
            if (event.signal <= 32u && event.signal != 13u) {
                uint32_t state = OSI_FN(OsiIntrLock, 40)(g_intr_lock_mux);
                --pp_sig_cnt[event.signal];
                OSI_FN(OsiIntrUnlock, 44)(g_intr_lock_mux, state);
            }

            switch (event.signal) {
            case 0:
            case 1:
            case 2:
            case 3:
                ppProcessTxQ((uint8_t)event.signal);
                break;
            case 4:
                ppProcessTxQ(4);
                break;
            case 5:
                ((PpCallback)g_net80211_tx_func)(5);
                break;
            case 6: {
                PpCallback callback = (PpCallback)g_config_func;
                if (callback != 0)
                    callback(event.argument);
                break;
            }
            case 7: {
                PpCallback callback = (PpCallback)g_timer_func;
                if (callback != 0)
                    callback(event.argument);
                break;
            }
            case 8:
                pp_timer_do_process(event.argument);
                break;
            case 13:
                ppProcessRxPktHdr(event.argument);
                break;
            case 14:
                wifi_log(6, 2048, 1, "wifi assert: %d", event.argument);
                for (;;) {
                }
            case 15:
                goto try_delete;
            case 16:
                ppProcTxDone(1);
                break;
            case 17:
                ppRxPkt();
                break;
            case 18:
                ppResortTxAMPDU((uint8_t)event.argument);
                break;
            case 19:
            case 20:
            case 21:
                break;
            case 22:
                lmacProcessTxTimeout();
                wifi_gpio_debug(10, 4);
                break;
            case 23:
                lmacProcessTxComplete();
                break;
            case 24:
                lmacProcessCollisions_task();
                wifi_gpio_debug(10, 4);
                break;
            case 25:
                wdevProcessRxSucDataAll();
                break;
            case 26:
                pm_on_tbtt(event.argument);
                break;
            case 27:
                pm_on_tsf_timer(event.argument);
                break;
            case 29:
                pm_on_beacon_rx(0, 0, 0, 1);
                break;
            default:
                pp_default_event_handler(event.signal, event.argument);
                break;
            }
        }

        if (!delete_pending)
            continue;

    try_delete:
        if (OSI_FN(OsiQueueCount, 120)(xphyQueue) != 0) {
            delete_pending = 1;
            continue;
        }

        if (s_pp_task_del_sem != 0)
            OSI_FN(OsiSemGive, 64)(s_pp_task_del_sem);

        OSI_FN(OsiQueueDelete, 380)(s_wifi_queue);
        pp_task_hdl = 0;
        s_wifi_queue = 0;
        return OSI_FN(OsiTaskDelete, 152)(0);
    }
}

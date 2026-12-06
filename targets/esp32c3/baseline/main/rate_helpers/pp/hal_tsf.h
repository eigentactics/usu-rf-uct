/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * ESP32-C3 Wi-Fi MAC TSF/TBTT timer block, as driven by libpp.a hal_tsf.o.
 *
 * ESP-IDF v6.1.1 components/soc/esp32c3 does not describe the Wi-Fi MAC, so
 * these names are ours. Each comes from the single-purpose retail accessor
 * that touches the register or bit, named after it. Indexed registers take
 * the TSF/TBTT index 0..3 that the tsf_hal_* accessors range-check; index 0
 * is the station (hal_*_sta_*) and index 1 the SoftAP (hal_disable_softap_tsf).
 * Bits no accessor names stay as literals at their use.
 */
#ifndef PP_HAL_TSF_H
#define PP_HAL_TSF_H

#include <stdint.h>

#include "mac_regs.h"

#define WIFI_TSF_NUM 4

/*
 * Counter access. tsf_hal_get_counter_value() sets READ(n), reads VALUE_LO/HI
 * and clears READ(n); tsf_hal_set_counter_value() writes LOAD_LO/HI and then
 * sets LOAD(n). tsf_hal_set_tbtt_start_time() sets TBTT_START_LOAD(n) after
 * writing TBTT_START.
 */
#define WIFI_TSF_CTRL_REG                 0x6003500cu
#define WIFI_TSF_CTRL_READ(n)             (UINT32_C(1) << (n))
#define WIFI_TSF_CTRL_LOAD(n)             (UINT32_C(0x10) << (n))
#define WIFI_TSF_CTRL_TBTT_START_LOAD(n)  (UINT32_C(0x100) << (n))
#define WIFI_TSF_LOAD_LO_REG              0x60035010u
#define WIFI_TSF_LOAD_HI_REG              0x60035014u
#define WIFI_TSF_VALUE_LO_REG             0x60035018u
#define WIFI_TSF_VALUE_HI_REG             0x6003501cu

/* tsf_hal_set_tbtt_start_time(): low 26 bits of the start time. */
#define WIFI_TSF_TBTT_START_REG           0x60035020u
#define WIFI_TSF_TBTT_START_MASK          0x03ffffffu

/*
 * Low 16 bits: tsf_hal_set_modem_wakeup_early_time() (also
 * hal_set_sta_light_sleep_wake_ahead_time()). Bit 25 enables
 * hal_timer_update_by_rtc().
 */
#define WIFI_TSF_WAKEUP_REG               0x60035024u
#define WIFI_TSF_WAKEUP_EARLY_TIME_MASK   0x0000ffffu
#define WIFI_TSF_WAKEUP_RTC_UPDATE        0x02000000u

/* Per-index configuration, stride 12. */
#define WIFI_TSF_CFG_REG(n)               (0x60035028u + 12u * (n))
#define WIFI_TSF_CFG_ENABLE               0x80000000u /* tsf_hal_is_tsf_enabled() */
#define WIFI_TSF_CFG_ENABLE_MASK          0x98000000u /* tsf_hal_set_tsf_enable/disable() */
#define WIFI_TSF_CFG_SOC_WAKEUP           0x20000000u /* tsf_hal_set_tbtt_soc_wakeup_*() */
#define WIFI_TSF_CFG_TBTT_ENABLE          0x04000000u /* tsf_hal_set_tbtt_enable/disable() */

/* Per-index; hal_is_sta_tsf_active() sets bit 0 of index 0. */
#define WIFI_TSF_CFG2_REG(n)              (0x6003502cu + 12u * (n))

/*
 * Per-index TBTT: interval in TU (1024 us) in bits 15:0
 * (tsf_hal_set/get_tbtt_interval()), early time in bits 31:16
 * (tsf_hal_set_tbtt_early_time()).
 */
#define WIFI_TSF_TBTT_REG(n)              (0x60035030u + 12u * (n))
#define WIFI_TSF_TBTT_INTERVAL_MASK       0x0000ffffu
#define WIFI_TSF_TBTT_EARLY_TIME_SHIFT    16
#define WIFI_TSF_TU_SHIFT                 10

/* hal_timer_update_by_rtc(): low 18 bits. */
#define WIFI_TSF_RTC_UPDATE_REG           0x60035058u
#define WIFI_TSF_RTC_UPDATE_MASK          0x0003ffffu

/* TSF timers 0..3, stride 8. */
#define WIFI_TSF_TIMER_CTRL_REG(t)        (0x6003505cu + 8u * (t))
#define WIFI_TSF_TIMER_ENABLE             0x80000000u /* tsf_hal_set_timer_enable/disable() */
#define WIFI_TSF_TIMER_SOC_WAKEUP         0x40000000u /* tsf_hal_set_timer_soc_wakeup_*() */
#define WIFI_TSF_TIMER_TARGET_REG(t)      (0x60035060u + 8u * (t)) /* tsf_hal_set_timer_target() */

/*
 * Interrupts. The *_intr_enable/disable accessors update the same bit in
 * INT_CLR and INT_ENA; hal_pwr_interrupt_get_event() reads INT_ST and
 * hal_pwr_interrupt_clr_event() writes INT_CLR.
 */
#define WIFI_TSF_INT_ENA_REG              0x60035110u
#define WIFI_TSF_INT_ST_REG               0x60035118u
#define WIFI_TSF_INT_CLR_REG              0x6003511cu
#define WIFI_TSF_INT_TBTT(n)              (UINT32_C(0x10) >> (n))
#define WIFI_TSF_INT_TIMER(t)             (UINT32_C(0x100) >> (t))

#endif

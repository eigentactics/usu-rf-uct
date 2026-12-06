/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * libpp.a wdev.o: the Wi-Fi device control block wDevCtrl.
 *
 * Retail wDevCtrl is a 56-byte, 4-byte-aligned .data object (nm -S 0x38).
 * Field names come from the single-purpose accessors noted inline and from
 * the log lines of wDev_Rxbuf_Init/Deinit; unknown ranges stay
 * reserved_<offset>. wdev_data_init() also publishes its address to the ROM
 * as wDevCtrl_ptr, so the ROM may touch fields that libpp does not.
 */
#ifndef PP_WDEV_H
#define PP_WDEV_H

#include <stddef.h>
#include <stdint.h>

#include "lldesc.h"

/*
 * wdev_set/get_promis_filter() copy the 4-byte wifi_promiscuous_filter_t
 * to and from promis_filter. Bit values are ESP-IDF v6.1.1
 * WIFI_PROMIS_FILTER_MASK_* (esp_wifi_types_generic.h).
 */
#define WDEV_PROMIS_FILTER_MGMT       0x01u
#define WDEV_PROMIS_FILTER_CTRL       0x02u
#define WDEV_PROMIS_FILTER_DATA       0x04u
#define WDEV_PROMIS_FILTER_MISC       0x08u
#define WDEV_PROMIS_FILTER_DATA_MPDU  0x10u
#define WDEV_PROMIS_FILTER_DATA_AMPDU 0x20u

struct wdev_ctrl {
    /* RX descriptor list. mac_rxbuf_init() loads rx_head into the MAC's
       RX descriptor base; wDev_DiscardFrame() advances it past a frame and
       wDev_AppendRxBlocks() links returned descriptors after rx_tail. */
    struct pp_lldesc *rx_head;
    struct pp_lldesc *rx_tail;
    /* The descriptor array wDev_Rxbuf_Init() allocates ("Failed to init rx
       desc space") and wDev_Rxbuf_Deinit() frees. */
    struct pp_lldesc *rx_desc_space;
    uint8_t reserved_0c[0x1c - 0x0c];
    /* Per-interface bit set of installed crypto key entries:
       wDev_Insert_KeyEntry() sets the entry's bit for interface 0 or 1,
       wDev_Crypto_Disable() clears an interface's word and
       wDev_remove_KeyEntry() clears the bit in words 0, 1 and 3. */
    uint32_t key_entry_mask[4];
    /* wDev_SetCurChannel(): the primary and secondary channel bytes. The RX
       path packs them into the rx_ctrl byte at +10 and the RX buffer's
       metadata. */
    uint8_t channel;
    uint8_t second_channel;
    /* Added to the hardware RSSI by rcUpdateRxDone()/rcUpdateTxDone() and
       subtracted again by ic_get_rssi(); libpp never writes it. */
    uint8_t rssi_offset;
    /* wDev_GetNoiseFloor(); pm_noise_check() stores the measured value. */
    uint8_t noise_floor;
    /* wdev_set_promis(): 1 while the sniffer is enabled. */
    uint8_t promis;
    /* Bit per interface set and cleared by ic_set_vif(); read by
       ic_interface_enabled(). */
    uint8_t ifx_enabled;
    uint8_t reserved_32[2];
    /* wifi_promiscuous_filter_t.filter_mask, WDEV_PROMIS_FILTER_*. */
    uint32_t promis_filter;
};

_Static_assert(offsetof(struct wdev_ctrl, rx_head) == 0x00, "rx_head");
_Static_assert(offsetof(struct wdev_ctrl, rx_tail) == 0x04, "rx_tail");
_Static_assert(offsetof(struct wdev_ctrl, rx_desc_space) == 0x08, "rx_desc_space");
_Static_assert(offsetof(struct wdev_ctrl, key_entry_mask) == 0x1c, "key_entry_mask");
_Static_assert(offsetof(struct wdev_ctrl, channel) == 0x2c, "channel");
_Static_assert(offsetof(struct wdev_ctrl, second_channel) == 0x2d, "second_channel");
_Static_assert(offsetof(struct wdev_ctrl, rssi_offset) == 0x2e, "rssi_offset");
_Static_assert(offsetof(struct wdev_ctrl, noise_floor) == 0x2f, "noise_floor");
_Static_assert(offsetof(struct wdev_ctrl, promis) == 0x30, "promis");
_Static_assert(offsetof(struct wdev_ctrl, ifx_enabled) == 0x31, "ifx_enabled");
_Static_assert(offsetof(struct wdev_ctrl, promis_filter) == 0x34, "promis_filter");
_Static_assert(sizeof(struct wdev_ctrl) == 56, "retail wDevCtrl size");
_Static_assert(_Alignof(struct wdev_ctrl) == 4, "retail wDevCtrl alignment");

extern struct wdev_ctrl wDevCtrl;

/*
 * The header at the start of every RX buffer: ESP-IDF's wifi_pkt_rx_ctrl_t
 * (components/esp_wifi/include/local/esp_wifi_types_native.h, the
 * ESP32-C3 layout, 48 bytes), followed by the frame (the payload of
 * wifi_promiscuous_pkt_t). Only the last word is named here: its bits 11:0
 * are sig_len, the frame length including the FCS, and its top byte
 * rx_state. When the hardware captured CSI, the CSI data sits at +44 of the
 * hardware buffer, ahead of that word (wDev_IndicateCtrlFrame() moves it
 * out before handing the frame on).
 */
struct wdev_rx_ctrl {
    uint32_t word0;              /* rssi:8, rate:5, :1, sig_mode:2, :16 */
    uint32_t word1;              /* mcs:7, cwb:1, :16, ..., aggregation (bit 27), ... */
    uint32_t word2;              /* :8, ampdu_cnt:8, channel:4, secondary_channel:4 */
    uint32_t timestamp;          /* local receive time, microseconds */
    uint8_t reserved_16[44 - 16];
    uint32_t sig_len_state;
};

#define WDEV_RX_CTRL_SIG_LEN_MASK 0x00000fffu
/* wifi_pkt_rx_ctrl_t.rate, bits 12:8 of word 0: 0x0b is the 6 Mbit/s OFDM
   rate code (ppRxProtoProc() divides a beacon's length by it). */
#define WDEV_RX_CTRL_RATE_MASK    0x00001f00u
#define WDEV_RX_CTRL_RATE_6M      0x00000b00u
/* wifi_pkt_rx_ctrl_t.sig_mode, bits 15:14 of word 0: 1 is 802.11n HT. */
#define WDEV_RX_CTRL_SIG_MODE_MASK 0x0000c000u
#define WDEV_RX_CTRL_SIG_MODE_HT   0x00004000u
/* Word 0 bits 28 and 29 (reserved in wifi_pkt_rx_ctrl_t): the frame matched
   the station (interface 0) or SoftAP (interface 1) address.
   wDev_ProcessRxSucData() delivers a frame only for an enabled interface
   whose bit is set and sets the station bit on beacons and the SoftAP bit
   on probe requests; ppRxProtoProc() takes the interface from them
   (neither or both: no interface); wDev_IndicateAmpdu() hands a subframe
   to lmacRxDone() only with one of them. */
#define WDEV_RX_CTRL_MATCH_STA     0x10000000u
#define WDEV_RX_CTRL_MATCH_AP      0x20000000u
#define WDEV_RX_CTRL_MATCH_MASK    0x30000000u
/* wifi_pkt_rx_ctrl_t.aggregation, word 1 bit 27: an A-MPDU. */
#define WDEV_RX_CTRL_AGGREGATION   0x08000000u
/* Byte 2 of word 2: channel (bits 3:0) and secondary_channel (7:4). */
#define WDEV_RX_CTRL_CHANNEL_BYTE  10u

/*
 * The receive record an RX esf_buf carries where a TX buffer has its
 * esf_txdesc (esf_buf +44). wDev_IndicateFrame() and wDev_IndicateAmpdu()
 * fill it: the receive time (wifi_pkt_rx_ctrl_t.timestamp) and wDevCtrl's
 * channel bytes, and in `flags` WDEV_RX_INFO_AMPDU for an A-MPDU subframe
 * and the descriptor-count bits. ppRxFragmentProc() ages a cached
 * fragment from `timestamp`; ppRxProtoProc() passes it to
 * pm_on_beacon_rx() and ignores beacons with WDEV_RX_INFO_AMPDU.
 */
struct wdev_rx_info {
    uint32_t flags;
    uint32_t timestamp;
    uint8_t channel;
    uint8_t second_channel;
};

#define WDEV_RX_INFO_AMPDU       0x00000010u
#define WDEV_RX_INFO_MULTI_DESC  0x00000080u /* the frame spanned RX descriptors */
#define WDEV_RX_INFO_SINGLE_DESC 0x00000100u

_Static_assert(offsetof(struct wdev_rx_info, timestamp) == 4, "timestamp");
_Static_assert(offsetof(struct wdev_rx_info, channel) == 8, "channel");
_Static_assert(offsetof(struct wdev_rx_info, second_channel) == 9, "second_channel");

_Static_assert(offsetof(struct wdev_rx_ctrl, word1) == 4, "word1");
_Static_assert(offsetof(struct wdev_rx_ctrl, word2) == 8, "word2");
_Static_assert(offsetof(struct wdev_rx_ctrl, timestamp) == 12, "timestamp");
_Static_assert(offsetof(struct wdev_rx_ctrl, sig_len_state) == 44, "sig_len word");
_Static_assert(sizeof(struct wdev_rx_ctrl) == 48, "wifi_pkt_rx_ctrl_t on ESP32-C3");

/*
 * wDevMacSleep (116 bytes): the MAC state wdev_mac_sleep() saves and
 * wdev_mac_wakeup() restores.
 */
struct wdev_mac_sleep {
    /* wdev_mac_sleep(): wdev_is_data_in_rxlist() was true, so the MAC was
       left running; the next wdev_mac_wakeup() only clears it. */
    uint8_t rx_pending;
    /* Set by wdev_mac_sleep() once the registers are saved; cleared by
       wdev_mac_wakeup(). */
    uint8_t sleeping;
    uint8_t reserved_2[2];
    /* 0xcd0-byte register save area (wdev_mac_sleep_init: "Allocate MAC
       register memory"), passed to wdev_mac_reg_store/load(). */
    void *reg_buf;
    /* hal_disable_mac()'s a0 and wDevCtrl.rx_head at sleep; wakeup passes
       both back to hal_enable_mac(). */
    uint32_t mac_state;
    uint32_t rx_head;
    /* wdev_mac_special_reg_store/load(): hal_beacon_ie_crc_get/set(), then
       the three per-entry words hal_ba_session_store/restore() save for
       each valid RX block-ack agreement. */
    uint32_t beacon_ie_crc;
    uint32_t ba_session[3][8];
};

_Static_assert(offsetof(struct wdev_mac_sleep, sleeping) == 1, "sleeping");
_Static_assert(offsetof(struct wdev_mac_sleep, reg_buf) == 4, "reg_buf");
_Static_assert(offsetof(struct wdev_mac_sleep, mac_state) == 8, "mac_state");
_Static_assert(offsetof(struct wdev_mac_sleep, rx_head) == 12, "rx_head");
_Static_assert(offsetof(struct wdev_mac_sleep, beacon_ie_crc) == 16, "beacon_ie_crc");
_Static_assert(offsetof(struct wdev_mac_sleep, ba_session) == 20, "ba_session");
_Static_assert(sizeof(struct wdev_mac_sleep) == 116, "retail wDevMacSleep size");
_Static_assert(_Alignof(struct wdev_mac_sleep) == 4, "retail wDevMacSleep alignment");

extern struct wdev_mac_sleep wDevMacSleep;

/*
 * s_record_list: three RX descriptor-list snapshots taken by
 * wdev_record_rx_linked_list(index) — 0 and 1 around the list append in
 * wDev_AppendRxBlocks(), 2 when wdev_dump_rx_linked_list() logs them all.
 * MAC registers without a named accessor keep their offset in the name.
 */
struct wdev_rx_record {
    uint32_t time;          /* low word of _esp_timer_get_time() */
    uint32_t dscr_base;     /* WIFI_MAC_RX_DSCR_BASE_REG */
    uint32_t dscr_last;     /* WIFI_MAC_RX_DSCR_LAST_REG */
    uint32_t dscr_next;     /* WIFI_MAC_RX_DSCR_NEXT_REG */
    uint32_t mac_reg_098;   /* 0x60033098 */
    uint32_t mac_reg_094;   /* 0x60033094 */
    uint32_t rx_head;       /* wDevCtrl.rx_head */
    uint32_t rx_tail;       /* wDevCtrl.rx_tail */
    uint32_t rx_tail_next;  /* wDevCtrl.rx_tail->next */
    uint32_t mac_reg_318;   /* 0x60033318 */
    uint32_t mac_reg_320;   /* 0x60033320 */
};

#define WDEV_RX_RECORD_NUM 3

_Static_assert(offsetof(struct wdev_rx_record, rx_head) == 24, "rx_head");
_Static_assert(offsetof(struct wdev_rx_record, mac_reg_318) == 36, "mac_reg_318");
_Static_assert(sizeof(struct wdev_rx_record) == 44, "record stride");
_Static_assert(WDEV_RX_RECORD_NUM * sizeof(struct wdev_rx_record) == 132,
               "retail s_record_list size");

extern struct wdev_rx_record s_record_list[WDEV_RX_RECORD_NUM];

/*
 * The MAC register banks wdev_mac_reg_store() saves into, and
 * wdev_mac_reg_load() restores from, wDevMacSleep.reg_buf: each bank's
 * first register and its length in words, packed back to back. The lengths
 * add up to the 0xcd0-byte area wdev_mac_sleep_init() allocates.
 */
#define WDEV_MAC_BANK0_REG    0x60033000u
#define WDEV_MAC_BANK0_WORDS  172u
#define WDEV_MAC_BANK1_REG    0x60033400u
#define WDEV_MAC_BANK1_WORDS  20u
#define WDEV_MAC_BANK2_REG    0x60033800u
#define WDEV_MAC_BANK2_WORDS  17u
#define WDEV_MAC_BANK3_REG    0x60033c00u
#define WDEV_MAC_BANK3_WORDS  107u
#define WDEV_MAC_BANK4_REG    0x60034000u
#define WDEV_MAC_BANK4_WORDS  254u
#define WDEV_MAC_BANK5_REG    0x60034400u
#define WDEV_MAC_BANK5_WORDS  250u
/* Byte offset of each bank in the save area. */
#define WDEV_MAC_BANK1_OFF (4u * WDEV_MAC_BANK0_WORDS)
#define WDEV_MAC_BANK2_OFF (WDEV_MAC_BANK1_OFF + 4u * WDEV_MAC_BANK1_WORDS)
#define WDEV_MAC_BANK3_OFF (WDEV_MAC_BANK2_OFF + 4u * WDEV_MAC_BANK2_WORDS)
#define WDEV_MAC_BANK4_OFF (WDEV_MAC_BANK3_OFF + 4u * WDEV_MAC_BANK3_WORDS)
#define WDEV_MAC_BANK5_OFF (WDEV_MAC_BANK4_OFF + 4u * WDEV_MAC_BANK4_WORDS)
#define WDEV_MAC_REG_SAVE_SIZE (WDEV_MAC_BANK5_OFF + 4u * WDEV_MAC_BANK5_WORDS)

_Static_assert(WDEV_MAC_BANK1_OFF == 688u, "bank 1 offset");
_Static_assert(WDEV_MAC_BANK5_OFF == 2280u, "bank 5 offset");
_Static_assert(WDEV_MAC_REG_SAVE_SIZE == 0xcd0u, "MAC register save area");

#endif

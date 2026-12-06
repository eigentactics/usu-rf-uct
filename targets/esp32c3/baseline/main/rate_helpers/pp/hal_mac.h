/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * ESP32-C3 Wi-Fi MAC registers driven by libpp.a hal_mac.o, hal_mac_rx.o,
 * hal_crypto.o and hal_ampdu.o.
 *
 * ESP-IDF v6.1.1 components/soc/esp32c3 does not describe the Wi-Fi MAC, so
 * these names are ours. Each is named after the single-purpose retail
 * accessor that touches it, or after the retail log line that prints the
 * field; registers and bits without such evidence stay literal at their use.
 */
#ifndef PP_HAL_MAC_H
#define PP_HAL_MAC_H

#include <stddef.h>
#include <stdint.h>

#include "mac_regs.h"

/*
 * Station/SoftAP BSSID filters (hal_mac_set_bssid/hal_mac_clr_bssid),
 * stride 8. MASK_HI bit 16 enables the entry.
 */
#define WIFI_MAC_BSSID_LO_REG(i)          (0x60033000u + 8u * (i))
#define WIFI_MAC_BSSID_HI_REG(i)          (0x60033004u + 8u * (i))
#define WIFI_MAC_BSSID_MASK_LO_REG(i)     (0x60033020u + 8u * (i))
#define WIFI_MAC_BSSID_MASK_HI_REG(i)     (0x60033024u + 8u * (i))
#define WIFI_MAC_BSSID_ENABLE             0x00010000u

/*
 * Station/SoftAP own-address filters (hal_mac_set_addr), the same layout
 * as the BSSID filters 0x40 above: the address, an all-ones mask, and
 * MASK_HI bit 16 to enable the entry.
 */
#define WIFI_MAC_ADDR_LO_REG(i)           (0x60033040u + 8u * (i))
#define WIFI_MAC_ADDR_HI_REG(i)           (0x60033044u + 8u * (i))
#define WIFI_MAC_ADDR_MASK_LO_REG(i)      (0x60033060u + 8u * (i))
#define WIFI_MAC_ADDR_MASK_HI_REG(i)      (0x60033064u + 8u * (i))
#define WIFI_MAC_ADDR_ENABLE              0x00010000u
/* RX DMA. CTRL bit 31: hal_mac_rx_enable/disable; bit 0: hal_mac_rx_set/is_dscr_reload. */
#define WIFI_MAC_RX_CTRL_REG              0x60033084u
#define WIFI_MAC_RX_CTRL_ENABLE           0x80000000u
#define WIFI_MAC_RX_CTRL_DSCR_RELOAD      0x00000001u
#define WIFI_MAC_RX_DSCR_BASE_REG         0x60033088u /* hal_mac_rx_set_base() */
#define WIFI_MAC_RX_DSCR_NEXT_REG         0x6003308cu /* hal_mac_rx_read_rxdscrnext() */
#define WIFI_MAC_RX_DSCR_LAST_REG         0x60033090u /* hal_mac_rx_read_rxdscrlast() */
#define WIFI_MAC_RX_END_STATE_REG         0x600330a8u /* hal_mac_rx_get_end_state(): bits 7:0 */
#define WIFI_MAC_RX_END_STATE_MASK        0x000000ffu

/*
 * Bits 31:20 complete the RX descriptor addresses: mac_rxbuf_init() writes
 * 0x3fc there (the ESP32-C3 internal-SRAM data-bus prefix) and
 * hal_mac_rx_get_last_dscr() ORs them into WIFI_MAC_RX_DSCR_LAST_REG.
 */
#define WIFI_MAC_RX_DSCR_ADDR_HI_REG      0x60033c64u
#define WIFI_MAC_RX_DSCR_ADDR_HI_MASK     0xfff00000u

/* MAC interrupts: hal_mac_interrupt_get_event() / hal_mac_interrupt_clr_event(). */
/* Interrupt enable: hal_init() programs it after clearing every pending
   interrupt, hal_disable_mac() returns it and writes 0, hal_enable_mac()
   restores the saved value and hal_deinit() clears it. Bit 15 is the one
   hal_enable/disable_sta_beacon_filter() toggle; bit 2 is the one
   hal_sniffer_rx_set_promis(0, ...) sets or clears (hal_init()'s mask
   leaves it clear). librftest.a uses the same ENA/ST/CLR triple: tx_a_frame()
   sets ENA bit 1, clears it in CLR and polls ST bit 1; tx_data_frame() does
   the same with bit 7. This is the only name for 0x60033c34. */
#define WIFI_MAC_INT_ENA_REG              0x60033c34u
#define WIFI_MAC_INT_ENA_BEACON_FILTER    0x00008000u
#define WIFI_MAC_INT_ST_REG               0x60033c3cu
#define WIFI_MAC_INT_CLR_REG              0x60033c40u
#define WIFI_MAC_INT_WATCHDOG             0x00000800u /* hal_mac_interrupt_clr_watchdog() */

/*
 * Crypto engine. CTRL is per interface (0 or 1, hal_crypto_enable's first
 * argument); bit 17 is read by hal_crypto_mgmt_rx_enabled(). KEY_VALID
 * holds one bit per key entry (hal_crypto_is_key_valid(),
 * hal_crypto_set/clr_key_entry()).
 */
#define WIFI_MAC_CRYPTO_CTRL_REG(ifx)     (0x60033800u + 4u * (ifx))
#define WIFI_MAC_CRYPTO_CTRL_MGMT_RX      0x00020000u
#define WIFI_MAC_CRYPTO_CFG_REG           0x60033810u
#define WIFI_MAC_CRYPTO_KEY_VALID_REG     0x60033814u

/*
 * Key entries, 40 bytes each: two words of entry parameters
 * (hal_crypto_get_key_entry() unpacks them) then up to 32 bytes of key.
 */
#define WIFI_MAC_CRYPTO_KEY_ENTRY_SIZE    40u
#define WIFI_MAC_CRYPTO_KEY_ENTRY_REG(i)  (0x60034400u + WIFI_MAC_CRYPTO_KEY_ENTRY_SIZE * (i))
#define WIFI_MAC_CRYPTO_KEY_WORD0_OFF     0u
#define WIFI_MAC_CRYPTO_KEY_WORD1_OFF     4u
#define WIFI_MAC_CRYPTO_KEY_DATA_OFF      8u

/*
 * RX block-ack agreements, 36 bytes each, at descending addresses from
 * entry 0. Field names follow the hal_agreement_add_rx_ba() log line
 * "<ba-add>idx:%d (ifx:%d, <mac>), tid:%d, ssn:%d, winSize:%d".
 */
#define WIFI_MAC_RX_BA_NUM                8
#define WIFI_MAC_RX_BA_STRIDE             36u
#define WIFI_MAC_RX_BA_BASE               0x60033274u
#define WIFI_MAC_RX_BA_CTRL_OFF           0u  /* bit 31 valid, tid in bits 15:12 */
#define WIFI_MAC_RX_BA_ADDR_HI_OFF        4u  /* mac[4..5], ifx in bits 17:16 */
#define WIFI_MAC_RX_BA_ADDR_LO_OFF        8u  /* mac[0..3] */
#define WIFI_MAC_RX_BA_SSN_OFF            12u /* ssn in bits 11:0, winSize in 19:13 */
#define WIFI_MAC_RX_BA_BITMAP_LO_OFF      16u
#define WIFI_MAC_RX_BA_BITMAP_HI_OFF      20u
#define WIFI_MAC_RX_BA_VALID              0x80000000u
#define WIFI_MAC_RX_BA_TID_SHIFT          12
#define WIFI_MAC_RX_BA_TID_MASK           0x0000f000u
#define WIFI_MAC_RX_BA_IFX_SHIFT          16
#define WIFI_MAC_RX_BA_IFX_MASK           0x00030000u
#define WIFI_MAC_RX_BA_SSN_MASK           0x00000fffu
#define WIFI_MAC_RX_BA_WINSIZE_SHIFT      13
#define WIFI_MAC_RX_BA_WINSIZE_MASK       0x000fe000u

/*
 * Per-queue TX register banks, indexed by the hardware TX queue that the
 * mac_tx_set_* functions read from their context (+4); queue 0 is the
 * default each mac_common.o *AddrGet() accessor returns out of range.
 * The names are those accessors': Plcp0AddrGet, ConfAddrGet (stride 8)
 * and Plcp1AddrGet, HTsigAddrGet, HT40LenAddrGet, DurAddrGet (stride 76).
 * PMD is named after hal_mac_get_txq_pmd(), which also reads the CBW40
 * field hal_mac_tx_is_cbw40() tests.
 */
#define WIFI_MAC_TXQ_PLCP0_REG(q)         (0x60033d08u - 8u * (q))
#define WIFI_MAC_TXQ_CONF_REG(q)          (0x60033d04u - 8u * (q))
#define WIFI_MAC_TXQ_STRIDE               76u
#define WIFI_MAC_TXQ_PLCP1_REG(q)         (0x600342f8u - WIFI_MAC_TXQ_STRIDE * (q))
#define WIFI_MAC_TXQ_HTSIG_REG(q)         (0x60034300u - WIFI_MAC_TXQ_STRIDE * (q))
#define WIFI_MAC_TXQ_HT40LEN_REG(q)       (0x60034310u - WIFI_MAC_TXQ_STRIDE * (q))
/* mac_tx_set_plcp2() (bit 4); mac_tx_set_plcp1() puts the rate code in bits
   13:6, mac_tx_set_txop_q() the TXOP limit and queue in bits 27:24/29:28 and
   mac_tx_set_htsig() the A-MPDU state in bits 23:22. */
#define WIFI_MAC_TXQ_PLCP2_REG(q)         (0x60034314u - WIFI_MAC_TXQ_STRIDE * (q))
#define WIFI_MAC_TXQ_DUR_REG(q)           (0x60034318u - WIFI_MAC_TXQ_STRIDE * (q))
#define WIFI_MAC_TXQ_PMD_REG(q)           (0x60034320u - WIFI_MAC_TXQ_STRIDE * (q))
#define WIFI_MAC_TXQ_PMD_CBW40_SHIFT      25
#define WIFI_MAC_TXQ_PMD_CBW40_MASK       0x06000000u

/* Queue state and clear registers used by hal_mac_{get,clr}_txq_state(). */
#define WIFI_MAC_TXQ_STATE_REG             0x60033ca8u
#define WIFI_MAC_TXQ_STATE_QUEUED_MASK     0x000007ffu
#define WIFI_MAC_TXQ_STATE_RETRY_SHIFT     16
#define WIFI_MAC_TXQ_STATE_RETRY_MASK      0x00ff0000u
#define WIFI_MAC_TXQ_COMPLETE_STATE_REG    0x60033cb0u
#define WIFI_MAC_TXQ_COMPLETE_STATE_MASK   0x0000000fu
#define WIFI_MAC_TXQ_STATE_CLR_REG         0x60033ca4u
#define WIFI_MAC_TXQ_COMPLETE_CLR_REG      0x60033cacu

/* PLCP0 bits controlled by the dedicated queue accessors. */
#define WIFI_MAC_TXQ_ENABLE                0x80000000u
#define WIFI_MAC_TXQ_VALID                 0x40000000u
#define WIFI_MAC_TXQ_VALID_SHIFT           30

/* CCA mode field written by hal_mac_tx_set_cca(). */
#define WIFI_MAC_TX_CCA_REG                0x60033c50u
#define WIFI_MAC_TX_CCA_SHIFT              30
#define WIFI_MAC_TX_CCA_MASK               0xc0000000u

/* Completed TX block-ack result, one bank per hardware queue. */
#define WIFI_MAC_TXQ_BA_STATUS_REG(q)      (0x60034334u - WIFI_MAC_TXQ_STRIDE * (q))
#define WIFI_MAC_TXQ_BA_BITMAP_LO_REG(q)   (0x60034328u - WIFI_MAC_TXQ_STRIDE * (q))
#define WIFI_MAC_TXQ_BA_BITMAP_HI_REG(q)   (0x60034324u - WIFI_MAC_TXQ_STRIDE * (q))
#define WIFI_MAC_TXQ_BA_TID_SHIFT          12
#define WIFI_MAC_TXQ_BA_TID_MASK           0x0000f000u
#define WIFI_MAC_TXQ_BA_SEQUENCE_MASK      0x00000fffu

struct hal_mac_blockack {
    uint8_t tid;
    uint8_t reserved_1;
    uint16_t sequence;
    uint32_t bitmap_lo;
    uint32_t bitmap_hi;
};

_Static_assert(offsetof(struct hal_mac_blockack, sequence) == 2, "BA sequence");
_Static_assert(offsetof(struct hal_mac_blockack, bitmap_lo) == 4, "BA bitmap_lo");
_Static_assert(offsetof(struct hal_mac_blockack, bitmap_hi) == 8, "BA bitmap_hi");
_Static_assert(sizeof(struct hal_mac_blockack) == 12, "TX block-ack result");

/* hal_mac_rate_autoack_init(): per-rate automatic ACK timing defaults. */
#define WIFI_MAC_RATE_AUTOACK_11N_REG      0x60033418u
#define WIFI_MAC_RATE_AUTOACK_11B_REG      0x6003340cu

/*
 * mac_last_rxbuf_init(): six frame-match rules, each a control word, a
 * match value and a mask. The control word's low byte is the byte offset
 * the rule compares within the LLC/SNAP payload, which the programmed
 * values bear out: offset 6 (the SNAP EtherType) with 0x0806 (ARP) and
 * 0x888e (EAPOL), offset 28 (8 + a 20-byte IPv4 header: the UDP ports)
 * with ports 67/68 in both directions (DHCP), and offset 17 (8 + 9: the
 * IPv4 protocol) with 1 (ICMP); the values are stored byte-swapped.
 * RULE_EN gets bits 13:8 and 6:1 set, two per rule.
 */
#define WIFI_MAC_LAST_RXBUF_RULE_NUM       6
#define WIFI_MAC_LAST_RXBUF_RULE_EN_REG    0x6003311cu
#define WIFI_MAC_LAST_RXBUF_RULE_CTRL_REG(i)  (0x60033120u + 4u * (i))
#define WIFI_MAC_LAST_RXBUF_RULE_VALUE_REG(i) (0x6003313cu + 4u * (i))
#define WIFI_MAC_LAST_RXBUF_RULE_MASK_REG(i)  (0x60033158u + 4u * (i))

#endif

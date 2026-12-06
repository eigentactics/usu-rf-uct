/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Retail returns the address of llc_hci.o's .rodata.llc_hci_command_handler_tab: 19 entries of
 * {opcode, handler}, whose handler words carry R_RISCV_32 relocations to the hci_*_cmd_handler
 * bodies (the same 152 bytes and relocations as btdm_flash_data_llc_hci.c's copy). Bug #57
 * (evidence/rom-override-02): an earlier copy kept a raw image of the section without
 * those relocations, so every handler slot was NULL. The RV32 oracle, which grades the returned
 * address, passed; retail runs this body from ROM, so no board run had reached it until the
 * C3_ROM_OVERRIDE_BT image, which hung on the first connection-handle HCI command
 * (HCI_Read_Remote_Version_Information, opcode 0x041d). */
extern void hci_disconnect_cmd_handler(void);
extern void hci_le_con_upd_cmd_handler(void);
extern void hci_le_ltk_req_neg_reply_cmd_handler(void);
extern void hci_le_ltk_req_reply_cmd_handler(void);
extern void hci_le_rd_chnl_map_cmd_handler(void);
extern void hci_le_rd_phy_cmd_handler(void);
extern void hci_le_rd_rem_feats_cmd_handler(void);
extern void hci_le_rem_con_param_req_neg_reply_cmd_handler(void);
extern void hci_le_rem_con_param_req_reply_cmd_handler(void);
extern void hci_le_set_data_len_cmd_handler(void);
extern void hci_le_set_phy_cmd_handler(void);
extern void hci_le_start_enc_cmd_handler(void);
extern void hci_rd_auth_payl_to_cmd_handler(void);
extern void hci_rd_rem_ver_info_cmd_handler(void);
extern void hci_rd_rssi_cmd_handler(void);
extern void hci_rd_tx_pwr_lvl_cmd_handler(void);
extern void hci_vs_set_pref_slave_evt_dur_cmd_handler(void);
extern void hci_vs_set_pref_slave_latency_cmd_handler(void);
extern void hci_wr_auth_payl_to_cmd_handler(void);

struct llc_hci_command_handler_tab_layout {
    uint8_t b0[4];
    void *p4;
    uint8_t b8[4];
    void *p12;
    uint8_t b16[4];
    void *p20;
    uint8_t b24[4];
    void *p28;
    uint8_t b32[4];
    void *p36;
    uint8_t b40[4];
    void *p44;
    uint8_t b48[4];
    void *p52;
    uint8_t b56[4];
    void *p60;
    uint8_t b64[4];
    void *p68;
    uint8_t b72[4];
    void *p76;
    uint8_t b80[4];
    void *p84;
    uint8_t b88[4];
    void *p92;
    uint8_t b96[4];
    void *p100;
    uint8_t b104[4];
    void *p108;
    uint8_t b112[4];
    void *p116;
    uint8_t b120[4];
    void *p124;
    uint8_t b128[4];
    void *p132;
    uint8_t b136[4];
    void *p140;
    uint8_t b144[4];
    void *p148;
};
_Static_assert(sizeof(struct llc_hci_command_handler_tab_layout) == 152, "llc_hci_command_handler_tab size");
__attribute__((aligned(4)))
static const struct llc_hci_command_handler_tab_layout llc_hci_command_handler_tab = {
    {
        0x06, 0x04, 0x00, 0x00,
    },
    (void *)hci_disconnect_cmd_handler,
    {
        0x1d, 0x04, 0x00, 0x00,
    },
    (void *)hci_rd_rem_ver_info_cmd_handler,
    {
        0x7b, 0x0c, 0x00, 0x00,
    },
    (void *)hci_rd_auth_payl_to_cmd_handler,
    {
        0x7c, 0x0c, 0x00, 0x00,
    },
    (void *)hci_wr_auth_payl_to_cmd_handler,
    {
        0x13, 0x20, 0x00, 0x00,
    },
    (void *)hci_le_con_upd_cmd_handler,
    {
        0x15, 0x20, 0x00, 0x00,
    },
    (void *)hci_le_rd_chnl_map_cmd_handler,
    {
        0x16, 0x20, 0x00, 0x00,
    },
    (void *)hci_le_rd_rem_feats_cmd_handler,
    {
        0x19, 0x20, 0x00, 0x00,
    },
    (void *)hci_le_start_enc_cmd_handler,
    {
        0x1a, 0x20, 0x00, 0x00,
    },
    (void *)hci_le_ltk_req_reply_cmd_handler,
    {
        0x1b, 0x20, 0x00, 0x00,
    },
    (void *)hci_le_ltk_req_neg_reply_cmd_handler,
    {
        0x20, 0x20, 0x00, 0x00,
    },
    (void *)hci_le_rem_con_param_req_reply_cmd_handler,
    {
        0x21, 0x20, 0x00, 0x00,
    },
    (void *)hci_le_rem_con_param_req_neg_reply_cmd_handler,
    {
        0x22, 0x20, 0x00, 0x00,
    },
    (void *)hci_le_set_data_len_cmd_handler,
    {
        0x30, 0x20, 0x00, 0x00,
    },
    (void *)hci_le_rd_phy_cmd_handler,
    {
        0x32, 0x20, 0x00, 0x00,
    },
    (void *)hci_le_set_phy_cmd_handler,
    {
        0x13, 0xfc, 0x00, 0x00,
    },
    (void *)hci_vs_set_pref_slave_latency_cmd_handler,
    {
        0x14, 0xfc, 0x00, 0x00,
    },
    (void *)hci_vs_set_pref_slave_evt_dur_cmd_handler,
    {
        0x2d, 0x0c, 0x00, 0x00,
    },
    (void *)hci_rd_tx_pwr_lvl_cmd_handler,
    {
        0x05, 0x14, 0x00, 0x00,
    },
    (void *)hci_rd_rssi_cmd_handler,
};

uint32_t r_llc_hci_cmd_handler_tab_p_get(void)
{
    return (uint32_t)(uintptr_t)&llc_hci_command_handler_tab;
}

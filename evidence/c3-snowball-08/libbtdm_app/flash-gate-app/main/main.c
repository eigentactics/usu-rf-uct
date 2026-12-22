// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
// Public-API BLE controller use (init, enable, VHCI): enough for the link to pull the controller
// archive in, so the map shows which of libbtdm_app.a / libbtdm_app_flash.a the configuration links.
#include "esp_bt.h"
#include "nvs_flash.h"

static int vhci_rx(uint8_t *data, uint16_t len) { (void)data; (void)len; return 0; }
static void vhci_ready(void) {}
static esp_vhci_host_callback_t vhci_cb = { vhci_ready, vhci_rx };

void app_main(void)
{
    nvs_flash_init();
    esp_bt_controller_config_t cfg = BT_CONTROLLER_INIT_CONFIG_DEFAULT();
    esp_bt_controller_init(&cfg);
    esp_bt_controller_enable(ESP_BT_MODE_BLE);
    esp_vhci_host_register_callback(&vhci_cb);
    uint8_t hci_reset[4] = {0x01, 0x03, 0x0c, 0x00};
    esp_vhci_host_send_packet(hci_reset, sizeof hci_reset);
}

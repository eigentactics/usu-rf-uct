# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
# power_trace: linker --wrap hooks on the ESP32-C3 radio power transitions.
#
# Wrapped in both images (calls cross object files in retail too):
#   esp_phy_enable / esp_phy_disable   RF on/off (ESP-IDF esp_phy, called through the Wi-Fi OSI table)
#   phy_wakeup_init                    PHY wake-up after modem sleep (libphy)
#   phy_close_rf                       RF power-down (libphy)
#   register_chipv7_phy                PHY init + full/partial calibration (libphy)
#   esp_light_sleep_start              chip light sleep (ESP-IDF esp_hw_support)
#   hal_mac_tx_set_ppdu                per-frame TX setup: rate and length (libpp hal_mac.o <- lmac.o)
#   hal_mac_txq_enable                 every TX attempt, retries included (libpp hal_mac.o <- lmac.o)
#   ram1_wifi_set_tx_gain              target TX power refresh (libphy phy_tx_gain.o <- 5 objects)
# Wrapped in the ours image only (in retail they are calls inside one object):
#   pm_on_tbtt pm_on_beacon_rx pm_send_nullfunc pm_go_to_sleep pm_sleep pm_wake_up pm_wake_done
#   lmacProcessTxSuccess lmacProcessAckTimeout lmacProcessTxError lmacProcessTxRtsError
#   lmacProcessCtsTimeout                (TX results, inside retail's lmac.o)
# Set C3_POWER_TRACE_PM=OFF to build the retail image (the ours-only wraps would be unresolved there).
#
# ESP-WIFI-MESH power save, only with C3_POWER_TRACE_MESH=ON (the app must link libmesh):
#   esp_mesh_pm_go_to_sleep esp_mesh_pm_go_to_wake esp_mesh_pm_rx_beacon_process
#   esp_mesh_pm_tbtt_timeout_process esp_mesh_pm_tx_data_process esp_mesh_pm_tx_null_process (both)
#   mesh_ps_control_set_awake mesh_ps_control_set_sleep mesh_ps_set_new_duty (ours only)
idf_component_register(SRCS "power_trace.c"
                       INCLUDE_DIRS "include"
                       PRIV_REQUIRES esp_timer esp_phy esp_hw_support)
set(pt_both esp_phy_enable esp_phy_disable phy_wakeup_init phy_close_rf register_chipv7_phy esp_light_sleep_start
            hal_mac_tx_set_ppdu hal_mac_txq_enable ram1_wifi_set_tx_gain)
set(pt_pm pm_on_tbtt pm_on_beacon_rx pm_send_nullfunc pm_go_to_sleep pm_sleep pm_wake_up pm_wake_done
          lmacProcessTxSuccess lmacProcessAckTimeout lmacProcessTxError lmacProcessTxRtsError lmacProcessCtsTimeout)
set(pt_mesh esp_mesh_pm_go_to_sleep esp_mesh_pm_go_to_wake esp_mesh_pm_rx_beacon_process
            esp_mesh_pm_tbtt_timeout_process esp_mesh_pm_tx_data_process esp_mesh_pm_tx_null_process)
set(pt_mesh_ours mesh_ps_control_set_awake mesh_ps_control_set_sleep mesh_ps_set_new_duty)
set(pt_ours OFF)
if(NOT DEFINED C3_POWER_TRACE_PM OR C3_POWER_TRACE_PM)
    set(pt_ours ON)
endif()
foreach(symbol IN LISTS pt_both)
    target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=${symbol}")
endforeach()
if(pt_ours)
    foreach(symbol IN LISTS pt_pm)
        target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=${symbol}")
    endforeach()
    target_compile_definitions(${COMPONENT_LIB} PRIVATE POWER_TRACE_PM=1)
endif()
if(C3_POWER_TRACE_MESH)
    set(pt_mesh_all ${pt_mesh})
    if(pt_ours)
        list(APPEND pt_mesh_all ${pt_mesh_ours})
    endif()
    foreach(symbol IN LISTS pt_mesh_all)
        target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=${symbol}")
    endforeach()
    target_compile_definitions(${COMPONENT_LIB} PRIVATE POWER_TRACE_MESH=1)
endif()

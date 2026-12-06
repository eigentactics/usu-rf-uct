# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
# http-station with two profilers (evidence/tx-residual-01 and -02):
#  - CONFIG_APP_PROF_WRAP: inclusive cycle counters around C3_PROF_SYMBOLS (linker --wrap);
#  - CONFIG_APP_PROF_SAMPLE: a 5 kHz PC-sampling profiler (gptimer at interrupt level 3).
# Same app source as http-station; prof.c prints totals from GET /stats (it wraps
# esp_wifi_statis_dump) and starts the sampler from the httpd_start wrapper (after IP).
set(C3_PROF_SYMBOLS ic_tx_pkt ppTxPkt lmacTxFrame ppProcTxDone lmacProcessTxComplete lmacTxDone
    ppEnqueueTxDone ppCalTxAMPDULength ppProcessTxQ esp_wifi_internal_tx
    esp_wifi_internal_free_rx_buffer esf_buf_alloc esf_buf_recycle ppRecycleRxPkt lmacRxDone
    lmacProcessRxSucData rcUpdateTxDone rcGetSched pp_post wifi_recycle_rx_pkt)
if(DEFINED ENV{C3_PROF_SYMBOLS})
    string(REPLACE " " ";" C3_PROF_SYMBOLS "$ENV{C3_PROF_SYMBOLS}")
endif()
set(prof_list "")
if(CONFIG_APP_PROF_WRAP)
    foreach(symbol IN LISTS C3_PROF_SYMBOLS)
        string(APPEND prof_list " X(${symbol})")
    endforeach()
endif()
file(WRITE ${CMAKE_CURRENT_BINARY_DIR}/prof_list.h "#define PROF_LIST(X)${prof_list}\n")
idf_component_register(SRCS "http_station.c" "prof.c"
                       INCLUDE_DIRS "${CMAKE_CURRENT_BINARY_DIR}"
                       PRIV_REQUIRES esp_wifi esp_netif esp_event esp_http_server esp_timer nvs_flash
                                     esp_hw_support esp_driver_gptimer)
set(wrapped esp_wifi_statis_dump httpd_start)
if(CONFIG_APP_PROF_WRAP)
    list(APPEND wrapped ${C3_PROF_SYMBOLS})
endif()
foreach(symbol IN LISTS wrapped)
    target_link_libraries(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=${symbol}")
endforeach()

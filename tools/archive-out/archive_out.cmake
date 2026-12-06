# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Archive-out builds (evidence/archive-out-*, lane area-archive-out.md): leave whole
# pinned retail archives out of the link. C3_ARCHIVE_OUT lists archive file names, e.g.
# "libcoexist.a;libcore.a". Each named archive's imported target (ESP-IDF's add_prebuilt_library,
# or the build-wifi-archive.py copy targets/esp32c3/baseline/CMakeLists.txt points it at) is removed from every
# link interface, so the linker never sees the archive: no LOAD, no wifi-abi copy, no stand-in.
# Whatever the image still needed from it then fails the link as an undefined reference, which
# is the finding. Removed images only; retail is never built this way. Opt-in: with
# C3_ARCHIVE_OUT empty this file does nothing. The check scripts and app-ab/build.sh default it to
# every archive marked 'out' in tools/archive-out/archives.json (archives.py out-list), so a
# change that needs an 'out' archive again fails at link time (integrator, 2026-12-01).
#
# bench/app-ab/blob_bytes.py --require-out checks the result in the linker map.
set(C3_ARCHIVE_OUT "" CACHE STRING "Pinned retail archives to leave out of the link entirely (removed images only)")
if(NOT C3_ARCHIVE_OUT)
    return()
endif()
if(NOT C3_RATE_HELPERS)
    message(FATAL_ERROR "C3_ARCHIVE_OUT=${C3_ARCHIVE_OUT}: archive-out applies to removed (C3_RATE_HELPERS) images only")
endif()

# Pinned archive (sdk/c3-radio-archives.sha256) -> ESP-IDF's imported target for it.
set(c3_archive_out_targets
    libcoexist.a=coexist
    libcore.a=esp_wifi_core
    libbtbb.a=esp_phy_libbtbb
    libphy.a=esp_phy_libphy
    libpp.a=esp_wifi_pp
    libnet80211.a=esp_wifi_net80211
    libespnow.a=esp_wifi_espnow
    libmesh.a=esp_wifi_mesh
    libsmartconfig.a=esp_wifi_smartconfig
    libwapi.a=esp_wifi_wapi
    librftest.a=esp_phy_librftest
    libbttestmode.a=esp_phy_libbttestmode
    libbtdm_app.a=bt_btdm_app
    libbtdm_app_flash.a=bt_btdm_app
    libopenthread_br.a=openthread_br
    libble_mesh.a=ble_mesh
    log_compressed/libble_mesh.a=ble_mesh)

# A hybrid diagnostic (bench/app-ab/hybrid.py, tools/ble_hybrid.py) keeps retail code from
# an archive; that archive must be linked (archives.py brings it back with C3_ARCHIVE_IN).
set(c3_out_hybrid_keeps
    libnet80211.a=C3_KEEP_RETAIL_MEMBERS libnet80211.a=C3_KEEP_RETAIL_FUNCTIONS
    libpp.a=C3_PP_KEEP_RETAIL_MEMBERS libpp.a=C3_PP_KEEP_RETAIL_FUNCTIONS
    libcoexist.a=C3_COEX_KEEP_RETAIL_MEMBERS libcoexist.a=C3_COEX_KEEP_RETAIL_FUNCTIONS
    libbtdm_app.a=C3_BTDM_KEEP_RETAIL_MEMBERS libbtdm_app.a=C3_BTDM_KEEP_RETAIL_FUNCTIONS)
foreach(pair IN LISTS c3_out_hybrid_keeps)
    string(REPLACE "=" ";" pair "${pair}")
    list(GET pair 0 archive)
    list(GET pair 1 variable)
    if(archive IN_LIST C3_ARCHIVE_OUT AND ${variable})
        message(FATAL_ERROR "C3_ARCHIVE_OUT has ${archive} but ${variable} keeps retail code from it; "
                            "bring it back with C3_ARCHIVE_IN=${archive} (tools/archive-out/archives.py)")
    endif()
endforeach()

set(c3_out_names "")
foreach(archive IN LISTS C3_ARCHIVE_OUT)
    set(found "")
    foreach(pair IN LISTS c3_archive_out_targets)
        string(REPLACE "=" ";" pair "${pair}")
        list(GET pair 0 name)
        list(GET pair 1 target)
        if(name STREQUAL archive)
            set(found "${target}")
        endif()
    endforeach()
    if(NOT found)
        message(FATAL_ERROR "C3_ARCHIVE_OUT: no imported target known for '${archive}' (tools/archive-out/archive_out.cmake)")
    endif()
    if(NOT TARGET ${found})
        # Not linked by this configuration at all (e.g. libbtdm_app.a without BT): already out.
        message(STATUS "C3_ARCHIVE_OUT: ${archive} (${found}) is not part of this build")
        continue()
    endif()
    # One target can stand for several archives (bt_btdm_app is libbtdm_app.a or, with
    # CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY, libbtdm_app_flash.a): act only when the target points at
    # this archive (the stock file or the build-wifi-archive.py copy of the same name).
    get_target_property(location ${found} IMPORTED_LOCATION)
    get_filename_component(location_name "${location}" NAME)
    get_filename_component(archive_name "${archive}" NAME)
    # ble_mesh is either pinned libble_mesh.a: the log_compressed one lives (stock and copy) under a
    # log_compressed/ directory.
    string(FIND "${archive}" "log_compressed/" archive_lc_at)
    string(FIND "${location}" "/log_compressed/" location_lc_at)
    set(archive_lc OFF)
    set(location_lc OFF)
    if(NOT archive_lc_at EQUAL -1)
        set(archive_lc ON)
    endif()
    if(NOT location_lc_at EQUAL -1)
        set(location_lc ON)
    endif()
    if(NOT location_name STREQUAL archive_name OR NOT archive_lc STREQUAL location_lc)
        message(STATUS "C3_ARCHIVE_OUT: ${archive} is not part of this build (${found} is ${location_name})")
        continue()
    endif()
    list(APPEND c3_out_names ${found})
endforeach()

# Every target that can carry an archive on the link line: component libraries, the pinned
# archives' own imported targets (blobs list each other), and the executable.
# (BUILD_COMPONENT_TARGETS holds ESP-IDF's internal component targets, not the libraries that
# carry link edges; map each component name to its COMPONENT_LIB.)
set(c3_out_holders "")
idf_build_get_property(c3_out_components BUILD_COMPONENTS)
foreach(component IN LISTS c3_out_components)
    idf_component_get_property(component_lib ${component} COMPONENT_LIB)
    if(component_lib AND TARGET ${component_lib})
        list(APPEND c3_out_holders ${component_lib})
    endif()
endforeach()
foreach(pair IN LISTS c3_archive_out_targets)
    string(REGEX REPLACE "^[^=]*=" "" target "${pair}")
    if(TARGET ${target})
        list(APPEND c3_out_holders ${target})
    endif()
endforeach()
list(APPEND c3_out_holders ${CMAKE_PROJECT_NAME}.elf)

foreach(target IN LISTS c3_out_names)
    set(dropped 0)
    foreach(holder IN LISTS c3_out_holders)
        foreach(property IN ITEMS LINK_LIBRARIES INTERFACE_LINK_LIBRARIES)
            get_target_property(libs ${holder} ${property})
            if(NOT libs)
                continue()
            endif()
            set(kept "")
            foreach(lib IN LISTS libs)
                if(lib STREQUAL target OR lib STREQUAL "$<LINK_ONLY:${target}>")
                    math(EXPR dropped "${dropped} + 1")
                else()
                    list(APPEND kept "${lib}")
                endif()
            endforeach()
            set_property(TARGET ${holder} PROPERTY ${property} "${kept}")
        endforeach()
    endforeach()
    message(STATUS "C3_ARCHIVE_OUT: ${target} removed from ${dropped} link interface(s)")
    if(dropped EQUAL 0)
        message(FATAL_ERROR "C3_ARCHIVE_OUT: ${target} was not on any link interface; the wiring changed")
    endif()
endforeach()

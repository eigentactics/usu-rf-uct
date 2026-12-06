# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# The link half of C3_ROM_OVERRIDE (tools/rom-override/rom_override.py; fixtures
# rom-override-01 and -02): link filtered copies of the ROM scripts so the selected ROM-bound
# names resolve to code in the image instead of mask ROM. Included by
# leaf-campaign/integration.cmake for removal builds (our C) and by targets/esp32c3/baseline/CMakeLists.txt for the
# retail control (C3_ROM_OVERRIDE without C3_RATE_HELPERS: the retail archives' own copies, with
# rom_override_retail.lf keeping them in IRAM).
if(NOT C3_RATE_HELPERS AND NOT C3_RATE_PROBE)
    set(rom_override_retail_flag "--retail")
    set(rom_override_tables "c")
else()
    set(rom_override_retail_flag "")
    set(rom_override_tables "${C3_ROM_OVERRIDE_TABLES}")
endif()
set(rom_override_tool "${CMAKE_CURRENT_LIST_DIR}/rom_override.py")
set(rom_override_dir "${CMAKE_BINARY_DIR}/rom-override")
set(rom_override_scripts esp32c3.rom esp32c3.rom.eco3)
set(rom_override_bt_flag "")
if(C3_ROM_OVERRIDE_BT)
    if(NOT CONFIG_BT_ENABLED OR CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY)
        message(FATAL_ERROR "C3_ROM_OVERRIDE_BT needs the IRAM BT controller (CONFIG_BT_ENABLED, not CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY)")
    endif()
    set(rom_override_bt_flag "--bt")
    list(APPEND rom_override_scripts esp32c3.rom.bt_funcs esp32c3.rom.eco3_bt_funcs)
endif()
idf_build_get_property(rom_override_python PYTHON)
execute_process(COMMAND "${rom_override_python}" -B "${rom_override_tool}" ld "${rom_override_dir}"
                        "--only=${C3_ROM_OVERRIDE_ONLY}" "--exclude=${C3_ROM_OVERRIDE_EXCLUDE}"
                        "--tables=${rom_override_tables}" ${rom_override_bt_flag} ${rom_override_retail_flag}
                RESULT_VARIABLE rom_override_status)
if(rom_override_status)
    message(FATAL_ERROR "rom_override.py ld failed")
endif()
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
             "${rom_override_tool}" "${CMAKE_CURRENT_LIST_DIR}/bodies.json"
             "${CMAKE_CURRENT_LIST_DIR}/bodies-bt.json")
# esp_rom links each script as "-T NAME" from its ld folder: link the filtered copies instead.
idf_component_get_property(rom_override_lib esp_rom COMPONENT_LIB)
get_target_property(rom_options ${rom_override_lib} INTERFACE_LINK_OPTIONS)
foreach(script IN LISTS rom_override_scripts)
    list(FIND rom_options "SHELL:-T ${script}.ld" index)
    if(index LESS 0)
        message(FATAL_ERROR "C3_ROM_OVERRIDE: esp_rom does not link ${script}.ld")
    endif()
    list(REMOVE_AT rom_options ${index})
    list(INSERT rom_options ${index} "SHELL:-T ${script}.c3override.ld")
endforeach()
list(APPEND rom_options "SHELL:-T esp32c3.rom.c3slots.ld")
set_target_properties(${rom_override_lib} PROPERTIES INTERFACE_LINK_OPTIONS "${rom_options}")
target_link_directories(${rom_override_lib} INTERFACE "${rom_override_dir}")
foreach(script IN LISTS rom_override_scripts)
    set_property(TARGET ${CMAKE_PROJECT_NAME}.elf APPEND PROPERTY LINK_DEPENDS "${rom_override_dir}/${script}.c3override.ld")
endforeach()
set_property(TARGET ${CMAKE_PROJECT_NAME}.elf APPEND PROPERTY LINK_DEPENDS "${rom_override_dir}/esp32c3.rom.c3slots.ld")
if(rom_override_retail_flag)
    __ldgen_add_fragment_files("${rom_override_dir}/rom_override_retail.lf")
endif()

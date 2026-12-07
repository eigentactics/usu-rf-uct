# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Pluggable libnet80211: retail archive, reconstructed C archive, or Rust archive
# with an explicit generated C bridge for every body not yet ported.

if(C3_NET80211 STREQUAL "retail")
    message(STATUS "C3_NET80211=retail: using pinned ESP-IDF libnet80211.a")
    return()
endif()
if(C3_RATE_HELPERS OR C3_RUST_HELPERS)
    message(FATAL_ERROR
        "C3_NET80211=${C3_NET80211} owns the complete archive; C3_RATE_HELPERS and C3_RUST_HELPERS must be empty")
endif()

set(c3_net80211_dir "${CMAKE_BINARY_DIR}/c3-net80211")
set(c3_net80211_plan "${c3_net80211_dir}/plan.json")
set(c3_net80211_plan_cmake "${c3_net80211_dir}/plan.cmake")
file(MAKE_DIRECTORY "${c3_net80211_dir}")
idf_build_get_property(c3_net80211_python PYTHON)
execute_process(
    COMMAND "${c3_net80211_python}" -B "${CMAKE_CURRENT_LIST_DIR}/c3_net80211.py"
            --root "${C3_REPO_DIR}" --mode "${C3_NET80211}"
            --json "${c3_net80211_plan}" --cmake "${c3_net80211_plan_cmake}"
    RESULT_VARIABLE c3_net80211_plan_result
    OUTPUT_VARIABLE c3_net80211_plan_output
    ERROR_VARIABLE c3_net80211_plan_error)
if(NOT c3_net80211_plan_result EQUAL 0)
    message(FATAL_ERROR "libnet80211 plan failed: ${c3_net80211_plan_error}")
endif()
string(STRIP "${c3_net80211_plan_output}" c3_net80211_plan_output)
message(STATUS "${c3_net80211_plan_output}")
include("${c3_net80211_plan_cmake}")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
    "${C3_REPO_DIR}/ledger/esp32c3.json"
    "${C3_REPO_DIR}/ledger/esp32c3-rust.json"
    "${C3_REPO_DIR}/tools/data-members.txt"
    "${C3_REPO_DIR}/tools/c3_net80211.py")

add_library(c3_net80211_selected STATIC)
set_target_properties(c3_net80211_selected PROPERTIES
    OUTPUT_NAME "net80211_${C3_NET80211}"
    ARCHIVE_OUTPUT_DIRECTORY "${c3_net80211_dir}"
    LINKER_LANGUAGE C)
target_sources(c3_net80211_selected PRIVATE
    ${C3_NET80211_C_SOURCES} ${C3_NET80211_DATA_SOURCES})

# Match the ESP-IDF component compilation environment used by the existing reconstruction.
foreach(prop COMPILE_OPTIONS COMPILE_DEFINITIONS INCLUDE_DIRECTORIES)
    idf_build_get_property(value ${prop} GENERATOR_EXPRESSION)
    set_property(TARGET c3_net80211_selected APPEND PROPERTY ${prop} "${value}")
endforeach()
idf_component_get_property(c3_net80211_main_lib main COMPONENT_LIB)
foreach(prop COMPILE_OPTIONS COMPILE_DEFINITIONS INCLUDE_DIRECTORIES)
    get_target_property(value ${c3_net80211_main_lib} ${prop})
    if(value)
        set_property(TARGET c3_net80211_selected APPEND PROPERTY ${prop} "${value}")
    endif()
endforeach()
# Component requirements reach a component's compilation through its private link list, not
# through INCLUDE_DIRECTORIES.  Reuse those exact requirement targets so the bridge sees the
# same public headers without hard-coding SDK paths.
get_target_property(c3_net80211_main_requirements ${c3_net80211_main_lib} LINK_LIBRARIES)
if(c3_net80211_main_requirements)
    target_link_libraries(c3_net80211_selected PRIVATE ${c3_net80211_main_requirements})
endif()
idf_build_get_property(c3_net80211_c_options C_COMPILE_OPTIONS GENERATOR_EXPRESSION)
target_compile_options(c3_net80211_selected PRIVATE
    "$<$<COMPILE_LANGUAGE:C>:${c3_net80211_c_options}>")
idf_build_get_property(c3_net80211_config_dir CONFIG_DIR)
target_include_directories(c3_net80211_selected PRIVATE "${c3_net80211_config_dir}")

# C3_NET80211_TRACE (reach images only, never shipped): link each Rust port built with its entry
# probe (build-object.py --trace) so the diagnostic can report its on-board caller. The untraced
# twin of every port is still rebuilt from the same source and must reproduce its receipt's
# object hash first, so the traced object differs from the graded one only by the probe call.
option(C3_NET80211_TRACE "With C3_NET80211=rust: link entry-traced Rust objects (reach images only)" OFF)
if(C3_NET80211_TRACE AND NOT C3_NET80211 STREQUAL "rust")
    message(FATAL_ERROR "C3_NET80211_TRACE requires C3_NET80211=rust")
endif()
if(C3_NET80211_TRACE AND NOT C3_RATE_PROBE)
    message(FATAL_ERROR "C3_NET80211_TRACE requires C3_RATE_PROBE=ON (the probe defines the entry hook)")
endif()
set(C3_NET80211_TRACED_SYMBOLS "")
set(c3_net80211_rust_outputs "")
foreach(row IN LISTS C3_NET80211_RUST_OBJECTS)
    string(REPLACE "|" ";" fields "${row}")
    list(GET fields 0 symbol)
    list(GET fields 1 expected_hash)
    set(object "${c3_net80211_dir}/rust/${symbol}.o")
    set(manifest "${c3_net80211_dir}/rust/${symbol}.json")
    if(C3_NET80211_TRACE)
        set(untraced "${c3_net80211_dir}/rust-untraced/${symbol}.o")
        set(untraced_manifest "${c3_net80211_dir}/rust-untraced/${symbol}.json")
        add_custom_command(
            OUTPUT "${untraced}" "${untraced_manifest}" "${object}" "${manifest}"
            COMMAND "${CMAKE_COMMAND}" -E make_directory "${c3_net80211_dir}/rust"
                    "${c3_net80211_dir}/rust-untraced"
            COMMAND "${C3_REPO_DIR}/targets/esp32c3/rust/build-object.py" "${symbol}"
                    --output "${untraced}" --manifest "${untraced_manifest}"
                    --expect-object-sha256 "${expected_hash}"
            COMMAND "${C3_REPO_DIR}/targets/esp32c3/rust/build-object.py" "${symbol}"
                    --output "${object}" --manifest "${manifest}" --trace
            DEPENDS
                "${C3_REPO_DIR}/targets/esp32c3/rust/build-object.py"
                "${C3_REPO_DIR}/targets/esp32c3/rust/src/lib.rs"
                "${C3_REPO_DIR}/targets/esp32c3/rust/Cargo.toml"
                "${C3_REPO_DIR}/targets/esp32c3/rust/Cargo.lock"
                "${C3_REPO_DIR}/targets/esp32c3/rust/rust-toolchain.toml"
                "${C3_REPO_DIR}/ledger/receipts/esp32c3-rust/${symbol}.json"
            VERBATIM)
        set_source_files_properties("${object}" PROPERTIES EXTERNAL_OBJECT TRUE GENERATED TRUE)
        target_sources(c3_net80211_selected PRIVATE "${object}")
        list(APPEND c3_net80211_rust_outputs "${object}" "${manifest}" "${untraced}" "${untraced_manifest}")
        list(APPEND C3_NET80211_TRACED_SYMBOLS "${symbol}")
        continue()
    endif()
    add_custom_command(
        OUTPUT "${object}" "${manifest}"
        COMMAND "${CMAKE_COMMAND}" -E make_directory "${c3_net80211_dir}/rust"
        COMMAND "${C3_REPO_DIR}/targets/esp32c3/rust/build-object.py" "${symbol}"
                --output "${object}" --manifest "${manifest}"
                --expect-object-sha256 "${expected_hash}"
        DEPENDS
            "${C3_REPO_DIR}/targets/esp32c3/rust/build-object.py"
            "${C3_REPO_DIR}/targets/esp32c3/rust/src/lib.rs"
            "${C3_REPO_DIR}/targets/esp32c3/rust/Cargo.toml"
            "${C3_REPO_DIR}/targets/esp32c3/rust/Cargo.lock"
            "${C3_REPO_DIR}/targets/esp32c3/rust/rust-toolchain.toml"
            "${C3_REPO_DIR}/ledger/receipts/esp32c3-rust/${symbol}.json"
        VERBATIM)
    set_source_files_properties("${object}" PROPERTIES EXTERNAL_OBJECT TRUE GENERATED TRUE)
    target_sources(c3_net80211_selected PRIVATE "${object}")
    list(APPEND c3_net80211_rust_outputs "${object}" "${manifest}")
endforeach()

if(c3_net80211_rust_outputs)
    add_custom_target(c3_net80211_rust_objects DEPENDS ${c3_net80211_rust_outputs})
    add_dependencies(c3_net80211_selected c3_net80211_rust_objects)
endif()

# Retarget the same imported ESP-IDF dependency rather than adding a second library to the
# image.  Every consumer therefore sees exactly one selected libnet80211 implementation.
set(c3_net80211_archive "${c3_net80211_dir}/libnet80211_${C3_NET80211}.a")
set_property(TARGET esp_wifi_net80211 PROPERTY IMPORTED_LOCATION "${c3_net80211_archive}")
add_dependencies(${CMAKE_PROJECT_NAME}.elf c3_net80211_selected)
foreach(symbol IN LISTS C3_NET80211_REQUIRED_WEAK_FALLBACKS)
    # ESP-IDF 6.1 reconstructs the executable's library list after ordinary
    # target_link_options.  A component interface link item survives that
    # reconstruction (the same mechanism used by components/cxx and the
    # existing hybrid selector).
    target_link_libraries(${c3_net80211_main_lib} INTERFACE "-u ${symbol}")
endforeach()
__ldgen_add_fragment_files(
    "${C3_REPO_DIR}/targets/esp32c3/baseline/main/net80211_${C3_NET80211}_iram.lf")

message(STATUS
    "C3_NET80211=${C3_NET80211}: ${C3_NET80211_RUST_BODIES} of ${C3_NET80211_TOTAL_BODIES} bodies in Rust; "
    "${C3_NET80211_BRIDGED_BODIES} bridged from C; archive ${c3_net80211_archive}")

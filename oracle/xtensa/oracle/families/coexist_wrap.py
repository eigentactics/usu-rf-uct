# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libcoexist.a: the constant returns, accessors and one-call wrappers (34 bodies, no conditional
branch).  Each wrapper's fixture checks which callee it reaches, with which arguments, and what it
does with the result.  Layout notes are in coexist.py."""
from . import fn, ptr, u8, u32
from . import coexist

ARCHIVE = "libcoexist.a"
TABLES = coexist.TABLES
DATA_SIZES = coexist.DATA_SIZES
DOMAIN_LIMITS = coexist.DOMAIN_LIMITS
RETURN_DOMAINS = coexist.RETURN_DOMAINS
CALLEES = dict(coexist.CALLEES, **{
    "coex_core_deinit": "", "coex_core_init": "", "coex_core_enable": "", "coex_core_disable": "", "ic_stop_extern_coex": "",
    "coex_hw_debug_matrix_init": "", "coex_hw_debug_matrix_config": "i", "coex_schm_change_phase": "i",
    "coex_core_register_start_cb": "i", "coex_core_release": "ii", "coex_core_request": "iiii",
    "coex_core_event_duration_get": "ii", "coex_core_pti_get": "ii", "coex_core_pti_set": "ii", "ic_set_extern_coex": "iii",
    "coa_slot_0x38": "i",
})
WORDS = (0, 1, 0x7F, 0x80, 0xFF, 0x100, 0x1234, 0xFFFF, 0x10000, 0x7FFFFFFF, 0x80000000, 0xDEADBEEF, 0xFFFFFFFF)


def args(count, results=None):
    """Cases for a body taking `count` register arguments: every argument takes a spread of values
    (small, byte and word boundaries, high bit) while the others differ from it."""
    out = []
    for i, word in enumerate(WORDS):
        row = tuple((word if position == i % max(count, 1) else WORDS[(i + 3 * position + 5) % len(WORDS)] ^ (0x11 * (position + 1)))
                    for position in range(count))
        case = dict(args=row, seed=i)
        if results:
            callee, values = results
            case["returns"] = {callee: values[i % len(values)]}
        out.append(case)
    return out[:max(4, len(WORDS) if count else 4)]


def store_cases():
    return args(1)


def wrapper(member, ret, params, callee, count, declarations, contract="Any arguments.", results=None, **more):
    return dict(member=member, ret=ret, params=params, cases=lambda: args(count, results and (callee, results)),
                contract=contract, declarations=declarations, **more)


RESULTS = (0, 1, 0x102, 0xFFFFFFFF, 0x80000000, 2)
TARGETS = {
    "coex_core_init": dict(member="coexist_core.o", ret="int", params="void", cases=lambda: args(0), contract="None."),
    "coex_core_deinit": dict(member="coexist_core.o", ret="int", params="void", cases=lambda: args(0), contract="None."),
    "coex_gpio_debug_max_event_get": dict(member="coexist_dbg.o", ret="int", params="void", cases=lambda: args(0), contract="None."),
    "coex_preference_set": dict(member="coexist_api.o", ret="int", params="void", cases=lambda: args(0), contract="None.",
                                notes="The retail body reads no argument register, whatever its C prototype has."),
    "coex_version_get": dict(
        member="coexist_api.o", ret="const char *", params="void", cases=lambda: args(0), contract="None.", ret_kind="s",
        notes="The result is compared as a string: a reconstruction may return its own copy of the version text.",
        declarations="extern const char rodata_coex_version_str[];   /* the retail string in .rodata.coex_version_str */"),
    "coex_dbg_set_log_level": dict(member="coexist_dbg.o", ret="void", params="uint32_t level", cases=store_cases,
                                   contract="Any level.", declarations="extern uint32_t coex_log_level;"),
    "coex_set_gpio_debug_cb": dict(member="coexist_dbg.o", ret="void", params="void (*callback)(uint32_t, uint32_t)",
                                   c3_names={"s_coex_gpio_debug_cb": "dram1_2"},
                                   cases=store_cases, contract="Any pointer.",
                                   declarations="extern void (*dram1_2)(uint32_t, uint32_t);   /* retail static callback pointer */"),
    "coex_wifi_register_update_lpclk_callback": dict(
        member="coexist_api.o", ret="void", params="void (*callback)(void)", cases=store_cases, contract="Any pointer.",
        declarations="extern void (*bss_s_set_lpclk_source_cb)(void);   /* retail static s_set_lpclk_source_cb */"),
    "esp_coex_external_get_wire_type": dict(
        member="external_coex.o", ret="uint32_t", params="void", cases=lambda: [dict(seed=i) for i in range(4)],
        contract="None.", declarations="extern uint32_t bss_g_external_coex_wire_type;   /* retail static g_external_coex_wire_type */"),
    "esp_coex_external_set_wire_type": dict(
        member="external_coex.o", ret="void", params="uint32_t type", cases=store_cases, contract="Any value.",
        declarations="extern uint32_t bss_g_external_coex_wire_type;   /* retail static g_external_coex_wire_type */"),
    "coex_schm_flexible_period_get": dict(
        member="coexist_scheme.o", ret="uint32_t", params="void", contract="None.", declarations="extern uint8_t coex_schm_env[64];",
        cases=lambda: [dict(seed=i) for i in range(3)] + [dict(memory={"coex_schm_env+58": u8(v)}) for v in (0, 1, 0x80, 0xFF)]),
    "coex_deinit": wrapper("coexist_api.o", "void", "void", "coex_core_deinit", 0, "extern int coex_core_deinit(void);", "None."),
    "coex_disable": wrapper("coexist_api.o", "void", "void", "coex_core_disable", 0, "extern void coex_core_disable(void);", "None."),
    "esp_coex_external_stop": wrapper("external_coex.o", "void", "void", "ic_stop_extern_coex", 0,
                                      "extern void ic_stop_extern_coex(void);", "None."),
    "coex_enable": wrapper("coexist_api.o", "int", "void", "coex_core_enable", 0, "extern int coex_core_enable(void);", "None.", RESULTS),
    "coex_init": wrapper("coexist_api.o", "int", "void", "coex_core_init", 0, "extern int coex_core_init(void);", "None.", RESULTS),
    "coex_gpio_debug_matrix_init": wrapper("coexist_dbg.o", "int", "void", "coex_hw_debug_matrix_init", 0,
                                           "extern int coex_hw_debug_matrix_init(void);", "None.", RESULTS),
    "coex_schm_timeout_process": wrapper("coexist_scheme.o", "void", "void", "coex_schm_change_phase", 0,
                                         "extern int coex_schm_change_phase(uint32_t restart);   /* retail static function */", "None."),
    "coex_schm_process_restart": wrapper("coexist_scheme.o", "int", "void", "coex_schm_change_phase", 0,
                                         "extern int coex_schm_change_phase(uint32_t restart);   /* retail static function */",
                                         "None.", RESULTS),
    "coex_gpio_debug_matrix_config": wrapper("coexist_dbg.o", "int", "uint32_t event", "coex_hw_debug_matrix_config", 1,
                                             "extern int coex_hw_debug_matrix_config(uint32_t event);", results=RESULTS),
    "coex_register_start_cb": wrapper("coexist_api.o", "int", "void *callback", "coex_core_register_start_cb", 1,
                                      "extern int coex_core_register_start_cb(void *callback);", results=RESULTS),
    "coex_bt_release": wrapper("coexist_api.o", "int", "uint32_t event", "coex_core_release", 1,
                               "extern int coex_core_release(uint32_t who, uint32_t event);", results=RESULTS),
    "coex_wifi_release": wrapper("coexist_api.o", "int", "uint32_t event", "coex_core_release", 1,
                                 "extern int coex_core_release(uint32_t who, uint32_t event);", results=RESULTS),
    "phy_release_grant_protect": wrapper("coexist_api.o", "int", "void", "coex_core_release", 0,
                                         "extern int coex_core_release(uint32_t who, uint32_t event);", "None.", RESULTS),
    "coex_event_duration_get": wrapper("coexist_api.o", "int", "uint32_t event, uint32_t *duration", "coex_core_event_duration_get", 2,
                                       "extern int coex_core_event_duration_get(uint32_t event, uint32_t *duration);", results=RESULTS),
    "coex_pti_get": wrapper("coexist_api.o", "int", "uint32_t event, uint8_t *pti", "coex_core_pti_get", 2,
                            "extern int coex_core_pti_get(uint32_t event, uint8_t *pti);", results=RESULTS),
    "coex_pti_set": wrapper("coexist_api.o", "int", "uint32_t event, uint8_t pti", "coex_core_pti_set", 2,
                            "extern int coex_core_pti_set(uint32_t event, uint8_t pti);", results=RESULTS,
                            smoke=coexist.SMOKE / "coex_pti_set.c"),
    "coex_bt_request": wrapper("coexist_api.o", "int", "uint32_t event, uint32_t delay, uint32_t duration", "coex_core_request", 3,
                               "extern int coex_core_request(uint32_t who, uint32_t event, uint32_t delay, uint32_t duration);",
                               results=RESULTS),
    "coex_wifi_request": wrapper("coexist_api.o", "int", "uint32_t event, uint32_t delay, uint32_t duration", "coex_core_request", 3,
                                 "extern int coex_core_request(uint32_t who, uint32_t event, uint32_t delay, uint32_t duration);",
                                 results=RESULTS),
    "phy_acquire_grant_protect": wrapper("coexist_api.o", "int", "void", "coex_core_request", 0,
                                         "extern int coex_core_request(uint32_t who, uint32_t event, uint32_t delay, uint32_t duration);",
                                         "None.", RESULTS),
    "esp_coex_external_set": wrapper("external_coex.o", "int", "uint32_t first, uint32_t second, uint32_t third", "ic_set_extern_coex", 3,
                                     "extern int ic_set_extern_coex(uint32_t first, uint32_t second, uint32_t third);", results=RESULTS),
    "coex_is_running": wrapper("coexist_api.o", "uint32_t", "void", "coex_core_status_get", 0,
                               "extern uint32_t coex_core_status_get(void);", "None.", (1, 0, 2, 0xFFFFFFFF, 0x101, 1)),
    "coex_schm_deinit": dict(
        member="coexist_scheme.o", ret="void", params="void", cases=lambda: [dict(seed=i) for i in range(4)], contract="None.",
        declarations="extern uint8_t coex_schm_env[64];\n" + coexist.DECL_COA + "\n/* slot 0x38 takes one pointer argument */"),
    "coex_hw_debug_matrix_init": dict(
        member="coexist_hw.o", ret="int", params="void", contract="None.", declarations="extern int coex_hw_debug_matrix_config(uint32_t event);",
        cases=lambda: [dict(seed=i, returns={"coex_hw_debug_matrix_config": [i, 0x102 * i]}) for i in range(4)]),
}

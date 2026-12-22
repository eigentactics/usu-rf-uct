# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Opt-in re-entrant application log hook for libnet80211 bodies (C3 snowball 08).

An application may install a log hook (esp_log_set_vprintf). Retail wifi_log
(libnet80211 ieee80211_debug.o) calls the OS adapter's log slots, and so the
hook, only when g_osi_funcs_p and its +336 slot are set and the call's level
(a2) is at most g_log_level. g_log_level's one store is
esp_wifi_internal_set_log_level (esp_private), which esp_wifi_init calls with
the level derived from CONFIG_LOG_MAXIMUM_LEVEL: 3 (WIFI_LOG_INFO) under the
default sdkconfig. So only wifi_log calls at level 1..3 (ERROR, WARNING, INFO)
can run the hook; DEBUG (4) and VERBOSE (5) calls never do.

The hook runs inline on the calling task. A Wi-Fi API that the hook calls on
the Wi-Fi task runs synchronously: ieee80211_ioctl sees
current_task_is_wifi_task() and calls ieee80211_ioctl_process, which calls
the request's handler, before returning to the hook (COORDINATOR-NOTES,
"2026-12-21 rulings: log-hook re-entry cases": app log-hook re-entry into
Wi-Fi APIs is in domain).

A case opts in with `memory.log_reentry` (targets.CaseMemory):

    {"ordinal": n, "api": "esp_wifi_set_config", "ifx": 1, "conf": "<hex>"}

At the n-th hook-reaching wifi_log call that the graded body itself makes
(level <= LOG_HOOK_LEVEL, return address inside the body), the requested API
runs. Only effects registered for the graded body in TARGETS can run; each
executes the body that retail's handler chain reaches, in this image, so every
value it writes is what retail writes:

- "esp_wifi_set_config", ifx 1 (WIFI_IF_AP), in wifi_softap_set_config's own
  image: esp_wifi_set_config copies the 184-byte config to request+20 and calls
  ieee80211_ioctl; on the Wi-Fi task that reaches wifi_set_config_process,
  whose AP arm calls net80211_funcs+208 (net80211_softap_funcs_init stores
  wifi_softap_set_config there) with (request+20, !g_ic[533]). The verifier
  enters the graded body itself (retail on the retail side, the candidate on
  the candidate side) with those registers, on the hooked call's stack, and it
  returns into the outer body at the wifi_log return address. The plumbing
  around it touches no state the fixture compares: the request is a heap block
  (here LOG_REENTRY_PAGE, a page outside the arena that only TARGETS bodies
  map), wifi_init_completed is true inside an ioctl handler, pm_wake_up /
  pm_wake_done (libpp) and wpa_config_done -> esp_set_scan_ie (ESP-IDF, scan
  IEs) act outside the body's fixture state. The nested call's own callees go
  to the family's stubs and are recorded and compared like any other call.

- "esp_wifi_set_config", ifx 0 (WIFI_IF_STA), in wifi_connect_process's image:
  the same esp_wifi_set_config request (type 11, handler wifi_set_config_process,
  ifx 0, config at request+20) reaches wifi_set_config_process on the Wi-Fi task,
  whose STA arm (request+8 == 0) runs and calls
  wifi_station_set_config_local_2.constprop.0. Neither body is the graded one, so
  the verifier links both retail bodies into the retail and the candidate image
  (NESTED; verify.build places them in their own output section at NESTED_TEXT,
  so the graded body's layout is unchanged) and enters retail
  wifi_set_config_process with a0 = the request. Every store the nested call
  makes is a retail instruction's store on the outer machine's state; the
  callees go to the family's stubs and are recorded like any other call. The
  plumbing around the handler is left out as for the AP effect (ruling
  2026-12-21): the heap request, ieee80211_ioctl_process's pm_wake_up/
  pm_wake_done and its free of the request (OS adapter +176) touch no state the
  graded body reads.

Fail-closed (LogReentryError, a ValueError the negative-control run reports
as an infrastructure failure rather than a catch): a case naming a body or API not in TARGETS, an ordinal that the
run does not reach, or a nested call that does not return to its wifi_log call
raises ValueError (the case errors,
it is never graded as a normal outcome). A body in NESTED whose image lacks a
nested function, or holds it outside NESTED_TEXT, fails when its machine is made. Branch edges the nested call executes
are not counted: only the outer frame's edges credit the body's coverage.
Bodies and cases without `log_reentry` run exactly as before.
"""

LOG_HOOK_LEVEL = 3          # WIFI_LOG_INFO: g_log_level under the default CONFIG_LOG_MAXIMUM_LEVEL
WIFI_CONFIG_BYTES = 184     # esp_wifi_set_config: memcpy(request + 20, conf, 184)
LOG_REENTRY_PAGE = 0x470000  # a page mapped for TARGETS bodies only: the request (a heap block in retail)
IC_OFFSET = 0x20            # g_ic at ARENA + 0x20 (tools/leaf-campaign/cases.py IC)
UC_HOOK_CODE = 4            # unicorn.UC_HOOK_CODE (1 << 2); literal so the module imports without Unicorn
UC_PROT_RW = 3              # unicorn.UC_PROT_READ | unicorn.UC_PROT_WRITE


def _softap_set_config(machine, cpu, rv, arena, spec):
    if spec.get("ifx") != 1:
        raise LogReentryError("log re-entry: esp_wifi_set_config here models only WIFI_IF_AP (ifx 1)")
    conf = bytes.fromhex(spec["conf"])
    if len(conf) != WIFI_CONFIG_BYTES:
        raise LogReentryError(f"log re-entry: config must be {WIFI_CONFIG_BYTES} bytes")
    msg = LOG_REENTRY_PAGE
    # esp_wifi_set_config's request: type 11, handler, ifx, two zero bytes, zero word, config.
    # The handler word stays 0: wifi_set_config_process is not linked in this image, and the
    # graded body reads only the config (its a0).
    header = bytes([11, 0, 0, 0]) + bytes(4) + bytes([1, 0, 0, 0]) + bytes(8)
    cpu.mem_write(msg, header + conf)
    flag = 1 if cpu.mem_read(arena + IC_OFFSET + 533, 1)[0] == 0 else 0
    return machine.entry, (msg + 20, flag)


def _sta_set_config(machine, cpu, rv, arena, spec):
    if spec.get("ifx") != 0:
        raise LogReentryError("log re-entry: esp_wifi_set_config here models only WIFI_IF_STA (ifx 0)")
    conf = bytes.fromhex(spec["conf"])
    if len(conf) != WIFI_CONFIG_BYTES:
        raise LogReentryError(f"log re-entry: config must be {WIFI_CONFIG_BYTES} bytes")
    handler = machine._log_reentry_symbols["wifi_set_config_process"]
    msg = LOG_REENTRY_PAGE
    # esp_wifi_set_config (ieee80211_api.o +0x36..+0x62): type 11 at +0, the handler at +4,
    # ifx at +8, zero bytes at +9 and +10, a zero word at +12, then memcpy(request + 20, conf, 184).
    header = bytes([11, 0, 0, 0]) + handler.to_bytes(4, "little") + bytes([0, 0, 0, 0]) + bytes(8)
    cpu.mem_write(msg, header + conf)
    return handler, (msg,)


class LogReentryError(ValueError):
    """A requested re-entry could not run as specified: an infrastructure failure, never a catch."""


# body -> {api: effect(machine, cpu, rv, arena, spec) -> (entry pc, argument registers)}
TARGETS = {
    "wifi_softap_set_config": {"esp_wifi_set_config": _softap_set_config},
    "wifi_connect_process": {"esp_wifi_set_config": _sta_set_config},
}

# body -> the retail functions (in the body's own archive member) that its effects run and that
# its image would not otherwise hold. verify.build keeps them out of the family's stubs, roots
# them (--undefined) and places their code and their own read-only data in one output section at
# NESTED_TEXT, in the retail image from retail.o and in the candidate image from a copy of those
# sections. attach() resolves their addresses when the machine is made.
NESTED = {
    "wifi_connect_process": ("wifi_set_config_process", "wifi_station_set_config_local_2"),
}
NESTED_TEXT = 0x2a000        # below wave30's stubs (0x2c000), inside the 0x10000..0x30000 code window
NESTED_TEXT_END = 0x2c000


def attach(machine, image):
    """At machine creation: the addresses of NESTED functions in this image (fail-closed)."""
    names = NESTED.get(machine.name, ())
    machine._log_reentry_symbols = {}
    if not names:
        return
    from elftools.elf.elffile import ELFFile
    with open(image, "rb") as stream:
        table = ELFFile(stream).get_section_by_name(".symtab")
        for name in names:
            found = [s for s in (table.get_symbol_by_name(name) or ())
                     if s["st_info"]["type"] == "STT_FUNC" and s["st_shndx"] != "SHN_UNDEF"]
            if len(found) != 1:
                raise LogReentryError(f"log re-entry: {name} is not linked in {machine.name}'s image")
            address = found[0]["st_value"]
            if not NESTED_TEXT <= address < NESTED_TEXT_END:
                raise LogReentryError(f"log re-entry: {name} at {address:#x} is outside the nested section")
            machine._log_reentry_symbols[name] = address


def arm(machine, memory, arena):
    """Per run: read the case's request once, before the run (code under test cannot change it)."""
    prev = getattr(machine, "_log_reentry_state", None)
    if prev and "edges" in prev:
        machine.edges = prev.pop("edges")  # an earlier run stopped inside its nested call
    for handle in getattr(machine, "_log_reentry_hooks", ()):
        machine.cpu.hook_del(handle)
    machine._log_reentry_hooks = []
    spec = getattr(memory, "log_reentry", None)
    machine._log_reentry_state = None
    effects = TARGETS.get(machine.name)
    if effects is not None:
        if not any(lo <= LOG_REENTRY_PAGE <= hi for lo, hi, _ in machine.cpu.mem_regions()):
            machine.cpu.mem_map(LOG_REENTRY_PAGE, 0x1000, UC_PROT_RW)
        machine.cpu.mem_write(LOG_REENTRY_PAGE, bytes(0x1000))
    if spec is None:
        return
    if effects is None or spec.get("api") not in effects:
        raise LogReentryError(f"log re-entry {spec.get('api')!r} is not modelled for {machine.name}")
    machine._log_reentry_state = {"spec": dict(spec), "n": 0, "state": "armed", "arena": arena}


def on_wifi_log(machine, cpu, rv):
    """Called by a family's wifi_log stub after it recorded the call."""
    st = getattr(machine, "_log_reentry_state", None)
    if not st or st["state"] != "armed":
        return
    if cpu.reg_read(rv.UC_RISCV_REG_A2) > LOG_HOOK_LEVEL:
        return  # retail wifi_log returns before the OS adapter's log slots: no app hook runs
    ra = cpu.reg_read(rv.UC_RISCV_REG_RA)
    if not machine.entry <= ra < machine.entry + machine.size:
        return
    st["n"] += 1
    if st["n"] != st["spec"]["ordinal"]:
        return
    spec = st["spec"]
    pc, regs = TARGETS[machine.name][spec["api"]](machine, cpu, rv, st["arena"], spec)
    machine.band_calls.append(("log_reentry", spec["api"], spec.get("ifx")))
    sp = cpu.reg_read(rv.UC_RISCV_REG_SP)
    st.update(state="nested", ra=ra, sp=sp, edges=machine.edges)
    # The nested call's branch edges go to a scratch table and are dropped on return.
    machine.edges = {address: set() for address in machine.edges}

    def returned(cpu_, address, size, user_data):
        if st["state"] == "nested" and cpu_.reg_read(rv.UC_RISCV_REG_SP) == st["sp"]:
            machine.edges = st.pop("edges")
            st["state"] = "done"

    machine._log_reentry_hooks.append(cpu.hook_add(UC_HOOK_CODE, returned, begin=ra, end=ra))
    for index, value in enumerate(regs):
        cpu.reg_write(rv.UC_RISCV_REG_A0 + index, value)
    cpu.reg_write(rv.UC_RISCV_REG_PC, pc)


def finish(machine):
    """After a run: a requested re-entry must have fired and returned to its wifi_log call."""
    st = getattr(machine, "_log_reentry_state", None)
    if not st:
        return
    if st["state"] == "nested":
        machine.edges = st.pop("edges")
        raise LogReentryError("log re-entry: the nested API call did not return to its wifi_log call")
    if st["state"] != "done":
        raise LogReentryError(f"log re-entry: hook-reaching wifi_log #{st['spec']['ordinal']} not reached "
                         f"({st['n']} reached)")

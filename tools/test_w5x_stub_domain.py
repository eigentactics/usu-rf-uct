# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libmesh domain screen (i): stub results must be ones the real callee returns (targets._w5x_stub_domain).

- A case whose RET_MAP slot holds a value outside a checked callee's exact set is labelled
  beyond domain, naming the callee and value.
- It gets an in-domain twin, but only when every out-of-set callee is twinnable. A callee is not
  twinnable when its result is coupled to a side effect (it stores through an argument pointer or
  into a global, transitively), or when the body calls it inside a loop (an iterator: the per-call
  sequence matters). Setting only the return would not be a real callee outcome then
  (coordinator, 2026-12-19; the mesh_xon_task_main / xon_task_main and esp_mesh_scan_done_vote
  twins).
"""
import _needs  # noqa: E402  (public tree: tier skips, tools/_needs.py)
_needs.guard_module(__name__)
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

import syspath_guard

with syspath_guard.rv32_capacity():
    import domain_label
    import targets
    try:  # the callback modules import unicorn; without it, TwinsUnderUv reruns Twins with it
        import wave50_callbacks
        import wave51_callbacks
        HAVE_UNICORN = True
    except ImportError:
        HAVE_UNICORN = False

setUpModule = syspath_guard.enter
tearDownModule = syspath_guard.leave

RV32 = Path(__file__).resolve().parent / "rv32-capacity"
CALLERS = json.loads((RV32 / "w5x_stub_callers.json").read_text())
EXACT = json.loads((RV32 / "w5x_stub_returns.json").read_text())["exact"]
COUPLING = json.loads((RV32 / "w5x_stub_coupling.json").read_text())
CALLSITES = json.loads((RV32 / "w5x_caller_args.json").read_text())
LIVE = json.loads((RV32 / "mesh_live_args.json").read_text())
GLOBALS = json.loads((RV32 / "w5x_global_writers.json").read_text())
MODULES = {"wave50": wave50_callbacks, "wave51": wave51_callbacks} if HAVE_UNICORN else {}


def candidate_reason(out, name):
    """The label a case would carry if its attached conditions were realized (review 45 R1: screens (i)-(iii)
    now attach conditions, and the retail run decides; label_realize.py and test_label_realize.py cover the
    realization). Evaluated statically on the case memory, so these tests keep checking that the screens pick
    the right candidates. A static label (other mechanisms) is returned as is."""
    static = domain_label.reason_of(out)
    if static:
        return static
    module = MODULES[targets.TARGETS[name][3]]
    arena = min(module.RET_MAP.values())
    for c in domain_label.conditions_of(out):
        if c["kind"] == "stub":
            off = module.RET_MAP[c["cb"]] - arena
            v = int.from_bytes(bytes(out[off:off + 4]), "little")
            script = (getattr(out, "ret_by_cb", None) or {}).get(c["cb"])
            vals = [v] + [x[0] if isinstance(x, (list, tuple)) else x for x in
                          (script if isinstance(script, (list, tuple)) else ([script] if script is not None else []))]
            bad = next((x & 0xFFFFFFFF for x in vals if isinstance(x, int) and (x & 0xFFFFFFFF) not in c["real"]), None)
            if bad is not None:
                return f"{c['cb']} result {bad:#x} is not one the callee returns"
        elif c["kind"] == "global":
            v = int.from_bytes(bytes(out[c["at"]:c["at"] + c["width"]]), "little")
            if (v in c["exclude"]) if "exclude" in c else (v not in c["values"]):
                return f"global {c['name']}+{c['off']} = {v:#x}: " + (c.get("why") or "no in-domain writer stores it")
        else:
            r = c["wrong"][0][0]
            return f"argument a{r - 10} = {c['values'][str(r)]:#x}: " + (c.get("why") or "no real call site passes these arguments")
    return None


def checked(name):
    module = MODULES[targets.TARGETS[name][3]]
    return {cb for cb, used in CALLERS.get(name, {}).items() if used and cb in EXACT and cb in module.RET_MAP}


def untwinnable(name):
    return set(COUPLING["coupled"]) | set(COUPLING["in_loop"].get(name, []))


def with_adapter(mem, name, arena):
    """Case memory with g_osi_funcs_p installed (arena+0x840 -> the family's adapter table), as every in-domain
    case of a body an app cannot call directly has it (A-1222)."""
    mem = bytearray(mem) + bytearray(max(0, 0x844 - len(mem)))
    tbl = arena + (0x2500 if targets.TARGETS[name][3] == "wave50" else 0x2600)
    mem[0x840:0x844] = tbl.to_bytes(4, "little")
    return mem


def run_one(name, cb, value):
    """Label one case whose `cb` slot holds `value` and every other checked slot a real result."""
    module = MODULES[targets.TARGETS[name][3]]
    arena = min(module.RET_MAP.values())
    mem = bytearray(max(module.RET_MAP.values()) - arena + 4)
    for other in checked(name):
        off = module.RET_MAP[other] - arena
        mem[off:off + 4] = min(EXACT[other]).to_bytes(4, "little")
    off = module.RET_MAP[cb] - arena
    mem[off:off + 4] = value.to_bytes(4, "little")
    mem = with_adapter(mem, name, arena)
    stub = targets._w5x_stub_domain(name, arena, targets.TARGETS[name][3])
    _, out = stub(((), bytes(mem)))
    return out, list(stub.twins), off


def out_of_set(cb):
    real = set(EXACT[cb])
    return next(v for v in (0x5a5a5a5a, 0x1234, 7, 3) if v not in real)


def find(pred):
    for name in sorted(CALLERS):
        if name not in targets.TARGETS or targets.TARGETS[name][3] not in MODULES:
            continue
        for cb in sorted(checked(name)):
            if pred(name, cb):
                return name, cb
    raise unittest.SkipTest("no such body/callee pair in the tables")


class CallerArgsTable(unittest.TestCase):
    def test_every_libmesh_body_has_a_row(self):
        mesh = {n for n, t in targets.TARGETS.items() if t[3] in ("wave50", "wave51")}
        self.assertTrue(mesh <= set(CALLSITES), sorted(mesh - set(CALLSITES))[:5])

    def test_rows_are_well_formed(self):
        reasons = {"public", "idf_source", "address_taken", "no_caller"}
        for name, row in CALLSITES.items():
            self.assertTrue(set(row["unconstrained"]) <= reasons, name)
            self.assertEqual("no_caller" in row["unconstrained"], not row["sites"], name)
            for site in row["sites"]:
                self.assertEqual(len(site["a"]), 8)
                for v in site["a"]:
                    self.assertTrue(v is None or (v and all(x == "addr" or 0 <= x <= 0xffffffff for x in v)), (name, site))


class GlobalWritersTable(unittest.TestCase):
    def test_fields_are_well_formed(self):
        reasons = {"escape", "initialized_data", "non_constant", "mixed_width"}
        for gid, row in GLOBALS["objects"].items():
            for key, field in row["fields"].items():
                if "values" in field:
                    self.assertFalse(row["escapes"], gid)
                    self.assertIn(0, field["values"], gid)  # .bss: zero is always a state
                else:
                    self.assertIn(field["unconstrained"], reasons, (gid, key))
                    self.assertEqual(field["unconstrained"] == "escape", bool(row["escapes"]), (gid, key))

    def test_rom_named_objects_are_unconstrained(self):
        for gid, row in GLOBALS["objects"].items():
            if any(e.startswith("rom:") for e in row["escapes"]):
                self.assertTrue(all("values" not in f for f in row["fields"].values()), gid)


class CouplingTable(unittest.TestCase):
    def test_reported_cases(self):
        self.assertIn("xon_task_main", COUPLING["coupled"])
        self.assertIn("esp_wifi_scan_get_cur_ap_info", COUPLING["in_loop"]["esp_mesh_scan_done_vote"])
        self.assertIn("esp_wifi_scan_get_cur_ap_record", COUPLING["in_loop"]["esp_mesh_scan_done_vote"])

    def test_in_loop_callees_are_called_by_that_body(self):
        for body, callees in COUPLING["in_loop"].items():
            self.assertTrue(set(callees) <= set(CALLERS.get(body, {})), body)


@unittest.skipUnless(HAVE_UNICORN, "unicorn not importable here (TwinsUnderUv runs these with it)")
class Twins(unittest.TestCase):
    def test_twinnable_callee_labels_and_twins(self):
        name, cb = find(lambda n, c: c not in untwinnable(n))
        out, twins, off = run_one(name, cb, out_of_set(cb))
        self.assertIn(cb, candidate_reason(out, name))
        self.assertEqual(len(twins), 1)
        twin = twins[0][1]
        self.assertIsNone(candidate_reason(twin, name))
        self.assertIn(int.from_bytes(twin[off:off + 4], "little"), EXACT[cb])

    def test_coupled_callee_labels_without_twin(self):
        name, cb = find(lambda n, c: c in COUPLING["coupled"])
        out, twins, _ = run_one(name, cb, out_of_set(cb))
        self.assertIn(cb, candidate_reason(out, name))
        self.assertEqual(twins, [])

    def test_iterator_callee_labels_without_twin(self):
        name, cb = find(lambda n, c: c in COUPLING["in_loop"].get(n, []) and c not in COUPLING["coupled"])
        out, twins, _ = run_one(name, cb, out_of_set(cb))
        self.assertIn(cb, candidate_reason(out, name))
        self.assertEqual(twins, [])

    def run_args(self, name, args):
        """Label one case of NAME with ARGS and every checked stub slot holding a real result."""
        module = MODULES[targets.TARGETS[name][3]]
        arena = min(module.RET_MAP.values())
        mem = bytearray(max(module.RET_MAP.values()) - arena + 4)
        for other in checked(name):
            off = module.RET_MAP[other] - arena
            mem[off:off + 4] = min(EXACT[other]).to_bytes(4, "little")
        mem = with_adapter(mem, name, arena)
        stub = targets._w5x_stub_domain(name, arena, targets.TARGETS[name][3])
        out_args, out = stub((list(args), bytes(mem)))
        return out_args, out, list(stub.twins)

    def test_argument_no_caller_passes_is_labelled_with_caller_twin(self):
        # _mesh_check_window_close_expire: both call sites pass a0 = 0 or 1 (and a non-constant a1)
        name = "_mesh_check_window_close_expire"
        self.assertEqual(sorted({s["a"][0][0] for s in CALLSITES[name]["sites"]}), [0, 1])
        _, out, twins = self.run_args(name, [5, 0x1234])
        self.assertIn("argument a0 = 0x5", candidate_reason(out, name))
        self.assertEqual(len(twins), 1)
        self.assertEqual(list(twins[0][0]), [0, 0x1234])
        self.assertIsNone(candidate_reason(twins[0][1], name))

    def test_argument_a_caller_passes_is_untouched(self):
        name = "_mesh_check_window_close_expire"
        for a0 in (0, 1):
            _, out, twins = self.run_args(name, [a0, 0xdead])
            self.assertIsNone(candidate_reason(out, name))
            self.assertEqual(twins, [])

    def test_address_site_admits_non_null_and_gives_no_twin(self):
        # mesh_ps_set_new_duty: one site passes a2 = a3 = 0, the other a1 = 0 and two global
        # addresses in a2/a3. "addr" admits only a value pointing into the case memory; a register
        # that needs an address cannot be fixed, so twins come from the constant site.
        name = "mesh_ps_set_new_duty"
        self.assertEqual(sorted(str(s["a"][2]) for s in CALLSITES[name]["sites"]), ["['addr']", "[0]"])
        module = MODULES[targets.TARGETS[name][3]]
        inside = min(module.RET_MAP.values()) + 0x40  # an address inside the case memory
        _, out, _ = self.run_args(name, [0x80, 0, inside, inside])
        self.assertIsNone(candidate_reason(out, name))  # matches the address site: a1 = 0, a2/a3 mapped
        _, out, _ = self.run_args(name, [0x80, 0, inside, 0x24])  # 0x24 is no address
        self.assertIn("argument a", candidate_reason(out, name))
        _, out, twins = self.run_args(name, [0x80, 0, 0, 0x40])
        self.assertIn("argument a", candidate_reason(out, name))
        for args, twin in twins:  # any twin matches a site fully: the first one (a2 = a3 = 0)
            self.assertEqual(list(args)[2:4], [0, 0])

    def screened_global(self, need_twinnable_stub=False):
        """(body, LAYOUT offset of the field, width, allowed values) of some screened global field."""
        for body, loads in sorted(GLOBALS["loads"].items()):
            if body not in targets.TARGETS or targets.TARGETS[body][3] not in MODULES:
                continue
            if need_twinnable_stub and not (checked(body) - untwinnable(body)):
                continue
            module = MODULES[targets.TARGETS[body][3]]
            for gid, off, width in loads:
                row = GLOBALS["objects"][gid]
                field = row["fields"][f"{off}:{width}"]
                if "values" in field and row["name"] in module.LAYOUT:
                    return body, module.LAYOUT[row["name"]][1] + off, width, set(field["values"])
        self.skipTest("no screened global field")

    def global_case(self, body, at, width, value, stub_value=None, stub_cb=None):
        module = MODULES[targets.TARGETS[body][3]]
        arena = min(module.RET_MAP.values())
        size = max(max(module.RET_MAP.values()) - arena + 4, at + width)
        mem = bytearray(size)
        for other in checked(body):
            off = module.RET_MAP[other] - arena
            mem[off:off + 4] = min(EXACT[other]).to_bytes(4, "little")
        if stub_value is not None:
            cb = stub_cb
            off = module.RET_MAP[cb] - arena
            mem[off:off + 4] = stub_value.to_bytes(4, "little")
        if at != 0x840:
            mem = with_adapter(mem, body, arena)
        mem[at:at + width] = value.to_bytes(width, "little")
        # arguments some real site passes (or any, for an unconstrained body)
        row = CALLSITES.get(body, {"unconstrained": ["x"], "sites": []})
        args = [0] * 8
        if not row["unconstrained"] and row["sites"]:
            for k, v in enumerate(row["sites"][0]["a"]):
                if v and isinstance(v[0], int):
                    args[k] = v[0]
                elif v:
                    args[k] = arena + 0x10
        stub = targets._w5x_stub_domain(body, arena, targets.TARGETS[body][3])
        _, out = stub((args, bytes(mem)))
        return out, list(stub.twins)

    def test_global_field_out_of_set_is_labelled_without_twin(self):
        body, at, width, values = self.screened_global()
        bad = next(v for v in (0x5a, 0x77, 0x3) if v not in values)
        out, twins = self.global_case(body, at, width, bad)
        self.assertIn("no in-domain writer stores it", candidate_reason(out, body) or "")
        self.assertEqual(twins, [])
        out, twins = self.global_case(body, at, width, min(values))
        self.assertNotIn("in-domain writer", candidate_reason(out, body) or "")

    def test_stub_twin_withheld_when_a_global_is_out_of_set(self):
        body, at, width, values = self.screened_global(need_twinnable_stub=True)
        cb = sorted(checked(body) - untwinnable(body))[0]
        bad_ret = next(v for v in (0x5a5a5a5a, 0x1234) if v not in EXACT[cb])
        bad = next(v for v in (0x5a, 0x77, 0x3) if v not in values)
        out, twins = self.global_case(body, at, width, min(values), stub_value=bad_ret, stub_cb=cb)
        self.assertEqual(len(twins), 1)  # the global is fine: the stub twin is made
        out, twins = self.global_case(body, at, width, bad, stub_value=bad_ret, stub_cb=cb)
        self.assertIsNotNone(candidate_reason(out, body))
        self.assertEqual(twins, [])

    def test_unconstrained_body_never_labels_arguments(self):
        name = next(n for n, v in sorted(CALLSITES.items()) if "public" in v["unconstrained"]
                    and n in targets.TARGETS and targets.TARGETS[n][3] in MODULES and not checked(n))
        _, out, twins = self.run_args(name, [0x5a5a5a5a] * 8)
        self.assertIsNone(candidate_reason(out, name))
        self.assertEqual(twins, [])

    def test_in_set_value_is_untouched(self):
        name, cb = find(lambda n, c: True)
        out, twins, _ = run_one(name, cb, min(EXACT[cb]))
        self.assertIsNone(candidate_reason(out, name))
        self.assertEqual(twins, [])


@unittest.skipUnless(HAVE_UNICORN, "unicorn not importable here (TwinsUnderUv runs these with it)")
class A1222Screens(unittest.TestCase):
    """Audit A-1222 controls (coordinator rulings 2026-12-22): each new check labels a case the old screen
    admitted, leaves an in-domain one alone, and twins where its rule allows."""

    def case(self, body, fields=(), args=None, adapter=True):
        module = MODULES[targets.TARGETS[body][3]]
        arena = min(module.RET_MAP.values())
        mem = bytearray(0x4000)
        for other in checked(body):
            off = module.RET_MAP[other] - arena
            mem[off:off + 4] = min(EXACT[other]).to_bytes(4, "little")
        if adapter:
            mem = with_adapter(mem, body, arena)
            if "g_log_level" in module.LAYOUT:
                # after esp_wifi_init (adapter installed) a default build's g_log_level is 3 (a1222-fix ruling)
                at = module.LAYOUT["g_log_level"][1]
                mem[at:at + 4] = (3).to_bytes(4, "little")
        for name, off, width, value in fields:
            at = module.LAYOUT[name][1] + off if isinstance(name, str) else name + off
            mem[at:at + width] = value.to_bytes(width, "little")
        if args is None:
            args = [arena + 0x2800, arena + 0x2980, 0, 0]
        stub = targets._w5x_stub_domain(body, arena, targets.TARGETS[body][3])
        _, out = stub((list(args), bytes(mem)))
        return arena, out, list(stub.twins)

    def test_old_screen_admitted_these(self):
        # the census leaves g_log_level, g_mesh_self_organized and g_mesh_ext_cfg+189 unconstrained, and
        # mesh_filter admits g_osi_funcs_p := NULL: without the A-1222 rules none of these is checked
        fields = {o["name"]: o["fields"] for o in GLOBALS["objects"].values()}
        self.assertNotIn("values", fields["g_log_level"]["0:4"])
        self.assertNotIn("values", fields["g_mesh_self_organized"]["0:1"])
        self.assertNotIn("values", fields["g_mesh_ext_cfg"]["189:1"])
        with syspath_guard.rv32_capacity():
            import mesh_filter
        name = "mesh_wifi_event_init"
        base = [(None, bytes(0x4000))]
        self.assertIsNone(mesh_filter.reason(name, base, {"base": 0, "diff": [[0x840, "00000000"]]}))

    def test_null_adapter_labels_non_public_body_without_twin(self):
        arena, out, twins = self.case("mesh_wifi_event_init", adapter=False)
        self.assertIn("NULL OS adapter", candidate_reason(out, "mesh_wifi_event_init") or "")
        self.assertEqual(twins, [])
        _, out, twins = self.case("mesh_wifi_event_init")
        self.assertIsNone(candidate_reason(out, "mesh_wifi_event_init"))
        self.assertEqual(twins, [])

    def test_null_adapter_stays_in_domain_for_a_public_body(self):
        name = next(n for n, v in sorted(CALLSITES.items()) if "public" in v["unconstrained"]
                    and n in targets.TARGETS and targets.TARGETS[n][3] in MODULES and not checked(n)
                    and not GLOBALS["loads"].get(n))
        _, out, _ = self.case(name, adapter=False)
        self.assertIsNone(candidate_reason(out, name))

    def test_log_level_out_of_set_labelled_and_clamped(self):
        body = "mesh_get_subnet_nodes_num"
        _, out, twins = self.case(body, [("g_log_level", 0, 4, 0xca4787af)])
        self.assertIn("global g_log_level+0 = 0xca4787af", candidate_reason(out, body) or "")
        self.assertEqual(len(twins), 1)
        self.assertIsNone(candidate_reason(twins[0][1], body))
        module = MODULES["wave50" if targets.TARGETS[body][3] == "wave50" else "wave51"]
        at = module.LAYOUT["g_log_level"][1]
        self.assertEqual(int.from_bytes(twins[0][1][at:at + 4], "little"), 3)
        _, out, twins = self.case(body, [("g_log_level", 0, 4, 3)])
        self.assertIsNone(candidate_reason(out, body))
        self.assertEqual(twins, [])

    def test_log_level_after_init_is_3(self):
        # a1222-fix ruling 2026-12-22: no public API stores g_log_level after esp_wifi_init, which stores the
        # default Kconfig level 3; with the adapter installed 0, 1, 2 and 7 are labelled and twinned at 3
        body = "mesh_get_subnet_nodes_num"
        at = MODULES[targets.TARGETS[body][3]].LAYOUT["g_log_level"][1]
        for v in (0, 1, 2, 7):
            _, out, twins = self.case(body, [("g_log_level", 0, 4, v)])
            self.assertIn("g_log_level is 3 once the OS adapter is installed", candidate_reason(out, body) or "", v)
            self.assertEqual([int.from_bytes(t[1][at:at + 4], "little") for t in twins], [3], v)
            self.assertIsNone(candidate_reason(twins[0][1], body))

    def test_log_level_post_init_body_ignores_the_adapter_word(self):
        # review 70: {3} for a body an app cannot call directly, even in a case whose adapter word is NULL (that
        # case labels for the adapter only on a path that reads it; a level-0 path never does)
        body = "mesh_get_subnet_nodes_num"
        _, out, _ = self.case(body, [("g_log_level", 0, 4, 0)], adapter=False)
        conds = [c for c in getattr(out, "label_conditions", []) if c.get("name") == "g_log_level"]
        self.assertEqual([c["values"] for c in conds], [[3]])

    def test_log_level_before_init_is_0_or_3(self):
        # a public body with the adapter absent: 0 (before the first esp_wifi_init) and 3 (its window) are in
        # domain; 1 is labelled and twinned at 3
        body = "esp_mesh_get_tx_pending"
        _, out, _ = self.case(body, [("g_log_level", 0, 4, 0)], adapter=False)
        self.assertIsNone(candidate_reason(out, body))
        _, out, _ = self.case(body, [("g_log_level", 0, 4, 3)], adapter=False)
        self.assertIsNone(candidate_reason(out, body))
        _, out, twins = self.case(body, [("g_log_level", 0, 4, 1)], adapter=False)
        self.assertIn("esp_wifi_internal_set_log_level", candidate_reason(out, body) or "")
        at = MODULES[targets.TARGETS[body][3]].LAYOUT["g_log_level"][1]
        self.assertEqual([int.from_bytes(t[1][at:at + 4], "little") for t in twins], [3])

    def test_max_connection_out_of_set_labelled_and_clamped(self):
        body = "mesh_get_subnet_nodes_num"
        _, out, twins = self.case(body, [("g_mesh_ext_cfg", 189, 1, 126)])
        self.assertIn("max_connection", candidate_reason(out, body) or "")
        self.assertEqual(len(twins), 1)
        _, out, _ = self.case(body, [("g_mesh_ext_cfg", 189, 1, 10)])
        self.assertIsNone(candidate_reason(out, body))

    def test_child_mac_null_is_labelled_without_twin(self):
        body = "mesh_get_subnet_nodes_num"
        arena, out, twins = self.case(body, args=[0, 0, 0, 0])
        self.assertIn("child_mac NULL", candidate_reason(out, body) or "")
        self.assertEqual(twins, [])
        _, out, _ = self.case(body, args=[arena + 0x2800, 0, 0, 0])  # NULL nodes_num is a public-API input
        self.assertIsNone(candidate_reason(out, body))

    def test_scan_done_message_fields(self):
        body = "mesh_nwk_process_scan_done"
        arena = min(MODULES[targets.TARGETS[body][3]].RET_MAP.values())
        msg, out_buf = 0x2800, 0x2980
        for ev, ok in ((0, False), (0x1000002, False), (48, False), (43, True), (30, True)):
            _, out, twins = self.case(body, [(msg, 8, 4, ev)])
            self.assertEqual(candidate_reason(out, body) is None, ok, ev)
            self.assertEqual(twins, [])
        _, out, _ = self.case(body, [(msg, 8, 4, 43), (out_buf, 5, 1, 0xff)])
        self.assertIn("out[5] nonzero", candidate_reason(out, body) or "")
        _, out, twins = self.case(body, [(msg, 8, 4, 43), ("g_mesh_self_organized", 0, 1, 6)])
        self.assertIn("g_mesh_self_organized", candidate_reason(out, body) or "")
        self.assertEqual(len(twins), 1)
        self.assertIsNone(candidate_reason(twins[0][1], body))


@unittest.skipUnless(HAVE_UNICORN, "unicorn not importable here (TwinsUnderUv runs these with it)")
class A1222FullScreens(A1222Screens):
    """Audit A-1222-full controls: closed result sets for open-set callees and OS-adapter NVS slots
    (w5x_result_sets.json), argument-memory field and flag rules (w5x_msg_fields.json "nonzero", "mask"),
    the g_mesh_topology value set. Each labels a case the old screen admitted and leaves an in-domain one alone."""

    def arena(self, body):
        return min(MODULES[targets.TARGETS[body][3]].RET_MAP.values())

    def slot(self, body, cb):
        module = MODULES[targets.TARGETS[body][3]]
        return module.RET_MAP[cb] - min(module.RET_MAP.values())

    def test_old_screen_admitted_these(self):
        # the generated tables leave these open: no exact set for esp_mesh_get_child_idx or
        # mesh_is_new_root_invalid, OS-adapter slots are not named callees, g_mesh_topology escapes
        self.assertNotIn("esp_mesh_get_child_idx", EXACT)
        self.assertNotIn("mesh_is_new_root_invalid", EXACT)
        self.assertNotIn("osi_slot_304", CALLERS.get("esp_mesh_nvs_operate", {}))
        fields = {o["name"]: o["fields"] for o in GLOBALS["objects"].values()}
        self.assertNotIn("values", fields["g_mesh_topology"]["0:4"])

    def test_nvs_slot_results(self):
        body = "esp_mesh_nvs_operate"
        for cb in ("osi_slot_300", "osi_slot_304", "osi_slot_308"):
            for v, ok in ((0x4e, False), (0x402800, False), (0x80000000, False), (0, True), (0x1102, True),
                          (0x1105, True), (0xffffffff, True)):
                _, out, twins = self.case(body, [(self.slot(body, cb), 0, 4, v)])
                self.assertEqual(candidate_reason(out, body) is None, ok, (cb, v))
                self.assertEqual(len(twins), 0 if ok else 1, (cb, v))
                if twins:
                    self.assertIsNone(candidate_reason(twins[0][1], body))

    def test_nvs_op_word(self):
        body = "esp_mesh_nvs_operate"
        for op, ok in ((0x40000, False), (4, False), (0, True), (3, True)):
            _, out, twins = self.case(body, [(0x2800, 0, 4, op)])
            self.assertEqual(candidate_reason(out, body) is None, ok, op)
            self.assertEqual(twins, [])

    def test_closed_callee_sets(self):
        A = self.arena("mesh_get_subnet_nodes_list")
        for body, cb, bad, good in (("mesh_get_subnet_nodes_list", "esp_mesh_get_child_idx", 61, (9, 0xffffffff)),
                                    ("mesh_parse_conflict_roots_ie", "mesh_is_new_root_invalid", 0x39d59765, (1,))):
            args = [A + 0x2800, A + 0x2980, 1, 0]
            _, out, twins = self.case(body, [(self.slot(body, cb), 0, 4, bad)], args=args)
            self.assertIn(cb, candidate_reason(out, body) or "")
            # a twin only when the callee is twinnable (esp_mesh_get_child_idx is called in a loop: none)
            self.assertEqual(len(twins), 0 if cb in untwinnable(body) else 1, cb)
            for v in good:
                _, out, _ = self.case(body, [(self.slot(body, cb), 0, 4, v)], args=args)
                self.assertIsNone(candidate_reason(out, body), (cb, v))

    def test_topology_set_and_twin(self):
        body = "mesh_parse_conflict_roots_ie"
        A = self.arena(body)
        args = [A + 0x2800, A + 0x2980, A + 0x2a00, 0]
        _, out, twins = self.case(body, [("g_mesh_topology", 0, 4, 0x402601)], args=args)
        self.assertIn("g_mesh_topology", candidate_reason(out, body) or "")
        self.assertEqual(len(twins), 1)
        at = MODULES[targets.TARGETS[body][3]].LAYOUT["g_mesh_topology"][1]
        self.assertEqual(int.from_bytes(twins[0][1][at:at + 4], "little"), 1)
        _, out, _ = self.case(body, [("g_mesh_topology", 0, 4, 1)], args=args)
        self.assertIsNone(candidate_reason(out, body))

    def test_wrapper_checked_arguments(self):
        A = self.arena("mesh_parse_conflict_roots_ie")
        self.assertEqual(A, self.arena("mesh_get_subnet_nodes_list"))
        for body, args, ok in (("mesh_parse_conflict_roots_ie", [0, A + 0x2980, A + 0x2a00, 0], False),
                               ("mesh_parse_conflict_roots_ie", [A + 0x2800, A + 0x2980, 0, 0], False),
                               ("mesh_parse_conflict_roots_ie", [A + 0x2800, 0, A + 0x2a00, 0], True),  # NULL IE: in domain
                               ("mesh_get_subnet_nodes_list", [A + 0x2800, A + 0x2980, 0, 0], False),
                               ("mesh_get_subnet_nodes_list", [A + 0x2800, 0, 2, 0], False),
                               ("mesh_get_subnet_nodes_list", [A + 0x2800, A + 0x2980, 2, 0], True)):
            _, out, twins = self.case(body, args=args)
            self.assertEqual(candidate_reason(out, body) is None, ok, (body, args))
            self.assertEqual(twins, [])

    def test_send_process_flag(self):
        body = "mesh_send_process_flag"
        A = self.arena(body)
        data = [(0x2800, 0, 4, A + 0x2b00)]
        for args, fields, ok in (([0, 2], (), False), ([A + 0x2800, 2], (), False),  # ctx NULL, ctx->data NULL
                                 ([A + 0x2800, 0x10], data, False), ([A + 0x2800, 1], data, False), ([A + 0x2800, 0], data, False),
                                 ([A + 0x2800, 2], data, True), ([A + 0x2800, 8], data, True), ([A + 0x2800, 0x101a], data, True)):
            _, out, twins = self.case(body, fields, args=args)
            self.assertEqual(candidate_reason(out, body) is None, ok, (args, fields))
            self.assertEqual(twins, [])

    def test_exclude_condition_realizes_only_on_excluded_values(self):
        with syspath_guard.rv32_capacity():
            import label_realize
        c = {"values": [], "exclude": [0]}
        self.assertTrue(label_realize.global_realized(c, 0))
        self.assertFalse(label_realize.global_realized(c, 0x402b00))
        self.assertTrue(label_realize.global_realized({"values": [0, 1]}, 2))


@unittest.skipIf(HAVE_UNICORN, "Twins ran in this process")
class TwinsUnderUv(unittest.TestCase):
    def test_twins_with_pinned_unicorn(self):
        uv = shutil.which("uv")
        if not uv:
            self.skipTest("needs uv (pinned unicorn) or unicorn importable")
        here = Path(__file__).resolve().parent
        p = subprocess.run([uv, "run", "-q", "--no-project", "--with", "pyelftools==0.33", "--with", "unicorn==2.1.4",
                            "python", "-B", "-m", "unittest", "-v", "test_w5x_stub_domain.Twins", "test_w5x_stub_domain.A1222Screens",
                            "test_w5x_stub_domain.A1222FullScreens"],
                           cwd=here, capture_output=True, text=True, timeout=900,
                           env=dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [str(here), os.environ.get("PYTHONPATH")]))))
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        names = [n for n in dir(Twins) if n.startswith("test_")] + [n for n in dir(A1222Screens) if n.startswith("test_")]
        names += [n for n in vars(A1222FullScreens) if n.startswith("test_")]
        # the withheld-twin test needs a body with both a screened global field and a twinnable
        # stub; the current tables have none, so it may skip. Every other test must pass.
        may_skip = {"test_stub_twin_withheld_when_a_global_is_out_of_set"}
        for n in names:
            line = next((l for l in p.stderr.splitlines() if l.startswith(n + " ")), "")
            if n in may_skip:
                self.assertTrue(line.endswith(" ok") or " skipped " in line, (n, line))
            else:
                self.assertTrue(line.endswith(" ok"), (n, line))


if __name__ == "__main__":
    unittest.main()

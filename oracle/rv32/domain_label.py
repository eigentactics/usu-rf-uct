# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Beyond-domain case labels and their branch accounting, shared by verify.py and verify_ble_mesh.py.

A fixture case may lie outside a body's real input domain (for example a NULL OS adapter,
which esp_wifi_init always installs) and still be worth running: it shows that the C's own
guards match retail. Such a case carries a label, `beyond_domain`, whose value is the
reason. One rule applies in every verifier:

- a labelled case runs and is compared exactly like any other case. In the RV32 verifier (verify.py)
  a behaviour mismatch is reported in the receipt (`beyond_domain_mismatches`) and does not fail the
  body only when the case's label is realized on its retail run: today only screen (iv)'s code load
  (image_load.py), which happens on the run by construction (coordinator rulings 2026-12-20, review 45,
  `mismatch_fails`). Retail and candidate then read their own, different, code bytes. A mismatch on a
  statically labelled case, an unlabelled mismatch and an infrastructure error on any case still fail.
  verify_ble_mesh.py and the opt-in ROM-real pass keep the old rule: any mismatch fails;
- its branch outcomes never count toward branch coverage, and it is never the negative
  control;
- the receipt lists the labelled cases and the branch sites whose missing outcome only
  labelled cases reached, with the reason. Those sites stay one-way; no exemption is
  needed or added for them.

How a case carries the label:
- generated cases: `label(memory, reason)` returns the case memory with the label set
  (memory stays the same bytes, so case streams and retail observations do not change);
- stored cases (JSON): the entry key "beyond_domain": "<reason>".
"""

KEY = "beyond_domain"


class LabelledMemory(bytes):
    """Case arena bytes that carry a beyond-domain label (and no other case extras)."""
    overlay = ()
    ret_by_cb = None
    fill_by_cb = None


def label(memory, reason):
    """The same case memory, labelled beyond-domain for `reason`."""
    if not reason:
        raise ValueError("a beyond-domain label needs a reason")
    cls = LabelledMemory if type(memory) in (bytes, bytearray) else type(memory)
    out = cls(memory)
    out.__dict__.update(getattr(memory, "__dict__", {}))
    setattr(out, KEY, reason)
    return out


COND_KEY = "label_conditions"


def conditional(memory, conditions):
    """The same case memory, carrying CONDITIONS (label_realize.py): candidate labels that apply only if the
    retail run realizes them (review 45 R1)."""
    cls = LabelledMemory if type(memory) in (bytes, bytearray) else type(memory)
    out = cls(memory)
    out.__dict__.update(getattr(memory, "__dict__", {}))
    setattr(out, COND_KEY, list(conditions))
    return out


def conditions_of(case):
    """The conditions a case memory or stored JSON entry carries ([] if none)."""
    if isinstance(case, dict):
        return list(case.get(COND_KEY) or [])
    return list(getattr(case, COND_KEY, None) or [])


def reason_of(case):
    """The label's reason for a case's memory object or stored JSON entry, else None."""
    if isinstance(case, dict):
        return case.get(KEY) or None
    return getattr(case, KEY, None) or None


BEHAVIOUR = 22   # verify.py's behavior_failure exit code


def case_label(static, code_load, realized_conditions):
    """The label a case's outcomes carry (None: in domain). STATIC: a label fixed before the run (another
    family's screen); CODE_LOAD: screen (iv)'s realized code load, else None; REALIZED_CONDITIONS: the
    reasons of the conditions this run realized (label_realize.Session.finish). An unrealized condition
    never labels (review 45 R1). Review 47 R-D: a code load first, as it explains a divergence."""
    if static:
        return static
    return code_load or (realized_conditions[0] if realized_conditions else None)


def mismatch_fails(code, reason, receipt, index, realized=None):
    """Whether verify.py's comparison result CODE (0 equal, 22 behaviour mismatch, other: infrastructure)
    on case INDEX fails the body. A behaviour mismatch is excused, moved from the receipt's
    case/diagnostic into `beyond_domain_mismatches`, only when REALIZED holds the reason of screen (iv)'s
    code load realized on this case's retail run (image_load.py). A static label (REASON) excuses nothing
    (review 45), and neither does a realized stub/global/argument condition: it labels the case, so its
    outcomes do not count, but tying an excuse to the divergence (review 47 R-C) is a later batch."""
    if code == BEHAVIOUR and realized:
        receipt.setdefault("beyond_domain_mismatches", []).append(
            {"case": index, "reason": realized, "label": reason, "diagnostic": receipt.pop("diagnostic", None)})
        receipt.pop("case", None)
        return False
    return bool(code)


class Accounting:
    """Keeps labelled cases' branch outcomes out of a Machine's `edges` (pc -> set of
    successors). Call `before(edges)` ahead of a labelled run and `after(index, reason,
    edges)` once it has been compared: it returns the edges to keep (the snapshot) and
    remembers the outcomes the labelled case added."""

    def __init__(self):
        self.cases = []        # [(case index, reason)]
        self.extra = {}        # pc -> {successor: reason} reached only by labelled cases

    @staticmethod
    def before(edges):
        return {pc: set(t) for pc, t in edges.items()}

    def after(self, index, reason, edges, snapshot):
        self.cases.append((index, reason))
        for pc, targets in edges.items():
            for t in targets - snapshot.get(pc, set()):
                self.extra.setdefault(pc, {}).setdefault(t, reason)
        return snapshot

    def completes(self, pc, edges):
        """True when the in-domain outcomes at pc plus the labelled ones are both outcomes."""
        return len(edges.get(pc, set()) | set(self.extra.get(pc, {}))) == 2

    def receipt(self, entry, edges):
        """Receipt fields: the labelled cases, and every site left one-way in-domain whose
        other outcome only labelled cases reached (with their reasons)."""
        sites = {}
        for pc, targets in sorted(self.extra.items()):
            missing = {t: r for t, r in targets.items() if t not in edges.get(pc, set())}
            if missing and len(edges.get(pc, set())) != 2:
                sites[hex(pc - entry)] = {
                    "outcomes": sorted(hex(t - entry) for t in missing),
                    "reasons": sorted(set(missing.values())),
                }
        return {
            "beyond_domain_cases": [{"case": i, "reason": r} for i, r in self.cases],
            "beyond_domain_sites": sites,
        }

# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""How many bytes spmem compares behind a stack-pointer argument (section-spmem.md).

The body-written run alone measures frame layout: it continues past the object into register
spills and neighbouring locals the body also wrote. The extent of each "SP" argument comes
from the candidate C's DWARF instead, from a second build with -g whose code must be
byte-identical to the graded build's (identical_text; verify.py fails closed otherwise):

  type    the callee's parameter is a pointer to a sized type: extent = max(sizeof(pointee),
          what is left of the covering local). The interface fixes the pointee size, so an
          undersized local in the C cannot shrink the window.
  length  the pointee has no size (void, char, an incomplete struct) and the callee's next
          integer parameter is named as a length (LENGTH_NAMES; only where a definition in
          the candidate names it), or the callee is a memcpy-style one (LENGTH_REG): extent =
          that register's value at the call.
  local   no size from the interface: extent = what is left of the covering local (an
          address-taken variable of the function under test or one inlined into it, located
          at DW_OP_fbreg off from DW_OP_call_frame_cfa, which is the entry sp). Counted
          separately: here the body defines its own window.
  fallback none of the above: spmem compares the body-written run, with prologue spills
          masked, exactly (length included).

Call sites are found by return address (DW_AT_call_return_pc / DW_AT_low_pc of the GNU form),
which is the ra the callee sees, since the -g build's code is the graded build's.
"""
from elftools.dwarf.dwarf_expr import DWARFExprParser
from elftools.elf.elffile import ELFFile

# Callees whose byte count is a fixed register: name -> length register. GCC leaves parameter
# names off the DWARF of extern declarations, so LENGTH_NAMES only applies where a definition
# in the candidate names them.
LENGTH_REG = {"memcpy": 2, "memmove": 2, "memset": 2, "memcmp": 2, "bzero": 1}
LENGTH_NAMES = {"len", "length", "size", "n", "nbytes", "count", "data_len", "buf_len", "len_bytes"}
STRIP = ("DW_TAG_typedef", "DW_TAG_const_type", "DW_TAG_volatile_type", "DW_TAG_restrict_type",
         "DW_TAG_atomic_type")


def _strip(die):
    while die is not None and die.tag in STRIP:
        die = die.get_DIE_from_attribute("DW_AT_type") if "DW_AT_type" in die.attributes else None
    return die


def type_size(die):
    """Byte size of a type DIE, or None (void, incomplete, unknown)."""
    die = _strip(die)
    if die is None or "DW_AT_declaration" in die.attributes:
        return None
    if "DW_AT_byte_size" in die.attributes:
        return die.attributes["DW_AT_byte_size"].value
    if die.tag == "DW_TAG_array_type":
        elem = type_size(die.get_DIE_from_attribute("DW_AT_type"))
        if elem is None:
            return None
        n = 1
        for sub in die.iter_children():
            if sub.tag != "DW_TAG_subrange_type":
                continue
            if "DW_AT_count" in sub.attributes:
                n *= sub.attributes["DW_AT_count"].value
            elif "DW_AT_upper_bound" in sub.attributes:
                n *= sub.attributes["DW_AT_upper_bound"].value + 1
            else:
                return None
        return elem * n
    return None


def pointee_size(param_type):
    """sizeof(*p) for a pointer parameter type; None if it carries no size. Byte-sized scalars
    (char, uint8_t) and void carry none: they are how a buffer of any length is passed."""
    ptr = _strip(param_type)
    if ptr is None or ptr.tag != "DW_TAG_pointer_type" or "DW_AT_type" not in ptr.attributes:
        return None
    target = _strip(ptr.get_DIE_from_attribute("DW_AT_type"))
    if target is None or target.tag == "DW_TAG_base_type" and target.attributes.get("DW_AT_byte_size").value == 1:
        return None
    return type_size(target)


def _is_integer(param_type):
    t = _strip(param_type)
    return t is not None and t.tag in ("DW_TAG_base_type", "DW_TAG_enumeration_type")


def _name(die):
    a = die.attributes.get("DW_AT_name")
    return a.value.decode() if a else None


def identical_text(graded, debug):
    """None if every allocated executable section of the two ELFs holds the same bytes at the
    same address, else a description of the first difference."""
    def text(path):
        with open(path, "rb") as f:
            elf = ELFFile(f)
            return {s.name: (s["sh_addr"], s.data()) for s in elf.iter_sections()
                    if s["sh_flags"] & 0x4 and s["sh_flags"] & 0x2}  # SHF_EXECINSTR, SHF_ALLOC
    a, b = text(graded), text(debug)
    if a.keys() != b.keys():
        return f"executable sections differ: {sorted(a.keys() ^ b.keys())}"
    for name in sorted(a):
        if a[name] != b[name]:
            return f"{name}: code differs between the graded and the -g build"
    return None


class Extents:
    """DWARF facts of one candidate image: covering locals of FUNCTION and call-site parameter
    types, keyed by return address."""

    def __init__(self, path, function, entry_sp):
        self.locals = []     # (lo, hi, scope): stack range of an address-taken variable, and the
                             # pc ranges of its innermost lexical block (None: the whole function).
                             # GCC gives disjoint-scope locals one slot (mesh_set_type: mode and
                             # network both at fbreg -24), so a lookup must respect scope.
        self.sites = {}      # return pc -> [(param name, param type DIE), ...]; None: unknown callee
        self.callees = {}    # return pc -> callee name (None: indirect call)
        self.entry_sp = entry_sp
        with open(path, "rb") as f:
            elf = ELFFile(f)
            if not elf.has_dwarf_info():
                raise ValueError(f"{path}: no DWARF")
            # The function under test by address: its C may carry an asm label, so the DWARF
            # name can differ from the graded symbol (wapi_check_mic_rv32 for wapi_check_mic).
            found = elf.get_section_by_name(".symtab").get_symbol_by_name(function)
            entry = {sym["st_value"] for sym in found or () if sym["st_shndx"] != "SHN_UNDEF"}
            dwarf = elf.get_dwarf_info()
            self._ranges = dwarf.range_lists()
            for cu in dwarf.iter_CUs():
                self._cu = cu
                parser = DWARFExprParser(cu.structs)
                for die in cu.get_top_DIE().iter_children():
                    if die.tag != "DW_TAG_subprogram" or "DW_AT_low_pc" not in die.attributes:
                        continue
                    target = die.attributes["DW_AT_low_pc"].value in entry
                    self._walk(die, parser, target and self._cfa_frame(die, parser), None)

    @staticmethod
    def _cfa_frame(die, parser):
        fb = die.attributes.get("DW_AT_frame_base")
        if fb is None or fb.form != "DW_FORM_exprloc":
            return False
        ops = parser.parse_expr(fb.value)
        return len(ops) == 1 and ops[0].op_name == "DW_OP_call_frame_cfa"

    def _scope(self, die):
        """The pc ranges [(lo, hi), ...] a lexical block or inlined subroutine covers, or None."""
        a = die.attributes
        if "DW_AT_low_pc" in a and "DW_AT_high_pc" in a:
            lo = a["DW_AT_low_pc"].value
            hi = a["DW_AT_high_pc"].value
            if a["DW_AT_high_pc"].form not in ("DW_FORM_addr",):
                hi = lo + hi  # DWARF 4+: high_pc is an offset from low_pc
            return [(lo, hi)]
        if "DW_AT_ranges" in a and self._ranges is not None:
            top = self._cu.get_top_DIE().attributes
            base = top["DW_AT_low_pc"].value if "DW_AT_low_pc" in top else 0
            out = []
            for entry in self._ranges.get_range_list_at_offset(a["DW_AT_ranges"].value, cu=self._cu):
                if hasattr(entry, "base_address"):
                    base = entry.base_address
                elif hasattr(entry, "begin_offset"):
                    absolute = getattr(entry, "is_absolute", False)
                    lo = entry.begin_offset if absolute else base + entry.begin_offset
                    hi = entry.end_offset if absolute else base + entry.end_offset
                    out.append((lo, hi))
            return out or None
        return None

    def _walk(self, die, parser, own_frame, scope):
        for child in die.iter_children():
            if own_frame and child.tag in ("DW_TAG_variable", "DW_TAG_formal_parameter"):
                loc = child.attributes.get("DW_AT_location")
                if loc is not None and loc.form == "DW_FORM_exprloc" and "DW_AT_type" in child.attributes:
                    ops = parser.parse_expr(loc.value)
                    size = type_size(child.get_DIE_from_attribute("DW_AT_type"))
                    if len(ops) == 1 and ops[0].op_name == "DW_OP_fbreg" and size:
                        lo = self.entry_sp + ops[0].args[0]
                        self.locals.append((lo, lo + size, scope))
            elif child.tag in ("DW_TAG_call_site", "DW_TAG_GNU_call_site"):
                pc = child.attributes.get("DW_AT_call_return_pc") or child.attributes.get("DW_AT_low_pc")
                origin = None
                for attr in ("DW_AT_call_origin", "DW_AT_abstract_origin"):
                    if attr in child.attributes:
                        origin = child.get_DIE_from_attribute(attr)
                        break
                if pc is not None:
                    self.sites[pc.value] = self._params(origin)
                    self.callees[pc.value] = _name(origin) if origin is not None else None
            if child.has_children:
                # Lexical blocks and inlined subroutines share the function's frame; their
                # variables are live only inside the block's pc ranges.
                inner = scope
                if child.tag in ("DW_TAG_lexical_block", "DW_TAG_inlined_subroutine"):
                    inner = self._scope(child) or scope
                self._walk(child, parser, own_frame, inner)

    @staticmethod
    def _params(origin):
        if origin is None:
            return None
        while "DW_AT_abstract_origin" in origin.attributes or "DW_AT_specification" in origin.attributes:
            attr = "DW_AT_abstract_origin" if "DW_AT_abstract_origin" in origin.attributes else "DW_AT_specification"
            origin = origin.get_DIE_from_attribute(attr)
        params = []
        for p in origin.iter_children():
            if p.tag == "DW_TAG_formal_parameter":
                params.append((_name(p), p.get_DIE_from_attribute("DW_AT_type") if "DW_AT_type" in p.attributes else None))
        return params

    def local_rest(self, address, pc=None):
        """Bytes from ADDRESS to the end of the address-taken local that covers it and is in
        scope at PC (the call instruction), or None."""
        best = None
        for lo, hi, scope in self.locals:
            if not lo <= address < hi:
                continue
            if pc is not None and scope is not None and not any(a <= pc < b for a, b in scope):
                continue
            best = max(best or 0, hi - address)
        return best

    def extent(self, ra, reg, address, read_reg):
        """(class, bytes) for the stack-pointer argument in register a<REG> of the call that
        returns to RA. read_reg(i) reads a<i> at the call."""
        local = self.local_rest(address, ra - 1)  # ra - 1 lies in the call instruction
        params = self.sites.get(ra)
        if params is not None and reg < len(params):
            size = pointee_size(params[reg][1])
            if size:
                return "type", max(size, local or 0)
            nxt = params[reg + 1] if reg + 1 < len(params) else None
            if nxt and nxt[0] in LENGTH_NAMES and _is_integer(nxt[1]):
                return "length", read_reg(reg + 1)
        callee = self.callees.get(ra)
        if callee in LENGTH_REG and reg < LENGTH_REG[callee]:
            return "length", read_reg(LENGTH_REG[callee])
        if local:
            return "local", local
        return "fallback", None

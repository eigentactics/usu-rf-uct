# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Describe the coherent 2.4 GHz RAIL descriptor and its relocation closure."""

from hashlib import sha256
import struct

from .objects import CONFIG, data_signature, read_member

ROOT = "ieee802154_2p4_coherent_channelConfig"
RODATA = ".rodata."
QUALIFIERS = {"DW_TAG_const_type", "DW_TAG_volatile_type", "DW_TAG_typedef"}
R_ARM_ABS32 = 2


def layout(die):
    alias = None
    while die.tag in QUALIFIERS:
        if die.tag == "DW_TAG_typedef" and alias is None:
            alias = die.attributes["DW_AT_name"].value.decode()
        die = die.get_DIE_from_attribute("DW_AT_type")
    if die.tag == "DW_TAG_array_type":
        name, size, fields, _ = layout(die.get_DIE_from_attribute("DW_AT_type"))
        return f"{name}[]", size, fields, True
    size = die.attributes["DW_AT_byte_size"].value
    name = alias or die.attributes["DW_AT_name"].value.decode()
    fields = {member.attributes["DW_AT_data_member_location"].value:
              member.attributes["DW_AT_name"].value.decode()
              for member in die.iter_children() if member.tag == "DW_TAG_member"}
    return name, size, fields, False


def graph(pinned):
    elf = read_member(pinned[CONFIG], "rail_config.o")
    contents, relocations, exports = data_signature(elf)
    variables = {}
    for unit in elf.get_dwarf_info().iter_CUs():
        for die in unit.iter_DIEs():
            if die.tag != "DW_TAG_variable" or "DW_AT_location" not in die.attributes:
                continue
            declaration = (die.get_DIE_from_attribute("DW_AT_specification")
                           if "DW_AT_specification" in die.attributes else die)
            name = declaration.attributes["DW_AT_name"].value.decode()
            typed = die if "DW_AT_type" in die.attributes else declaration
            variables[name] = typed.get_DIE_from_attribute("DW_AT_type")

    nodes = {}
    pending = [RODATA + ROOT]
    while pending:
        section = pending.pop()
        if section in nodes:
            continue
        flags, alignment, size, section_type, data = contents[section]
        type_name, element_size, fields, is_array = layout(variables[section.split(".", maxsplit=2)[2]])
        if size % element_size or (not is_array and size != element_size):
            raise ValueError(f"{section} size disagrees with the DWARF layout")

        edges = []
        for offset, kind, target, addend in relocations.get(section, ()):
            if kind != R_ARM_ABS32 or not isinstance(target, tuple) or addend is not None:
                raise ValueError(f"unexpected relocation in {section}")
            target_section, target_offset = target
            target_offset += struct.unpack_from("<I", data, offset)[0]
            if target_offset >= contents[target_section][2]:
                raise ValueError(f"{section} relocation points past {target_section}")
            index, field_offset = divmod(offset, element_size)
            field = fields[field_offset] if fields else ""
            if is_array:
                field = f"[{index}]" + (f".{field}" if field else "")
            edges.append({"offset": offset, "field": field,
                          "target": target_section, "target_offset": target_offset})
            pending.append(target_section)

        nodes[section] = {"type": type_name, "elements": size // element_size, "fields": fields,
                          "size": size, "alignment": alignment, "flags": flags,
                          "section_type": section_type, "bytes_sha256": sha256(data).hexdigest(),
                          "exports": sorted(row[0] for row in exports if row[4] == section),
                          "relocations": edges}

    return {"root": RODATA + ROOT, "nodes": nodes, "member_sections": len(contents),
            "member_relocations": sum(map(len, relocations.values()))}

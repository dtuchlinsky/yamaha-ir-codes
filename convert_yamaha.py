import csv
import re

def parse_yamaha_nec(code_str):
    code_str = code_str.strip()
    if "-" not in code_str:
        return None
    addr_hex, cmd_hex = code_str.split("-", 1)
    if not re.fullmatch(r"[0-9a-fA-F]{2,4}", addr_hex) or not re.fullmatch(r"[0-9a-fA-F]{2,4}", cmd_hex):
        return None

    # Parse Address (1 byte = standard NEC, 2 bytes = NECext)
    a1 = int(addr_hex[0:2], 16)
    if len(addr_hex) == 4:
        a2 = int(addr_hex[2:4], 16)
        protocol = "NECext"
        addr_bytes = f"{a1:02X} {a2:02X} 00 00"
    else:
        protocol = "NEC"
        addr_bytes = f"{a1:02X} 00 00 00"

    # Parse Command (Yamaha uses 2-byte commands when inverse check bit is modified)
    c1 = int(cmd_hex[0:2], 16)
    if len(cmd_hex) == 4:
        c2 = int(cmd_hex[2:4], 16)
        if (c1 ^ c2) != 0xFF:
            protocol = "NECext"
            if len(addr_hex) == 2:
                addr_bytes = f"{a1:02X} {(a1 ^ 0xFF):02X} 00 00"
            cmd_bytes = f"{c1:02X} {c2:02X} 00 00"
        else:
            cmd_bytes = f"{c1:02X} 00 00 00"
    else:
        cmd_bytes = f"{c1:02X} 00 00 00"

    return protocol, addr_bytes, cmd_bytes

with open("yamaha_rxv_300.csv", mode="r", encoding="utf-8-sig") as infile, \
     open("yamaha_rxv_300_melodious.ir", mode="w", encoding="utf-8") as outfile:

    outfile.write("Filetype: IR signals file\nVersion: 1\n#\n")
    reader = csv.DictReader(infile)

    for row in reader:
        # Skip commented-out rows or non-receiver devices if desired
        export_comment = (row.get("Export Comment") or "").strip()
        if export_comment.startswith("#"):
            continue

        code = (row.get("ID1 Code") or "").strip()
        parsed = parse_yamaha_nec(code)
        if not parsed:
            continue

        protocol, addr_bytes, cmd_bytes = parsed
        func_group = (row.get("Function Group") or "").strip()
        func_name = (row.get("Function Name") or "").strip()
        zone = (row.get("Zone") or "").strip()

        # Build a clean, unique button name
        parts = [p for p in (zone if zone != "-" else "", func_group, func_name) if p]
        btn_name = "_".join(parts).replace(" ", "_")

        outfile.write(f"name: {btn_name}\n")
        outfile.write("type: parsed\n")
        outfile.write(f"protocol: {protocol}\n")
        outfile.write(f"address: {addr_bytes}\n")
        outfile.write(f"command: {cmd_bytes}\n#\n")

print("Done! Saved to yamaha_rxv_melodious.ir")

import csv
import io

def parse_csv(file_bytes: bytes):
    text = file_bytes.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))

    required = {"name", "address"}
    if not required.issubset(reader.fieldnames):
        raise ValueError("CSV must include: name, address")

    rows = []
    for line in reader:
        rows.append({
            "name": (line.get("name") or "").strip(),
            "address": (line.get("address") or "").strip(),
            "phone": (line.get("phone") or "").strip()
        })
    return rows

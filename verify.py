import json

with open("participants.json", "r", encoding="utf-8") as f:
    data = json.load(f)

invalid_ids = []

for entry in data:
    student_id = entry.get("id", "")

    # Check for spaces
    if " " in student_id or student_id != student_id.strip():
        invalid_ids.append(entry)

# Print results
for e in invalid_ids:
    print("Invalid ID:", repr(e["id"]), "| Full entry:", e)

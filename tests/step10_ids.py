import requests, json
BASE = "https://7d57170e-0952-4c60-a147-5169e4897b46.preview.emergentagent.com"
s = requests.Session()
s.post(BASE + "/api/v1/auth/login", json={"email": "manager@demo.fieldcollect", "password": "Demo-najcS0K1BuQVIEVF"})
for e in s.get(BASE + "/api/v1/exceptions").json()["items"]:
    print("EXC", e["id"], e["exception_type"], e["status"], e["borrower"]["borrower_ref"])
for c in s.get(BASE + "/api/v1/cases").json()["items"]:
    print("CASE", c["id"], c["status"], c["borrower_ref"], c["agent_name"])
for b in s.get(BASE + "/api/v1/borrowers").json()["items"]:
    print("BRW", b["id"], b["borrower_ref"], b["verification_status"])
for r in s.get(BASE + "/api/v1/recommendations").json()["items"]:
    print("REC", r["id"], r["borrower_ref"], r["action"], r.get("approval_status"))

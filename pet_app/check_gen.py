import urllib.request, json, sys
pid = sys.argv[1] if len(sys.argv) > 1 else "63cdd0f6-b296-4bab-aad8-1cbc4d7d6d19"
req = urllib.request.Request(f"http://127.0.0.1:8188/history/{pid}")
with urllib.request.urlopen(req, timeout=5) as r:
    h = json.loads(r.read())
entry = h.get(pid, {})
status = entry.get("status", {}).get("status_str", "unknown")
print(f"Status: {status}")
if status == "success":
    for nid, out in entry.get("outputs", {}).items():
        for img in out.get("images", []):
            print(f"Image: {img['filename']}")
elif status == "error":
    for m in entry.get("status", {}).get("messages", []):
        if len(m) > 2 and isinstance(m[2], dict):
            print("Error:", m[2].get("exception_message", m[2]))
        elif len(m) > 1:
            print(f"Msg type: {m[0]}, content: {m[1]}")

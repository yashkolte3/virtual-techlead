"""E2E test: create project, upload a small zip, verify pipeline runs."""
import zipfile, io, json, time, http.client

HOST = "localhost"
PORT = 8000

def api(method, path, body=None, headers=None):
    conn = http.client.HTTPConnection(HOST, PORT)
    hdrs = headers or {}
    if body and isinstance(body, dict):
        body = json.dumps(body).encode()
        hdrs["Content-Type"] = "application/json"
    conn.request(method, path, body=body, headers=hdrs)
    resp = conn.getresponse()
    data = resp.read().decode()
    if resp.status >= 400:
        print(f"  HTTP {resp.status}: {data[:200]}")
        return None
    return json.loads(data) if data else None

# Step 1: Create project
print("1. Creating project...")
project = api("POST", "/api/projects", {"name": "e2e-test", "description": "E2E test"})
if not project:
    print("FAILED to create project")
    exit(1)
PROJECT_ID = project["id"]
print(f"   Created: {PROJECT_ID} status={project['status']}")

# Step 2: Build and upload zip
print("2. Uploading zip...")
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w") as zf:
    zf.writestr("main.py", "import utils\n\ndef main():\n    print(utils.greet('World'))\n\nif __name__ == '__main__':\n    main()\n")
    zf.writestr("utils.py", "def greet(name: str) -> str:\n    return f'Hello, {name}!'\n\ndef add(a: int, b: int) -> int:\n    return a + b\n")
buf.seek(0)
zip_bytes = buf.read()

boundary = "----TestBoundary12345"
body = (
    f"--{boundary}\r\n"
    f'Content-Disposition: form-data; name="file"; filename="test.zip"\r\n'
    f"Content-Type: application/zip\r\n\r\n"
).encode() + zip_bytes + f"\r\n--{boundary}--\r\n".encode()

result = api("POST", f"/api/projects/{PROJECT_ID}/upload", body=body,
             headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
if not result:
    print("FAILED to upload")
    exit(1)
print(f"   Upload: status={result['status']}, files={result['file_count']}")

# Step 3: Poll for completion
print("3. Polling...")
for i in range(40):
    time.sleep(2)
    project = api("GET", f"/api/projects/{PROJECT_ID}")
    if not project:
        print("  Poll failed")
        continue
    s = project["status"]
    print(f"   Poll {i+1}: status={s}")
    if s in ("ready", "failed"):
        break

# Step 4: Verify
if project["status"] == "ready":
    print("4. Fetching graph...")
    graph = api("GET", f"/api/projects/{PROJECT_ID}/graph")
    if graph:
        print(f"   SUCCESS: {len(graph['nodes'])} nodes, {len(graph['edges'])} edges, {len(graph['layers'])} layers, {len(graph['tour'])} tour steps")
        for n in graph["nodes"][:5]:
            print(f"     - [{n['type']}] {n['name']}: {n.get('summary', '')[:60]}")
    else:
        print("   FAILED to fetch graph")
elif project["status"] == "failed":
    print(f"4. FAILED - check server logs")
else:
    print(f"4. STUCK at status={project['status']} after polling")

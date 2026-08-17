"""Tests for the FastAPI app's core endpoints, run with no AI provider
configured (see conftest.py) so they never make real network calls."""


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "CodePilot Nexus"
    # Health must never require or expose a key.
    assert "sk-" not in str(data)


def test_providers_endpoint_never_exposes_keys(client):
    response = client.get("/api/providers")
    assert response.status_code == 200
    data = response.json()
    assert "sk-" not in str(data)
    assert set(data["providers"].keys()) == {"openai", "anthropic", "gemini"}
    for info in data["providers"].values():
        assert info["configured"] is False  # no keys configured in test env
    assert data["configured"] == []


def test_index_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "CodePilot Nexus" in response.text


def test_explain_without_provider_returns_friendly_502(client):
    response = client.post("/api/explain", json={"code": "def f(): return 1", "language": "python", "provider": "auto"})
    assert response.status_code == 502
    assert "AI provider" in response.json()["detail"]


def test_explicit_provider_without_key_returns_specific_message(client):
    response = client.post("/api/explain", json={"code": "def f(): return 1", "language": "python", "provider": "openai"})
    assert response.status_code == 502
    assert "OpenAI is not configured" in response.json()["detail"]


def test_empty_code_returns_422(client):
    response = client.post("/api/explain", json={"code": "", "language": "python", "provider": "auto"})
    assert response.status_code == 422


def test_missing_code_b_returns_422(client):
    response = client.post("/api/compare", json={"code_a": "x = 1", "language": "python", "provider": "auto"})
    assert response.status_code == 422


def test_oversized_code_returns_400(client):
    huge_code = "x = 1\n" * 20000  # well over MAX_CODE_LENGTH default of 60,000
    response = client.post("/api/explain", json={"code": huge_code, "language": "python", "provider": "auto"})
    assert response.status_code == 400
    assert "too long" in response.json()["detail"]


def test_upload_valid_python_file(client):
    files = {"file": ("sample.py", b"def add(a, b):\n    return a + b\n", "text/x-python")}
    response = client.post("/api/upload", files=files)
    assert response.status_code == 200
    data = response.json()
    assert data["language"] == "python"
    assert "def add" in data["content"]


def test_upload_unsupported_extension_returns_400(client):
    files = {"file": ("virus.exe", b"MZ\x90\x00", "application/octet-stream")}
    response = client.post("/api/upload", files=files)
    assert response.status_code == 400
    assert "not supported" in response.json()["detail"]


def test_upload_empty_file_returns_400(client):
    files = {"file": ("empty.py", b"", "text/x-python")}
    response = client.post("/api/upload", files=files)
    assert response.status_code == 400


def test_upload_binary_file_returns_400(client):
    files = {"file": ("weird.py", b"\x00\x01\x02binary", "text/x-python")}
    response = client.post("/api/upload", files=files)
    assert response.status_code == 400
    assert "binary" in response.json()["detail"].lower()


def test_upload_oversized_file_returns_400(client):
    big_content = b"x = 1\n" * 500_000  # ~3MB, over the 2MB default limit
    files = {"file": ("big.py", big_content, "text/x-python")}
    response = client.post("/api/upload", files=files)
    assert response.status_code == 400
    assert "too large" in response.json()["detail"].lower()

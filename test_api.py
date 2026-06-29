import json
from fastapi.testclient import TestClient
from ps8.main import app

client = TestClient(app)

def run_tests():
    print("==================================================")
    print("RUNNING API SPEC VALIDATION TESTS")
    print("==================================================")

    # 1. Test GET /
    print("\n[TEST] GET /")
    res = client.get("/")
    print(f"Status Code: {res.status_code}")
    print(f"Response: {res.json()}")
    assert res.status_code == 200

    # 2. Test POST /query
    print("\n[TEST] POST /query (Operational Query)")
    payload = {
        "user_id": "tech_user_01",
        "query": "Is pump P-101 vibrating? What was the last maintenance actions taken?"
    }
    res = client.post("/query", json=payload)
    print(f"Status Code: {res.status_code}")
    response_json = res.json()
    print(f"Response keys: {list(response_json.keys())}")
    print(f"Answer: {response_json.get('answer')[:120]}...")
    print(f"Sources: {response_json.get('sources')}")
    print(f"Confidence: {response_json.get('confidence')}")
    
    assert res.status_code == 200
    assert "answer" in response_json
    assert "sources" in response_json
    assert "confidence" in response_json

    # 3. Test POST /ingest
    print("\n[TEST] POST /ingest")
    # Create a mock text file
    files = {"file": ("manual.txt", b"OISD-105 specification details: Centrifugal pump maintenance procedure rules.", "text/plain")}
    data = {
        "doc_type": "OEM Manual",
        "equipment_tag": "P-101"
    }
    res = client.post("/ingest", files=files, data=data)
    print(f"Status Code: {res.status_code}")
    response_json = res.json()
    print(f"Response: {response_json}")
    assert res.status_code == 200
    assert "status" in response_json
    assert "entities_extracted" in response_json
    assert "nodes_created" in response_json

    # 4. Test GET /graph/:entity_id
    print("\n[TEST] GET /graph/P-101")
    res = client.get("/graph/P-101")
    print(f"Status Code: {res.status_code}")
    response_json = res.json()
    print(f"Response keys: {list(response_json.keys())}")
    print(f"Nodes count: {len(response_json.get('nodes', []))}")
    print(f"Edges count: {len(response_json.get('edges', []))}")
    print(f"Ring ID: {response_json.get('ring_id')}")
    assert res.status_code == 200
    assert "nodes" in response_json
    assert "edges" in response_json
    assert "ring_id" in response_json

    # 5. Test GET /compliance/:equipment_tag
    print("\n[TEST] GET /compliance/P-101")
    res = client.get("/compliance/P-101")
    print(f"Status Code: {res.status_code}")
    response_json = res.json()
    print(f"Response: {response_json}")
    assert res.status_code == 200
    assert "gaps" in response_json
    for gap in response_json.get("gaps", []):
        assert "clause" in gap
        assert "status" in gap
        assert "last_checked" in gap

    print("\n==================================================")
    print("ALL API ENDPOINTS VALIDATED SUCCESSFULLY!")
    print("==================================================")

if __name__ == "__main__":
    run_tests()

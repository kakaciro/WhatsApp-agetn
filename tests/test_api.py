"""API functional test - SQLite in-memory database"""
import asyncio
import os
import sys
import io

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///test.db"
os.environ["API_BEARER_TOKEN"] = "test-token"
os.environ["BAILEYS_SIDECAR_URL"] = "http://localhost:3001"

import httpx
from app.models.base import init_engine, engine, Base
from app.main import app

BASE = "http://127.0.0.1:8000"
HEADERS = {"Authorization": "Bearer test-token"}


async def init_db():
    init_engine("sqlite+aiosqlite:///test.db")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("[OK] Database initialized")


async def test_health(client: httpx.AsyncClient):
    resp = await client.get(f"{BASE}/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    print("[OK] GET /health")


async def test_contacts(client: httpx.AsyncClient):
    # Create single contact
    resp = await client.post(f"{BASE}/api/v1/contacts", headers=HEADERS, json={
        "phone_number": "+8613800138001",
        "name": "Zhang San",
        "tags": ["lead", "enterprise"],
        "custom_fields": {"company": "TestCorp"}
    })
    assert resp.status_code == 200, f"Create contact failed: {resp.text}"
    contact = resp.json()
    assert contact["phone_number"] == "+8613800138001"
    assert contact["name"] == "Zhang San"
    assert "lead" in contact["tags"]
    c1_id = contact["id"]
    print("[OK] POST /api/v1/contacts (create)")

    # Create via bulk
    resp = await client.post(f"{BASE}/api/v1/contacts/bulk", headers=HEADERS, json={
        "contacts": [
            {"phone_number": "+8613800138002", "name": "Li Si", "tags": ["cold"]},
            {"phone_number": "+8613800138003", "name": "Wang Wu", "tags": ["lead"]},
        ]
    })
    assert resp.status_code == 200, f"Bulk create failed: {resp.text}"
    bulk_contacts = resp.json()
    assert len(bulk_contacts) == 2
    print("[OK] POST /api/v1/contacts/bulk")

    # List contacts
    resp = await client.get(f"{BASE}/api/v1/contacts", headers=HEADERS)
    assert resp.status_code == 200
    all_contacts = resp.json()
    assert len(all_contacts) == 3
    print("[OK] GET /api/v1/contacts (list 3 contacts)")

    # Get single
    resp = await client.get(f"{BASE}/api/v1/contacts/{c1_id}", headers=HEADERS)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Zhang San"
    print("[OK] GET /api/v1/contacts/{id}")

    # Update
    resp = await client.put(f"{BASE}/api/v1/contacts/{c1_id}", headers=HEADERS, json={
        "name": "Zhang San Updated"
    })
    assert resp.status_code == 200
    assert resp.json()["name"] == "Zhang San Updated"
    print("[OK] PUT /api/v1/contacts/{id}")

    # Opt-out
    resp = await client.post(f"{BASE}/api/v1/contacts/{c1_id}/opt-out", headers=HEADERS)
    assert resp.status_code == 200
    print("[OK] POST /api/v1/contacts/{id}/opt-out")

    return c1_id


async def test_webhook_incoming(client: httpx.AsyncClient):
    # Simulate incoming message from Baileys sidecar
    resp = await client.post(f"{BASE}/webhook/incoming", json={
        "external_message_id": "msg_001",
        "from_number": "+8613800138002",
        "timestamp": 1716700000000,
        "message_type": "text",
        "content": "Hello, I'm interested in your product"
    })
    assert resp.status_code == 200, f"Webhook incoming failed: {resp.text}"
    result = resp.json()
    assert result["status"] == "ok"
    msg_id = result["message_id"]
    print("[OK] POST /webhook/incoming")

    # Send another message from same contact
    resp = await client.post(f"{BASE}/webhook/incoming", json={
        "external_message_id": "msg_002",
        "from_number": "+8613800138002",
        "timestamp": 1716700060000,
        "message_type": "text",
        "content": "What's the pricing?"
    })
    assert resp.status_code == 200
    print("[OK] POST /webhook/incoming (second message)")

    # Message from new contact (auto-creates contact)
    resp = await client.post(f"{BASE}/webhook/incoming", json={
        "external_message_id": "msg_003",
        "from_number": "+8613800138099",
        "timestamp": 1716700120000,
        "message_type": "text",
        "content": "New contact message"
    })
    assert resp.status_code == 200
    print("[OK] POST /webhook/incoming (new contact auto-created)")

    return msg_id


async def test_messages(client: httpx.AsyncClient):
    # List messages
    resp = await client.get(f"{BASE}/api/v1/messages", headers=HEADERS)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 3
    print(f"[OK] GET /api/v1/messages (total: {data['total']})")

    # Unread messages
    resp = await client.get(f"{BASE}/api/v1/messages/unread", headers=HEADERS)
    assert resp.status_code == 200
    unread = resp.json()
    assert unread["total"] >= 3
    print(f"[OK] GET /api/v1/messages/unread (total: {unread['total']})")

    # Filter by direction
    resp = await client.get(f"{BASE}/api/v1/messages?direction=inbound", headers=HEADERS)
    assert resp.status_code == 200
    print("[OK] GET /api/v1/messages?direction=inbound")

    # Get single message
    first_msg_id = unread["items"][0]["id"]
    resp = await client.get(f"{BASE}/api/v1/messages/{first_msg_id}", headers=HEADERS)
    assert resp.status_code == 200
    print("[OK] GET /api/v1/messages/{id}")

    # Send message (will fail because Baileys is not running, but API logic is tested)
    resp = await client.post(f"{BASE}/api/v1/messages/send", headers=HEADERS, json={
        "to": "+8613800138002",
        "text": "Thanks for your interest! Our pricing starts at $99/month.",
    })
    assert resp.status_code == 200
    sent = resp.json()
    assert sent["direction"] == "outbound"
    assert sent["content"] == "Thanks for your interest! Our pricing starts at $99/month."
    assert sent["status"] == "failed"  # Expected: Baileys not running
    print("[OK] POST /api/v1/messages/send (status=failed as expected, Baileys offline)")


async def test_conversations(client: httpx.AsyncClient):
    # List conversations
    resp = await client.get(f"{BASE}/api/v1/conversations", headers=HEADERS)
    assert resp.status_code == 200
    convs = resp.json()
    assert len(convs) >= 2
    conv_id = convs[0]["id"]
    print(f"[OK] GET /api/v1/conversations ({len(convs)} conversations)")

    # Get conversation detail
    resp = await client.get(f"{BASE}/api/v1/conversations/{conv_id}", headers=HEADERS)
    assert resp.status_code == 200
    detail = resp.json()
    assert "recent_messages" in detail
    print(f"[OK] GET /api/v1/conversations/{{id}} ({len(detail['recent_messages'])} recent messages)")

    # Get conversation messages
    resp = await client.get(f"{BASE}/api/v1/conversations/{conv_id}/messages", headers=HEADERS)
    assert resp.status_code == 200
    msgs = resp.json()
    assert len(msgs) >= 1
    print(f"[OK] GET /api/v1/conversations/{{id}}/messages ({len(msgs)} messages)")

    # Set context summary
    resp = await client.post(f"{BASE}/api/v1/conversations/{conv_id}/context", headers=HEADERS, json={
        "context_summary": "Customer interested in pricing, enterprise tier"
    })
    assert resp.status_code == 200
    assert resp.json()["context_summary"] == "Customer interested in pricing, enterprise tier"
    print("[OK] POST /api/v1/conversations/{id}/context")


async def test_outreach(client: httpx.AsyncClient):
    # Get contacts for outreach
    resp = await client.get(f"{BASE}/api/v1/contacts", headers=HEADERS)
    contacts = resp.json()
    contact_ids = [c["id"] for c in contacts if not c["opt_out"]]

    if len(contact_ids) < 1:
        print("[SKIP] No non-opted-out contacts for outreach test")
        return

    # Send outreach
    resp = await client.post(f"{BASE}/api/v1/outreach/send", headers=HEADERS, json={
        "contact_ids": contact_ids[:2],
        "message_template": "Hi {{name}}, we have a special offer for you!",
        "variables": {
            contact_ids[0]: {"name": "Friend"},
        },
        "campaign_tag": "test-campaign-001",
        "delay_ms": 1000,
        "respect_opt_out": True
    })
    assert resp.status_code == 200
    result = resp.json()
    print(f"[OK] POST /api/v1/outreach/send (total={result['total']}, sent={result['sent']}, failed={result['failed']}, skipped={result['skipped']})")

    # Get campaign stats
    resp = await client.get(f"{BASE}/api/v1/outreach/campaigns/test-campaign-001/stats", headers=HEADERS)
    assert resp.status_code == 200
    stats = resp.json()
    print(f"[OK] GET /api/v1/outreach/campaigns/{{tag}}/stats (total={stats['total']})")


async def test_baileys_status(client: httpx.AsyncClient):
    resp = await client.get(f"{BASE}/api/v1/baileys/status", headers=HEADERS)
    # Will fail to connect to sidecar, but endpoint should respond
    assert resp.status_code == 200
    data = resp.json()
    assert "state" in data
    print(f"[OK] GET /api/v1/baileys/status (state={data['state']})")


async def test_auth(client: httpx.AsyncClient):
    # Test without token
    resp = await client.get(f"{BASE}/api/v1/contacts")
    print(f"  [DEBUG] No token: status={resp.status_code}")
    assert resp.status_code in (401, 403), f"Expected 401/403, got {resp.status_code}: {resp.text}"
    print("[OK] Auth: request without token returns 401/403")

    # Test with wrong token
    resp = await client.get(f"{BASE}/api/v1/contacts", headers={"Authorization": "Bearer wrong-token"})
    print(f"  [DEBUG] Wrong token: status={resp.status_code}")
    assert resp.status_code == 401, f"Expected 401, got {resp.status_code}: {resp.text}"
    print("[OK] Auth: request with wrong token returns 401")


async def test_status_update(client: httpx.AsyncClient):
    resp = await client.post(f"{BASE}/webhook/status", json={
        "message_id": "msg_001",
        "status": "read"
    })
    assert resp.status_code == 200
    print("[OK] POST /webhook/status (update message status)")


async def main():
    await init_db()

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # Override base URL for ASGI transport
        global BASE
        BASE = "http://test"

        print("\n=== WhatsApp Monitor API Functional Test ===\n")

        await test_health(client)
        await test_auth(client)
        c1_id = await test_contacts(client)
        await test_webhook_incoming(client)
        await test_messages(client)
        await test_conversations(client)
        await test_status_update(client)
        await test_outreach(client)
        await test_baileys_status(client)

        print("\n=== ALL TESTS PASSED ===\n")


if __name__ == "__main__":
    asyncio.run(main())

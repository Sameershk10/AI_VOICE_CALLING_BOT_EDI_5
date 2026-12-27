"""Exercise the unified server with synthetic data. Requires MOCK_CALLS=true."""
import os
import time
import uuid

import httpx


def main():
    base = os.getenv("INTEGRATION_BASE_URL", "http://localhost:8000")
    token = uuid.uuid4().hex[:8]
    suffix = int(token, 16) % 10000
    phones = [f"+1202555{suffix:04d}", f"+1202666{suffix:04d}"]
    with httpx.Client(base_url=base, timeout=30) as client:
        def request(method, path, **kwargs):
            response = client.request(method, path, **kwargs)
            response.raise_for_status()
            return response.json()

        health = request("GET", "/health")
        if not health.get("mock_calls"):
            raise RuntimeError("Integration test requires a server with MOCK_CALLS=true")
        csv = ("name,phone_number,language_preference,consent_status\n"
               f"Mock Given {token},{phones[0]},en,given\n"
               f"Mock Pending {token},{phones[1]},en,pending\n")
        uploaded = request("POST", "/customers/upload",
                           files={"file": ("customers.csv", csv, "text/csv")})
        assert uploaded["created"] == 2, uploaded
        customers = request("GET", "/customers", params={"search": token})["items"]
        assert len(customers) == 2, customers
        given = next(c for c in customers if c["consent_status"] == "given")
        pending = next(c for c in customers if c["consent_status"] == "pending")
        campaign = request("POST", "/campaigns", json={
            "name": f"Integration {token}", "product_name": "Test product",
            "product_description": "Synthetic test product", "price": "100",
            "benefits": "Test benefit", "target_audience": "Test",
            "pitch_script": "Hello, would you like more information?", "language": "en",
        })
        cid = campaign["id"]
        request("POST", f"/campaigns/{cid}/start")
        request("POST", f"/campaigns/{cid}/run")
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            logs = request("GET", "/calls", params={"campaign_id": cid, "limit": 500})["items"]
            if any(log["customer_id"] == given["id"] and log["call_status"] == "completed" for log in logs):
                break
            time.sleep(0.25)
        else:
            raise AssertionError(f"Mock call did not complete: {logs}")
        assert all(log["customer_id"] != pending["id"] for log in logs), logs
        call = next(log for log in logs if log["customer_id"] == given["id"])
        assert call["transcript"] and call["intent"] and call["sentiment"] != "unknown", call
        analytics = request("GET", "/analytics", params={"campaign_id": cid})
        assert analytics["by_status"].get("completed", 0) >= 1, analytics
        print("PASS: CSV upload, campaign, consent-gated queue, local voice/AI turn, SQLite log, analytics")
        print(f"Campaign {cid}; call {call['id']}; intent={call['intent']}; sentiment={call['sentiment']}")


if __name__ == "__main__":
    main()

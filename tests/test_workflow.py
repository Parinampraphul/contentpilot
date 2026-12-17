"""Run against a disposable PostgreSQL database after applying migrations."""

import os
import uuid
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend import feeds


def test_editorial_workflow(monkeypatch):
    with TestClient(app, headers={"X-ContentPilot": "studio"}) as client:
        assert client.get("/api/v1/ready").status_code == 200
        assert client.get("/api/v1/today").status_code == 401

        def post(path, data=None):
            return client.post("/api/v1" + path, json=data)

        assert post("/login", {"password": os.environ["OWNER_PASSWORD"]}).is_success
        token = uuid.uuid4().hex
        source = {
            "source_name": "QA fixture",
            "source_url": "https://example.org/" + token,
            "source_type": "RSS",
        }
        sid = post("/sources", source).json()["source_id"]
        assert post("/sources", source).status_code == 409
        row = dict(
            title="Python SQL testing",
            url="https://example.org/story/" + token,
            evidence="Fixture excerpt.",
            date=None,
            fingerprint=None,
        )
        monkeypatch.setattr(feeds, "fetch", lambda _: [row])
        assert post(f"/sources/{sid}/ingest").json()["inserted"] == 1
        assert post(f"/sources/{sid}/ingest").json()["duplicates"] == 1
        item = next(
            i
            for i in client.get("/api/v1/recommendations?limit=100").json()
            if i["url"] == row["url"]
        )
        assert item["points"]["Recency"] == 4.5 and "5/5" in item["reason"]
        did = post("/drafts", {"story_id": item["id"]}).json()["id"]
        path = f"/drafts/{did}"
        fields = {
            "revision": 1,
            "angle": "QA insight",
            "topic": "Python",
            "observation": "Fixture",
            "body": "First draft",
        }
        save = lambda: client.put("/api/v1" + path, json=fields)
        assert save().json()["revision"] == 2
        assert save().status_code == 409
        assert post(path + "/publication", {"revision": 2}).status_code == 409
        assert post(path + "/approve", {"revision": 2}).is_success
        fields.update(body="Revised draft", revision=2)
        assert save().json()["approved_revision"] is None
        monkeypatch.delenv("HF_TOKEN", raising=False)
        assert post(path + "/suggest").status_code == 503
        assert post(path + "/approve", {"revision": 3}).is_success
        first = post(path + "/publication", {"revision": 3}).json()
        assert (
            post(path + "/publication", {"revision": 3}).json()["published_at"]
            == first["published_at"]
        )
        assert len(client.get("/api/v1" + path).json()["versions"]) == 3
        assert client.get("/api/v1/missing").status_code == 404
        assert client.delete("/api/v1/sources/" + str(sid)).is_success


def test_rss_parser():
    data = b'<rss version="2.0"><channel><item><title>Example</title><link>https://example.org/a</link><description>Evidence</description></item></channel></rss>'
    assert list(feeds.parse_rss(data))[0][0] == "Example"

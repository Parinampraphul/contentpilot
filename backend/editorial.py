from collections import Counter
from fastapi import HTTPException
from .ranking import rank
from .repository import Repository
from .database import engine
from . import feeds
import logging
import time
from sqlalchemy.exc import SQLAlchemyError


def require(value):
    if value is None:
        raise HTTPException(404, "Record not found")
    return value


def published_topics(repo):
    return Counter(
        row["topic"]
        for row in repo.many(
            "SELECT topic FROM library WHERE status='Published' ORDER BY published_at DESC LIMIT 20"
        )
    )


def recommendations(repo):
    interests = repo.settings()["interests"]
    history = published_topics(repo)
    stories = [rank(row, interests, history) for row in repo.inbox()]
    return sorted(stories, key=lambda row: row["score"], reverse=True)


def refresh(sources):
    totals = {"inserted": 0, "duplicates": 0, "failed": 0, "failures": []}
    start = time.monotonic()
    for source in sources:
        sid = source["source_id"]
        try:
            if time.monotonic() - start > 40:
                raise TimeoutError()
            items = feeds.fetch(source)
            with engine.begin() as conn:
                repo = Repository(conn)
                current = repo.source(sid, lock=True)
                if (
                    not current["is_active"]
                    or current["source_url"] != source["source_url"]
                    or current["source_type"] != source["source_type"]
                ):
                    continue
                inserted = sum(
                    repo.store_story(sid, item) is not None for item in items
                )
                repo.record_fetch(sid, "OK")
            totals["inserted"] += inserted
            totals["duplicates"] += len(items) - inserted
        except SQLAlchemyError:
            raise
        except Exception as exc:
            logging.warning("Refresh source %d failed (%s)", sid, type(exc).__name__)
            totals["failed"] += 1
            totals["failures"].append(source["source_name"])
            with engine.begin() as conn:
                Repository(conn).record_fetch(sid, "Failed")
    return totals


def capture(repo, idea):
    sid = idea.story_id
    topic = ""
    settings = repo.settings()
    if sid is not None:
        story = require(
            repo.one(
                """SELECT s.*,src.priority_level FROM stories s JOIN sources src USING(source_id)
              WHERE id=:sid FOR UPDATE OF s""",
                sid=sid,
            )
        )
        if story["state"] == "writing":
            return repo.one("SELECT * FROM library WHERE story_id=:sid", sid=sid)
        topic = rank(story, settings["interests"], {})["topic"]
        repo.run("UPDATE stories SET state='writing' WHERE id=:sid", sid=sid)
    else:
        if not idea.title.strip():
            raise HTTPException(422, "Give your idea a title")
        sid = repo.run(
            "INSERT INTO stories(title,evidence,state) VALUES (:title,'','writing') RETURNING id",
            title=idea.title.strip(),
        ).scalar_one()
    did = repo.run(
        "INSERT INTO drafts(story_id) VALUES (:sid) RETURNING id", sid=sid
    ).scalar_one()
    angle = (
        "Engineering lesson"
        if "Engineering lesson" in settings["presets"]
        else next(iter(settings["presets"]))
    )
    repo.version(did, 1, dict(body="", angle=angle, observation="", topic=topic))
    return repo.draft(did)


def checked(repo, did, revision):
    draft = require(repo.draft(did, lock=True))
    if draft["revision"] != revision:
        raise HTTPException(409, "A newer version exists. Your text is still here.")
    return draft


def edit(repo, did, changes):
    draft = checked(repo, did, changes.revision)
    if draft["published_at"]:
        raise HTTPException(409, "Published versions are read-only")
    fields = changes.model_dump(exclude={"revision"})
    if all(draft[k] == v for k, v in fields.items()):
        return draft
    new_revision = changes.revision + 1
    repo.version(did, new_revision, fields)
    repo.run(
        """UPDATE drafts SET revision=:rev, approved_at=NULL,approved_revision=NULL,
        updated_at=now() WHERE id=:did""",
        rev=new_revision,
        did=did,
    )
    return repo.draft(did)


def approve(repo, did, revision):
    draft = checked(repo, did, revision)
    if not draft["body"].strip():
        raise HTTPException(422, "Write a post before approval")
    if not draft["approved_at"]:
        repo.run(
            "UPDATE drafts SET approved_revision=revision,approved_at=now(),updated_at=now() WHERE id=:did",
            did=did,
        )
    return repo.draft(did)


def confirm(repo, did, confirmation):
    draft = checked(repo, did, confirmation.revision)
    if draft["approved_revision"] != confirmation.revision:
        raise HTTPException(409, "Approve the current version first")
    if not draft["published_at"]:
        repo.run(
            "INSERT INTO publications(draft_id,revision,published_url) VALUES (:did,:revision,:published_url)",
            did=did,
            **confirmation.model_dump(),
        )
        repo.run("UPDATE drafts SET updated_at=now() WHERE id=:did", did=did)
    return repo.draft(did)

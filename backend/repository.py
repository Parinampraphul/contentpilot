"""All queries run in the caller's explicit transaction."""

from sqlalchemy import text


class Repository:
    def __init__(self, connection):
        self.connection = connection

    def run(self, sql, **params):
        return self.connection.execute(text(sql), params)

    def one(self, sql, **params):
        row = self.run(sql, **params).mappings().first()
        return dict(row) if row else None

    def many(self, sql, **params):
        return [dict(row) for row in self.run(sql, **params).mappings()]

    def settings(self):
        return self.run("SELECT settings FROM preferences").scalar_one()

    def source(self, sid, lock=False):
        return self.one(
            "SELECT * FROM sources WHERE source_id=:sid"
            + (" FOR UPDATE" if lock else ""),
            sid=sid,
        )

    def save_source(self, data, sid=None):
        if sid is None:
            return self.one(
                """INSERT INTO sources(source_name,source_url,source_type,description,priority_level,is_active)
                VALUES (:source_name,:source_url,:source_type,:description,:priority_level,:is_active) RETURNING *""",
                **data,
            )
        return self.one(
            """UPDATE sources SET source_name=:source_name,source_url=:source_url,
            source_type=:source_type,description=:description,priority_level=:priority_level,
            is_active=:is_active, updated_at=now() WHERE source_id=:sid RETURNING *""",
            sid=sid,
            **data,
        )

    def record_fetch(self, sid, status):
        self.run(
            "UPDATE sources SET last_fetched_at=now(),last_fetch_status=:status WHERE source_id=:sid",
            sid=sid,
            status=status,
        )

    def store_story(self, sid, item):
        return self.run(
            """INSERT INTO stories(source_id,title,url,evidence,published_at,fingerprint,state)
            VALUES (:sid,:title,:url,:evidence,:date,:fingerprint,'new') ON CONFLICT DO NOTHING RETURNING id""",
            sid=sid,
            **item,
        ).scalar()

    def inbox(self):
        return self.many("""SELECT s.*,src.source_name,src.priority_level FROM stories s
          JOIN sources src USING(source_id) WHERE src.is_active AND s.state='new'
          ORDER BY collected_at DESC,id DESC LIMIT 500""")

    def draft(self, did, lock=False):
        if lock:
            self.run("SELECT id FROM drafts WHERE id=:did FOR UPDATE", did=did).first()
        return self.one("SELECT * FROM library WHERE id=:did", did=did)

    def version(self, did, revision, values):
        self.run(
            """INSERT INTO versions(draft_id,revision,angle,body,topic,observation)
           VALUES (:did,:revision,:angle,:body,:topic,:observation)""",
            did=did,
            revision=revision,
            **values,
        )

    def search(self, q, topic, source, status, offset):
        return self.many(
            """SELECT id,title,topic,source_name,status,updated_at,approved_at,published_at,published_url,
            url,left(body,180) AS excerpt FROM library
            WHERE strpos(lower(concat_ws(' ',title,body,observation,topic,source_name)),lower(:q))>0
            AND strpos(lower(topic),lower(:topic))>0 AND strpos(lower(coalesce(source_name,'Original')),lower(:source))>0
            AND (:status='' OR status=:status)
            ORDER BY updated_at DESC,id DESC LIMIT 30 OFFSET :offset""",
            q=q,
            topic=topic,
            source=source,
            status=status,
            offset=offset,
        )

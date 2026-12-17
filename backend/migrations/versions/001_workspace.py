"""Owner preferences, feed identity, versioned work and publication history."""

from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.get_bind().exec_driver_sql("""
    CREATE TABLE preferences (
        id int PRIMARY KEY CHECK (id=1),
        settings jsonb NOT NULL
    );
    INSERT INTO preferences VALUES (1,'{
        "interests":{"Python":5,"SQL":5,"AI":4,"Power BI":4,"Testing":4,"Business Analysis":4,"Community":3},
        "style":"Write for technical peers. Use short paragraphs, a practical example and a genuine question.",
        "presets":{
            "Engineering lesson":"Explain a design choice and the trade-off it creates.",
            "QA insight":"Start with a failure mode. Describe how to test it.",
            "BA observation":"Connect a stakeholder need to a measurable acceptance criterion.",
            "Community recap":"Share one takeaway, credit the people involved and invite discussion."
        }
    }');
    CREATE TABLE sources (
        source_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        source_name varchar(200) NOT NULL,
        source_url varchar(2048) UNIQUE NOT NULL,
        source_type text NOT NULL CHECK(source_type IN ('RSS','API','WEB')),
        description varchar(1000),
        priority_level smallint NOT NULL CHECK(priority_level BETWEEN 1 AND 5),
        is_active boolean NOT NULL,
        last_fetched_at timestamptz,
        last_fetch_status text,
        created_at timestamptz DEFAULT now(), updated_at timestamptz DEFAULT now()
    );
    CREATE TABLE stories (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        source_id bigint REFERENCES sources,
        title varchar(500) NOT NULL,
        url varchar(2048) UNIQUE, fingerprint text UNIQUE,
        evidence text NOT NULL, published_at timestamptz,
        collected_at timestamptz DEFAULT now() NOT NULL,
        state text NOT NULL CHECK(state IN ('new','dismissed','writing'))
    );
    CREATE INDEX story_inbox ON stories(state,collected_at DESC);
    CREATE TABLE drafts (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        story_id bigint UNIQUE NOT NULL REFERENCES stories,
        revision int DEFAULT 1 NOT NULL,
        approved_revision int, approved_at timestamptz,
        updated_at timestamptz DEFAULT now() NOT NULL,
        CHECK ((approved_revision IS NULL AND approved_at IS NULL)
            OR (approved_revision IS NOT NULL AND approved_revision=revision AND approved_at IS NOT NULL))
    );
    CREATE TABLE versions (
        draft_id bigint REFERENCES drafts, revision integer NOT NULL,
        body text NOT NULL, observation text NOT NULL, angle text NOT NULL,
        topic text NOT NULL, saved_at timestamptz DEFAULT now() NOT NULL,
        PRIMARY KEY(draft_id,revision)
    );
    ALTER TABLE drafts ADD CONSTRAINT current_version FOREIGN KEY(id, revision)
        REFERENCES versions(draft_id,revision) DEFERRABLE INITIALLY DEFERRED;
    CREATE TABLE publications (
        draft_id bigint PRIMARY KEY, revision int NOT NULL,
        published_at timestamptz DEFAULT now() NOT NULL, published_url varchar(2048),
        FOREIGN KEY(draft_id,revision) REFERENCES versions
    );
    CREATE VIEW library AS
        SELECT d.*, s.title,s.url,s.evidence,s.published_at AS article_date,s.source_id,
            src.source_name,v.body,v.angle,v.topic,v.observation,p.published_at,p.published_url,
            CASE WHEN p.draft_id IS NOT NULL THEN 'Published'
                 WHEN d.approved_revision IS NOT NULL THEN 'Approved'
                 WHEN btrim(v.body)='' THEN 'Idea' ELSE 'Draft' END AS status
        FROM drafts d JOIN stories s ON s.id=d.story_id
        LEFT JOIN sources src ON src.source_id=s.source_id
        JOIN versions v ON v.draft_id=d.id AND v.revision=d.revision
        LEFT JOIN publications p ON p.draft_id=d.id;
    """)


def downgrade():
    op.get_bind().exec_driver_sql(
        "DROP VIEW library; DROP TABLE publications,versions,drafts,stories,sources,preferences;"
    )

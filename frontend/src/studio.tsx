import { useRef, useEffect, useState } from "react";
import { api } from "./api";
import { handoffAvailable, failureState } from "./editorState";
type Fields = {
  body: string;
  angle: string;
  observation: string;
  topic: string;
};
function fields(d: Fields): Fields {
  return {
    body: d.body,
    angle: d.angle,
    observation: d.observation,
    topic: d.topic,
  };
}
export default function Studio({ prefs }: { prefs: any }) {
  const id = Number(location.pathname.split("/")[2]),
    url = "/drafts/" + id;
  const [d, set] = useState<any>(null),
    [value, show] = useState<Fields>({
      body: "",
      angle: "",
      observation: "",
      topic: "",
    }),
    [status, state] = useState("Loading…"),
    [tab, select] = useState("Evidence"),
    [hint, note] = useState(""),
    [ai, suggest] = useState(""),
    [link, setLink] = useState(""),
    [busy, working] = useState(false);
  const [mobilePane, setMobilePane] = useState("Write");
  const latest = useRef(value),
    saved = useRef(value),
    rev = useRef(0),
    saving = useRef(false),
    blocked = useRef(false),
    timer = useRef<number>(0);
  function accept(row: any) {
    set((prev: any) => ({ ...prev, ...row }));
    rev.current = row.revision;
    saved.current = fields(row);
  }
  async function load() {
    const row = await api(url);
    accept(row);
    latest.current = fields(row);
    show(latest.current);
    blocked.current = false;
    state("Saved");
  }
  useEffect(() => {
    if (!id) {
      api("/today")
        .then((r) => {
          if (r.resume) location.replace("/studio/" + r.resume.id);
          else state("Start a new idea from Today.");
        })
        .catch((e) => state(String(e)));
      return;
    }
    load().catch((e) => state(String(e)));
    function before(e: BeforeUnloadEvent) {
      if (JSON.stringify(latest.current) !== JSON.stringify(saved.current)) {
        e.preventDefault();
        e.returnValue = "";
      }
    }
    window.addEventListener("beforeunload", before);
    return () => {
      clearTimeout(timer.current);
      window.removeEventListener("beforeunload", before);
    };
  }, [id]);
  async function flush() {
    if (saving.current || blocked.current) return;
    saving.current = true;
    try {
      while (JSON.stringify(latest.current) !== JSON.stringify(saved.current)) {
        state("Saving…");
        const snapshot = { ...latest.current };
        accept(await api(url, "PUT", { ...snapshot, revision: rev.current }));
      }
      state("Saved");
    } catch (e) {
      blocked.current = failureState(e) === "Version conflict";
      state(blocked.current ? "Version conflict" : "Save failed");
      note(String(e));
    } finally {
      saving.current = false;
    }
  }
  function change(k: keyof Fields, v: string) {
    latest.current = { ...latest.current, [k]: v };
    show(latest.current);
    state("Unsaved");
    clearTimeout(timer.current);
    timer.current = window.setTimeout(flush, 650);
  }
  async function act(fn: () => Promise<void>) {
    working(true);
    try {
      await fn();
    } catch (e) {
      note(String(e));
    } finally {
      working(false);
    }
  }
  if (!d)
    return (
      <>
        <h1>Studio</h1>
        <p>{status}</p>
        <a href="/">Go to Today</a>
      </>
    );
  const locked = d.status === "Published",
    ready = handoffAvailable(d.approved_revision, d.revision, status);
  return (
    <>
      <header>
        <div>
          <small>Studio / {d.status}</small>
          <h1>{d.title}</h1>
        </div>
      </header>
      <div className="mobile-switch">
        {["Write", "Reference"].map((x) => (
          <button
            aria-pressed={mobilePane === x}
            key={x}
            onClick={() => setMobilePane(x)}
          >
            {x}
          </button>
        ))}
      </div>
      <div className="studio" data-pane={mobilePane}>
        <section className="paper">
          <div className="line">
            <label>
              Writing preset
              <select
                disabled={locked || busy}
                value={value.angle}
                onChange={(e) => change("angle", e.target.value)}
              >
                {Array.from(
                  new Set([...Object.keys(prefs.presets), value.angle]),
                ).map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </label>
            <label>
              Topic
              <input
                disabled={locked || busy}
                value={value.topic}
                onChange={(e) => change("topic", e.target.value)}
                maxLength={100}
              />
            </label>
          </div>
          <label>
            What would I add?
            <textarea
              rows={2}
              disabled={locked || busy}
              value={value.observation}
              onChange={(e) => change("observation", e.target.value)}
              maxLength={8000}
            />
          </label>
          <label>
            Your draft
            <textarea
              className="prose"
              placeholder="Start with the observation you want someone to remember…"
              disabled={locked || busy}
              value={value.body}
              onChange={(e) => change("body", e.target.value)}
              maxLength={30000}
            />
          </label>
          <small role="status">
            {status} · v{d.revision} · {value.body.length} characters
          </small>
          {status === "Save failed" && (
            <button onClick={flush}>Retry save</button>
          )}
          {blocked.current && (
            <p>
              Copy your edits before reloading.{" "}
              <button
                onClick={() =>
                  act(async () => {
                    await navigator.clipboard.writeText(
                      JSON.stringify(value, null, 2),
                    );
                    note("Local edits copied");
                  })
                }
              >
                Copy local edits
              </button>{" "}
              <button onClick={() => act(load)}>Load saved version</button>
            </p>
          )}
          <footer>
            {!locked && !ready && (
              <button
                disabled={status !== "Saved" || busy || !value.body.trim()}
                onClick={() =>
                  act(async () =>
                    accept(
                      await api(url + "/approve", "POST", {
                        revision: d.revision,
                      }),
                    ),
                  )
                }
              >
                Approve this version
              </button>
            )}
            {!locked && (
              <button
                className="secondary"
                disabled={busy || status !== "Saved"}
                onClick={() =>
                  act(async () => {
                    const r = await api(url + "/suggest", "POST");
                    suggest(r.draft);
                    note("Review the suggestion before using it.");
                  })
                }
              >
                Suggest wording
              </button>
            )}
          </footer>
          {ai && (
            <section>
              <h3>Suggestion</h3>
              <p className="preview">{ai}</p>
              <button
                disabled={locked}
                onClick={() => {
                  change("body", ai);
                  suggest("");
                }}
              >
                Use suggestion
              </button>{" "}
              <button onClick={() => suggest("")}>Discard</button>
            </section>
          )}
          {ready && (
            <section>
              <footer>
                <button
                  onClick={() =>
                    act(async () => {
                      await navigator.clipboard.writeText(value.body);
                      note("Post copied");
                    })
                  }
                >
                  Copy post
                </button>
                <a
                  target="_blank"
                  rel="noreferrer"
                  href="https://www.linkedin.com/feed/"
                >
                  Open LinkedIn ↗
                </a>
              </footer>
              {!locked && (
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    act(async () => {
                      if (
                        window.confirm(
                          "Confirm you manually published this version on LinkedIn?",
                        )
                      )
                        accept(
                          await api(url + "/publication", "POST", {
                            revision: d.revision,
                            published_url: link || null,
                          }),
                        );
                    });
                  }}
                >
                  <label>
                    Published URL (optional)
                    <input
                      type="url"
                      value={link}
                      onChange={(e) => setLink(e.target.value)}
                    />
                  </label>
                  <button disabled={busy}>Mark as published</button>
                </form>
              )}
            </section>
          )}
          <p role="status">{hint}</p>
        </section>
        <section className="side">
          <div className="tabs">
            {["Evidence", "Preview", "History"].map((t) => (
              <button
                className={t === tab ? "active" : ""}
                key={t}
                onClick={() => {
                  select(t);
                  if (t === "History")
                    api(url)
                      .then((r) =>
                        set((prev: any) => ({ ...prev, versions: r.versions })),
                      )
                      .catch((e) => note(String(e)));
                }}
              >
                {t}
              </button>
            ))}
          </div>
          {tab === "Evidence" ? (
            <>
              <h3>{d.source_name || "Original idea"}</h3>
              <p>{d.evidence || "Add your own observations in the editor."}</p>
              {d.url && (
                <a href={d.url} target="_blank" rel="noreferrer">
                  Read original ↗
                </a>
              )}
              {d.related?.map((r: any) => (
                <p key={r.id}>
                  <a href={"/studio/" + r.id}>Earlier post · {r.title}</a>
                </p>
              ))}
            </>
          ) : tab === "Preview" ? (
            <>
              <small>Approximate LinkedIn preview</small>
              <p className="preview">
                {value.body || "Your draft will appear here."}
              </p>
            </>
          ) : (
            <>
              <p>
                {d.approved_at &&
                  "Approved " + new Date(d.approved_at).toLocaleString()}
              </p>
              {d.published_url && (
                <a href={d.published_url}>Published post ↗</a>
              )}
              {d.versions?.map((v: any) => (
                <details key={v.revision}>
                  <summary>
                    Version {v.revision} ·{" "}
                    {new Date(v.saved_at).toLocaleString()}
                  </summary>
                  <p className="preview">{v.body || "Idea captured"}</p>
                </details>
              ))}
            </>
          )}
        </section>
      </div>
    </>
  );
}

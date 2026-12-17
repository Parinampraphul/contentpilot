import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Feather,
  Sun,
  NotebookPen,
  LibraryBig,
  Settings2,
  ArrowUpRight,
  RefreshCw,
  Plus,
  LogOut,
} from "lucide-react";
import { api } from "./api";
import Studio from "./studio";
import Settings from "./settings";
import "./style.css";
export function Notice({ text }: { text: string }) {
  return text ? (
    <p className="notice" role="status">
      {text}
    </p>
  ) : null;
}
function Login({ done }: { done: () => void }) {
  const [msg, set] = useState("");
  return (
    <main className="login">
      <Feather />
      <h1>ContentPilot</h1>
      <p>Your private editorial workspace.</p>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          try {
            await api("/login", "POST", {
              password: new FormData(e.currentTarget).get("password"),
            });
            done();
          } catch (err) {
            set(String(err));
          }
        }}
      >
        <label>
          Owner password
          <input
            type="password"
            name="password"
            autoComplete="current-password"
            required
          />
        </label>
        <button>Sign in</button>
      </form>
      <Notice text={msg} />
    </main>
  );
}
function Today() {
  const [data, set] = useState<any>(null),
    [msg, note] = useState(""),
    [busy, wait] = useState(false),
    [title, setTitle] = useState("");
  async function load() {
    set(await api("/today"));
  }
  useEffect(() => {
    load().catch((e) => note(String(e)));
  }, []);
  async function act(fn: () => Promise<void>) {
    wait(true);
    try {
      await fn();
    } catch (e) {
      note(String(e));
    } finally {
      wait(false);
    }
  }
  async function idea(input: object) {
    const d = await api("/drafts", "POST", input);
    location.assign("/studio/" + d.id);
  }
  return (
    <>
      <header>
        <div>
          <small>
            {new Date().toLocaleDateString(undefined, {
              weekday: "long",
              month: "long",
              day: "numeric",
            })}
          </small>
          <h1>Today</h1>
        </div>
        <button
          className="secondary"
          disabled={busy}
          onClick={() =>
            act(async () => {
              const r = await api("/refresh", "POST");
              note(
                r.inserted +
                  " new · " +
                  r.duplicates +
                  " duplicates · " +
                  r.failed +
                  " failed " +
                  r.failures.join(", "),
              );
              await load();
            })
          }
        >
          <RefreshCw size={15} />
          Refresh sources
        </button>
      </header>
      {data?.resume && (
        <a className="resume" href={"/studio/" + data.resume.id}>
          <NotebookPen />
          <span>
            <small>Continue writing</small>
            <strong>{data.resume.title}</strong>
          </span>
          <ArrowUpRight />
        </a>
      )}
      <section className="capture">
        <h2>Capture an idea</h2>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            act(() => idea({ title }));
          }}
        >
          <input
            aria-label="Idea title"
            placeholder="What would you like to write about?"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            maxLength={500}
            required
          />
          <button disabled={busy}>
            <Plus size={16} />
            Start writing
          </button>
        </form>
      </section>
      <h2>Recommended stories</h2>
      <Notice text={msg} />
      {!data ? (
        <p>Loading stories…</p>
      ) : !data.stories.length ? (
        <div className="panel">
          <h3>Your reading list is clear</h3>
          <p>Add a publisher in Settings and refresh to collect stories.</p>
          <a href="/settings">Manage sources →</a>
        </div>
      ) : (
        data.stories.map((s: any) => (
          <article key={s.id}>
            <small>
              {s.source_name} ·{" "}
              {s.published_at
                ? new Date(s.published_at).toLocaleDateString()
                : "Date unavailable"}
            </small>
            <h2>
              <a href={s.url} target="_blank" rel="noreferrer">
                {s.title}
              </a>
            </h2>
            <p>{s.reason}</p>
            <details>
              <summary>Score {s.score}/100</summary>
              {Object.entries(s.points).map(([k, v]) => (
                <p key={k}>
                  {k} · {String(v)} points
                </p>
              ))}
            </details>
            <footer>
              <button
                disabled={busy}
                onClick={() => act(() => idea({ story_id: s.id }))}
              >
                Save idea
              </button>
              <button
                className="secondary"
                disabled={busy}
                onClick={() =>
                  act(async () => {
                    await api("/content/" + s.id + "/dismiss", "POST");
                    await load();
                  })
                }
              >
                Dismiss
              </button>
            </footer>
          </article>
        ))
      )}
    </>
  );
}
function Library() {
  const [filters, set] = useState({ q: "", topic: "", source: "", status: "" }),
    [offset, page] = useState(0),
    [rows, show] = useState<any[]>([]),
    [msg, note] = useState("");
  useEffect(() => {
    let active = true;
    api(
      "/library?" + new URLSearchParams({ ...filters, offset: String(offset) }),
    )
      .then((r) => {
        if (active) {
          show(r);
          note("");
        }
      })
      .catch((e) => active && note(String(e)));
    return () => {
      active = false;
    };
  }, [filters, offset]);
  return (
    <>
      <header>
        <h1>Library</h1>
      </header>
      <div className="filters">
        {(["q", "topic", "source"] as const).map((k) => (
          <label key={k}>
            {k === "q" ? "Search" : k}
            <input
              value={filters[k]}
              onChange={(e) => {
                set({ ...filters, [k]: e.target.value });
                page(0);
              }}
            />
          </label>
        ))}
        <label>
          State
          <select
            value={filters.status}
            onChange={(e) => {
              set({ ...filters, status: e.target.value });
              page(0);
            }}
          >
            {["", "Idea", "Draft", "Approved", "Published"].map((x) => (
              <option key={x} value={x}>
                {x || "All states"}
              </option>
            ))}
          </select>
        </label>
      </div>
      <Notice text={msg} />
      {rows.length === 0 && <p>No matching entries.</p>}
      {rows.map((r) => (
        <a className="entry" key={r.id} href={"/studio/" + r.id}>
          <small>
            {r.status} · {r.topic || "Personal idea"}
          </small>
          <h2>{r.title}</h2>
          {r.excerpt}
          <ArrowUpRight size={16} />
        </a>
      ))}
      <footer>
        <button disabled={!offset} onClick={() => page(offset - 30)}>
          Previous
        </button>
        <button disabled={rows.length < 30} onClick={() => page(offset + 30)}>
          Next
        </button>
      </footer>
    </>
  );
}
function App() {
  const [prefs, set] = useState<any>(),
    [msg, note] = useState("");
  const path = location.pathname.split("/")[1] || "today";
  async function authenticate() {
    try {
      set(await api("/settings"));
      note("");
    } catch (e) {
      if (String(e).includes("Sign in")) set(null);
      else note(String(e));
    }
  }
  useEffect(() => {
    authenticate();
  }, []);
  if (prefs === undefined)
    return (
      <main>
        <Notice text={msg || "Opening workspace…"} />
        {msg && <button onClick={authenticate}>Retry</button>}
      </main>
    );
  if (!prefs) return <Login done={authenticate} />;
  return (
    <div className="shell">
      <aside>
        <a href="/" className="brand">
          <Feather />
          ContentPilot
        </a>
        <nav>
          {[
            ["today", "Today", Sun],
            ["studio", "Studio", NotebookPen],
            ["library", "Library", LibraryBig],
            ["settings", "Settings", Settings2],
          ].map(([id, label, icon]) => {
            const Icon = icon as typeof Sun;
            return (
              <a
                key={String(id)}
                href={"/" + id}
                aria-current={path === id ? "page" : undefined}
              >
                <Icon size={18} />
                {String(label)}
              </a>
            );
          })}
        </nav>
        <button
          className="logout"
          onClick={async () => {
            await api("/logout", "POST");
            location.assign("/");
          }}
        >
          <LogOut size={16} />
          Sign out
        </button>
      </aside>
      <main>
        {path === "settings" ? (
          <Settings prefs={prefs} onSave={set} />
        ) : path === "library" ? (
          <Library />
        ) : path === "studio" ? (
          <Studio prefs={prefs} />
        ) : (
          <Today />
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);

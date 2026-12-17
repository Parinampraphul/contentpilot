import { useState, useEffect } from "react";
import { api } from "./api";
export default function Settings({
  prefs,
  onSave,
}: {
  prefs: any;
  onSave: (p: any) => void;
}) {
  const [sources, list] = useState<any[]>([]),
    [msg, note] = useState("");
  const blank = {
    source_name: "",
    source_url: "",
    source_type: "RSS",
    priority_level: 3,
    is_active: true,
    description: "",
  };
  const [source, edit] = useState(blank),
    [sid, id] = useState(0),
    [style, tone] = useState(prefs.style);
  const [interests, weights] = useState(
      Object.entries(prefs.interests)
        .map(([k, v]) => k + " = " + v)
        .join("\n"),
    ),
    [presets, templates] = useState(
      Object.entries(prefs.presets)
        .map(([k, v]) => k + " = " + v)
        .join("\n"),
    );
  async function load() {
    list(await api("/sources?all=true"));
  }
  useEffect(() => {
    load().catch((e) => note(String(e)));
  }, []);
  function pairs(s: string, numeric: boolean) {
    return Object.fromEntries(
      s
        .split("\n")
        .filter(Boolean)
        .map((line) => {
          const i = line.indexOf("=");
          if (i < 1) throw Error("Use one name = value per line");
          return [
            line.slice(0, i).trim(),
            numeric ? Number(line.slice(i + 1)) : line.slice(i + 1).trim(),
          ];
        }),
    );
  }
  return (
    <>
      <h1>Settings</h1>
      <p role="status">{msg}</p>
      <section className="paper">
        <h2>Content sources</h2>
        {sources.map((s) => (
          <div className="row" key={s.source_id}>
            <div>
              <strong>{s.source_name}</strong>
              <small>
                {s.source_type} · {s.is_active ? "Active" : "Paused"} ·{" "}
                {s.last_fetch_status || "Never refreshed"}
              </small>
            </div>
            <button
              className="secondary"
              onClick={() => {
                id(s.source_id);
                edit({
                  ...blank,
                  ...Object.fromEntries(
                    Object.keys(blank).map((k) => [k, s[k] ?? ""]),
                  ),
                });
              }}
            >
              Edit
            </button>
          </div>
        ))}
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            try {
              await api(
                "/sources" + (sid ? "/" + sid : ""),
                sid ? "PUT" : "POST",
                source,
              );
              await load();
              edit(blank);
              id(0);
              note("Source saved");
            } catch (err) {
              note(String(err));
            }
          }}
        >
          <h3>{sid ? "Edit source" : "Add source"}</h3>
          <label>
            Publisher
            <input
              required
              value={source.source_name}
              onChange={(e) => edit({ ...source, source_name: e.target.value })}
            />
          </label>
          <label>
            Source URL
            <input
              required
              type="url"
              placeholder="https://publisher.com/feed.xml"
              value={source.source_url}
              onChange={(e) => edit({ ...source, source_url: e.target.value })}
            />
          </label>
          <div className="line">
            <label>
              Type
              <select
                value={source.source_type}
                onChange={(e) =>
                  edit({ ...source, source_type: e.target.value })
                }
              >
                {["RSS", "API", "WEB"].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </label>
            <label>
              Priority
              <input
                type="number"
                min="1"
                max="5"
                required
                value={source.priority_level}
                onChange={(e) =>
                  edit({ ...source, priority_level: Number(e.target.value) })
                }
              />
            </label>
            <label>
              Status
              <select
                value={String(source.is_active)}
                onChange={(e) =>
                  edit({ ...source, is_active: e.target.value === "true" })
                }
              >
                <option value="true">Active</option>
                <option value="false">Paused</option>
              </select>
            </label>
          </div>
          <button>Save source</button>{" "}
          {sid > 0 && (
            <button
              type="button"
              className="secondary"
              onClick={() => {
                edit(blank);
                id(0);
              }}
            >
              Cancel
            </button>
          )}
        </form>
      </section>
      <section className="paper">
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            try {
              onSave(
                await api("/settings", "PUT", {
                  style,
                  interests: pairs(interests, true),
                  presets: pairs(presets, false),
                }),
              );
              note("Preferences saved");
            } catch (err) {
              note(String(err));
            }
          }}
        >
          <h2>Writing preferences</h2>
          <label>
            Voice and audience
            <textarea value={style} onChange={(e) => tone(e.target.value)} />
          </label>
          <label>
            Interests · one topic = weight (1–5) per line
            <textarea
              rows={6}
              value={interests}
              onChange={(e) => weights(e.target.value)}
            />
          </label>
          <label>
            Writing presets · one name = instruction per line
            <textarea
              rows={6}
              value={presets}
              onChange={(e) => templates(e.target.value)}
            />
          </label>
          <button>Save preferences</button>
        </form>
      </section>
    </>
  );
}

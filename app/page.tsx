"use client";
import { Copilot, Insights, Samples } from "./Insights";
import { useEffect, useState, FormEvent } from "react";
import {
  Layers,
  Plus,
  ArrowRight,
  CheckCircle2,
  LogOut,
  CalendarDays,
  LayoutDashboard,
  ShieldCheck,
  Radio,
  Target,
  Wallet,
  Rocket,
  History,
  RefreshCw,
} from "lucide-react";
type MapOf<T> = Record<string, T>;
type Row = {
  recommended?: number;
  cost: number;
  budget: number;
  selected: boolean;
  rationale: string;
  audience: string;
};
type Asset = {
  source?: string;
  content: MapOf<string>;
  approved: boolean;
  version: number;
};
type Plan = {
  id: string;
  revision: number;
  status: string;
  brief: {
    title: string;
    program: string;
    date: string;
    time: string;
    event_type: string;
    audience: string;
    budget: number;
    goal: number;
  };
  channels: MapOf<Row>;
  assets: MapOf<Asset>;
  limits: MapOf<MapOf<number>>;
  audit: { revision: number; action: string; actor: string; at: string }[];
  launch: null | { campaigns: string[]; at: string };
};
type User = { email: string; role: string };
const money = (n: number) => "$" + n.toLocaleString("en-US"),
  date = (s: string) =>
    new Date(s).toLocaleString("en-US", {
      dateStyle: "medium",
      timeStyle: "short",
    });
const colors = [
  "#5741da",
  "#2981ce",
  "#ee8655",
  "#18a38b",
  "#b351ac",
  "#dfae37",
];
async function api(path: string, body?: object) {
  const r = await fetch(
    "/api/" + path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Campaign": "1" },
          body: JSON.stringify(body),
        }
      : {},
  );
  const data = await r.json().catch(() => {
    throw Error("Server unavailable. Check your connection and retry.");
  });
  if (!r.ok)
    throw Error(
      Array.isArray(data.detail)
        ? data.detail
            .map(
              (v: { msg: string; loc: string[] }) =>
                v.loc.slice(1).join(".") + " " + v.msg,
            )
            .join(", ")
        : data.detail,
    );
  return data;
}
const brand = (
  <div className="brand">
    <Layers />
    CampaignOS
  </div>
);
export default function Home() {
  const [user, setUser] = useState<User>(),
    [plans, setPlans] = useState<Plan[]>([]),
    [id, setId] = useState(""),
    [busy, setBusy] = useState(true),
    [err, setError] = useState(""),
    [msg, setMessage] = useState("");
  async function run(f: () => Promise<void>) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await f();
    } catch (e) {
      const message = (e as Error).message;
      setError(message);
      if (message === "Sign in again.") {
        setUser(undefined);
        setPlans([]);
        setId("");
      }
    } finally {
      setBusy(false);
    }
  }
  async function enter(u: User) {
    setUser(u);
    if (u.role === "marketing") setPlans(await api("plans"));
  }
  useEffect(() => {
    void fetch("/api/me")
      .then(async (r) => {
        if (r.ok) await enter(await r.json());
      })
      .catch(() => setError("Could not load session. Please refresh."))
      .finally(() => setBusy(false));
  }, []);
  function go(s: string) {
    setId(s);
    setMessage("");
    setError("");
    window.scrollTo(0, 0);
  }
  function save(p: Plan, message: string) {
    setPlans([p, ...plans.filter((v) => v.id !== p.id)]);
    if (id !== p.id) go(p.id);
    setMessage(message);
  }
  function submit(e: FormEvent<HTMLFormElement>, login = false) {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(e.currentTarget));
    void run(async () => {
      if (login) await enter(await api("login", data));
      else
        save(
          await api("plans", {
            ...data,
            goal: Number(data.goal),
            budget: Number(data.budget),
          }),
          "Six recommendations ready",
        );
    });
  }
  const plan = plans.find((p) => p.id === id);
  const feedback = (
    <div role="status" className={err ? "error" : "notice"}>
      {busy ? "Working…" : err || msg}
    </div>
  );
  const logout = (
    <button
      className="plain"
      onClick={() =>
        run(async () => {
          await api("logout", {});
          setUser(undefined);
          setPlans([]);
          go("");
        })
      }
    >
      <LogOut />
      Sign out
    </button>
  );
  if (!user || user.role !== "marketing")
    return (
      <main className="entry">
        <section>
          {brand}
          <h1>Plan. Approve. Launch.</h1>
          <p>Connected University · Marketing workspace</p>
          {user ? (
            <>
              <h2>Access denied</h2>
              <p>Admissions Advisors cannot access the planner.</p>
              {logout}
            </>
          ) : (
            <form onSubmit={(e) => submit(e, true)}>
              <label>
                University email
                <input
                  required
                  type="email"
                  name="email"
                  autoComplete="username"
                />
              </label>
              <label>
                Password
                <input
                  required
                  type="password"
                  name="password"
                  autoComplete="current-password"
                />
              </label>
              <button disabled={busy}>
                Sign in <ArrowRight />
              </button>
            </form>
          )}
          {feedback}
        </section>
      </main>
    );
  return (
    <>
      <header>
        <div>
          {brand}
          <button className="nav" onClick={() => go("")}>
            <LayoutDashboard />
            Dashboard
          </button>
          <span className="ml-auto hidden md:block">Connected University</span>
          {logout}
        </div>
      </header>
      <main aria-busy={busy}>
        <fieldset disabled={busy}>
          {id && (
            <button className="plain" onClick={() => go("")}>
              ← All events
            </button>
          )}
          {feedback}
          {!id ? (
            <>
              <div className="line">
                <div>
                  <small>Marketing workspace</small>
                  <h1>Event dashboard</h1>
                  <p>Plan. Approve. Launch.</p>
                </div>
                <button onClick={() => go("new")}>
                  <Plus />
                  New event
                </button>
              </div>
              <div className="metrics">
                {["Draft", "Approved", "Launched"].map((s, i) => (
                  <section key={s}>
                    {
                      [
                        <CalendarDays key="a" />,
                        <ShieldCheck key="b" />,
                        <Rocket key="c" />,
                      ][i]
                    }
                    {s}
                    <strong>
                      {plans.filter((p) => p.status === s).length}
                    </strong>
                  </section>
                ))}
              </div>
              <section>
                <h2>Campaign plans</h2>
                <p>
                  Review a saved event or start with one of three sample briefs
                  under New event.
                </p>
                {!plans.length && (
                  <p>
                    No events yet. Create your first event to get a channel
                    forecast.
                  </p>
                )}
                {[...plans]
                  .sort((a, b) => b.audit[0].at.localeCompare(a.audit[0].at))
                  .map((p) => (
                    <button
                      className="event"
                      key={p.id}
                      onClick={() => go(p.id)}
                    >
                      <CalendarDays />
                      <span>
                        {p.brief.title}
                        <em>
                          {p.brief.program} · {p.brief.date}
                        </em>
                      </span>
                      <b className="ml-auto">{p.status}</b>
                      <ArrowRight />
                    </button>
                  ))}
              </section>
            </>
          ) : id === "new" ? (
            <section className="brief">
              <small>01 / Event brief</small>
              <h1>Plan an event</h1>
              <form className="grid md:grid-cols-2 gap-x-5" onSubmit={submit}>
                <Samples />
                <BriefAssistant />
                <label>
                  Event type
                  <select name="event_type">
                    {["Webinar", "Open house", "Workshop", "Info session"].map(
                      (k) => (
                        <option key={k}>{k}</option>
                      ),
                    )}
                  </select>
                </label>
                {[
                  ["program", "Program", "text", 70],
                  ["title", "Event title", "text", 70],
                  ["audience", "Target audience", "text", 140],
                  ["date", "Event date", "date"],
                  ["time", "Time (UTC)", "time"],
                  ["goal", "Registration goal", "number"],
                  ["budget", "Paid budget (USD)", "number"],
                ].map(([k, l, t, n]) => (
                  <label key={k}>
                    {l}
                    <input
                      required
                      name={String(k)}
                      type={String(t)}
                      maxLength={n as number}
                      min={t === "number" ? 1 : undefined}
                    />
                  </label>
                ))}
                <button className="md:col-span-2">
                  Get recommendations <ArrowRight />
                </button>
              </form>
            </section>
          ) : (
            plan && (
              <Workspace
                key={plan.id + plan.revision}
                p={plan}
                send={(action, extra = {}) =>
                  run(async () =>
                    save(
                      await api("plans/" + id, {
                        action,
                        revision: plan.revision,
                        ...extra,
                      }),
                      action === "launch"
                        ? "Simulation complete"
                        : "Changes saved",
                    ),
                  )
                }
              />
            )
          )}
        </fieldset>
      </main>
    </>
  );
}
function BriefAssistant() {
  const [prompt, setPrompt] = useState(""),
    [reply, setReply] = useState("");
  function fill(form: HTMLFormElement) {
    const match = prompt
      .trim()
      .match(
        /^plan (?:an? )?(webinar|workshop|open house|info session) for (.{1,70}?) on ([a-z]+) (\d{1,2})(?:,? (\d{4}))? with \$([\d,]+)\.?$/i,
      );
    if (!match)
      return setReply(
        "Try the format above, with a month name and US dollar budget.",
      );
    const [, event, program, month, day, year, amount] = match;
    const index = "jan feb mar apr may jun jul aug sep oct nov dec"
      .split(" ")
      .indexOf(month.slice(0, 3).toLowerCase());
    const now = new Date();
    const start = new Date(
      Date.UTC(Number(year || now.getUTCFullYear()), index, Number(day)),
    );
    if (!year && start.getTime() < now.getTime())
      start.setUTCFullYear(start.getUTCFullYear() + 1);
    if (
      index < 0 ||
      start.getUTCMonth() !== index ||
      !Number(amount.replaceAll(",", ""))
    )
      return setReply("Check the event date and budget.");
    const event_type = event[0].toUpperCase() + event.slice(1).toLowerCase();
    const data = {
      event_type,
      program,
      title: program.length + event_type.length < 70 ? program + " " + event_type : program,
      date: start.toISOString().slice(0, 10),
      budget: amount.replaceAll(",", ""),
    };
    for (const [name, value] of Object.entries(data)) {
      const field = form.elements.namedItem(name);
      if (
        field instanceof HTMLInputElement ||
        field instanceof HTMLSelectElement
      )
        field.value = value;
    }
    setReply(
      "I filled the brief for " +
        data.date +
        ". Check the details and add audience, time and goal below.",
    );
  }
  return (
    <details className="md:col-span-2 mb-5">
      <summary>Brief assistant</summary>
      <p>Plan a webinar for Online MBA on Jan 14 with $4,000.</p>
      <textarea
        aria-label="Describe your event"
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
      />
      <button
        type="button"
        className="plain"
        onClick={(e) => fill(e.currentTarget.form!)}
      >
        Fill brief
      </button>
      <p aria-live="polite">{reply}</p>
    </details>
  );
}
function Workspace({
  p,
  send,
}: {
  p: Plan;
  send: (a: string, x?: object) => void;
}) {
  const [rows, setRows] = useState(p.channels),
    [assets, setAssets] = useState(p.assets);
  const b = p.brief,
    entries = Object.entries(rows),
    chosen = entries.filter(([, v]) => v.selected),
    total = chosen.reduce((s, [, r]) => s + r.budget, 0),
    forecast = chosen.reduce((s, [, r]) => s + r.budget / r.cost, 0),
    dirty = JSON.stringify(rows) !== JSON.stringify(p.channels),
    draft = p.status === "Draft",
    live = !!p.launch,
    edited = JSON.stringify(assets) !== JSON.stringify(p.assets),
    ready = !draft && !edited && Object.values(assets).every((v) => v.approved);
  function approve(a: string, label: string, asset = "") {
    if (window.confirm(label + "?")) send(a, { confirm: true, asset });
  }
  return (
    <>
      <div className="line">
        <div>
          <small>
            {b.event_type} / {b.program}
          </small>
          <h1>{b.title}</h1>
          <p>
            {b.date} · {b.time} UTC · {b.audience}
          </p>
        </div>
        <b>{p.status}</b>
      </div>
      <div className="metrics">
        <section>
          <Wallet />
          Selected spend<strong>{money(total)}</strong>of {money(b.budget)} ·{" "}
          {((total / b.budget) * 100).toFixed(1)}%
          <div className="flex overflow-hidden rounded mt-3 bg-slate-100">
            {entries.map(([k, r], i) => (
              <i
                key={k}
                style={{
                  width: (r.selected ? (r.budget / b.budget) * 100 : 0) + "%",
                  background: colors[i],
                  height: 8,
                }}
              />
            ))}
          </div>
        </section>
        <section>
          <Radio />
          Estimated registrations<strong>{+forecast.toFixed(2)}</strong>
          {chosen.length} selected channels
        </section>
        <section>
          <Target />
          Gap to goal
          <strong>{+Math.max(0, b.goal - forecast).toFixed(2)}</strong>Target ·{" "}
          {b.goal.toLocaleString()}
        </section>
      </div>
      <Copilot id={p.id} revision={p.revision} />
      <Insights rows={rows} goal={b.goal} budget={b.budget} />
      {p.launch && (
        <section className="success">
          <h2>Simulated launch complete</h2>
          <time dateTime={p.launch.at}>{date(p.launch.at)}</time>
          <h3 className="mt-3 font-semibold">Launched campaigns</h3>
          <ul aria-label="Launched campaigns" className="my-2 flex flex-wrap gap-2">
            {p.launch.campaigns.map((name) => (
              <li key={name} className="rounded-lg bg-white px-3 py-1">{name}</li>
            ))}
          </ul>
          <p>No ads published or messages sent.</p>
        </section>
      )}
      <details open={draft}>
        <summary>02 · Channel plan</summary>
        <section>
          {entries.map(([k, r], i) => {
            function patch(v: Partial<Row>) {
              setRows({ ...rows, [k]: { ...r, ...v } });
            }
            return (
              <article key={k} className="channel">
                <label>
                  <input
                    type="checkbox"
                    checked={r.selected}
                    disabled={live || edited}
                    onChange={(e) => patch({ selected: e.target.checked })}
                  />
                  <i style={{ background: colors[i] }} />
                  {k}
                  <em>{r.audience}</em>
                  <p>{r.rationale}</p>
                  {r.recommended !== undefined && (
                    <em>Recommended {money(r.recommended)}</em>
                  )}
                </label>
                <label>
                  Budget ($)
                  <input
                    aria-label={k + " budget"}
                    type="number"
                    min="0"
                    disabled={live || edited}
                    max={10000000}
                    value={r.budget || ""}
                    onChange={(e) => patch({ budget: Number(e.target.value) })}
                  />
                </label>
                <div>
                  <input
                    aria-label={k + " slider"}
                    type="range"
                    min={0}
                    max={b.budget}
                    value={r.budget}
                    disabled={live || edited}
                    onChange={(e) => patch({ budget: Number(e.target.value) })}
                  />
                  {money(r.cost)} / reg
                  <em>{+(r.budget / r.cost).toFixed(2)} est.</em>
                </div>
              </article>
            );
          })}
          {!live && (
            <div className="line">
              <p>
                {total > b.budget
                  ? "Over budget. Reduce selected allocations."
                  : dirty
                    ? "Save changes before approval."
                    : "Forecast based on modeled channel costs."}
              </p>
              {dirty ? (
                <button
                  onClick={() => {
                    if (draft || confirm("Reset approvals and discard assets?"))
                      send("save", {
                        allocations: Object.fromEntries(
                          entries.map(([k, { budget, selected }]) => [
                            k,
                            { budget, selected },
                          ]),
                        ),
                      });
                  }}
                >
                  Save plan
                </button>
              ) : (
                draft && (
                  <button
                    disabled={
                      !total ||
                      total > b.budget ||
                      chosen.some(([, v]) => !v.budget)
                    }
                    onClick={() =>
                      approve(
                        "approve_plan",
                        "Approve plan and generate assets",
                      )
                    }
                  >
                    Approve plan
                  </button>
                )
              )}
            </div>
          )}
        </section>
      </details>
      {!draft && (
        <>
          <h2>03 · Review assets</h2>
          <p>Saving edits or regenerating clears the asset’s approval.</p>
          {Object.entries(assets).map(([k, v]) => {
            const changed = JSON.stringify(v) !== JSON.stringify(p.assets[k]),
              locked = dirty || (edited && !changed);
            return (
              <section key={k}>
                <div className="line">
                  <h2>
                    {k}
                    <em>
                      Version {v.version} / {v.source || "Original"}
                    </em>
                  </h2>
                  <b>
                    {changed ? "Unsaved" : v.approved ? "Approved" : "Review"}
                  </b>
                </div>
                <div className="grid md:grid-cols-2 gap-6">
                  <div>
                    {Object.entries(v.content).map(([f, t]) => (
                      <label key={f}>
                        {f} · {Array.from(t).length}/{p.limits[k][f]}
                        <textarea
                          disabled={live || locked || f === "Email consent"}
                          value={t}
                          onChange={(e) =>
                            setAssets({
                              ...assets,
                              [k]: {
                                ...v,
                                content: { ...v.content, [f]: e.target.value },
                              },
                            })
                          }
                        />
                      </label>
                    ))}
                  </div>
                  <aside data-kind={k}>
                    <small>
                      {k === "Google Search"
                        ? "Sponsored / connected.example.edu"
                        : k === "Email"
                          ? "From: events@example.edu"
                          : k + " / Connected University"}
                    </small>
                    {Object.entries(v.content).map(([f, t], i) =>
                      i === 0 ? (
                        <h2 key={f}>{t}</h2>
                      ) : k === "Registration form" ? (
                        f === "Email consent" ? (
                          <label key={f}>
                            <input type="checkbox" required /> {t} *
                          </label>
                        ) : (
                          <input
                            key={f}
                            aria-label={t}
                            placeholder={t}
                            disabled
                          />
                        )
                      ) : (
                        <p className="whitespace-pre-line" key={f}>
                          {t}
                        </p>
                      ),
                    )}
                  </aside>
                </div>
                <div className="line">
                  <span className="flex gap-2">
                    <ShieldCheck />
                    {changed ? "Save to check compliance" : "Compliance passed"}
                  </span>
                  {!live && (
                    <div className="flex flex-wrap gap-2">
                      {changed ? (
                        <>
                          <button
                            className="plain"
                            onClick={() => setAssets(p.assets)}
                          >
                            Discard
                          </button>
                          <button
                            onClick={() =>
                              send("edit", { asset: k, content: v.content })
                            }
                          >
                            Save edit
                          </button>
                        </>
                      ) : (
                        <>
                          <button
                            className="plain"
                            disabled={locked}
                            onClick={() => send("regenerate", { asset: k })}
                          >
                            <RefreshCw />
                            Regenerate
                          </button>
                          {!v.approved && (
                            <button
                              disabled={locked}
                              onClick={() =>
                                approve("approve_asset", "Approve " + k, k)
                              }
                            >
                              <CheckCircle2 />
                              Approve asset
                            </button>
                          )}
                        </>
                      )}
                    </div>
                  )}
                </div>
              </section>
            );
          })}
          {!live && (
            <section className="line">
              <div>
                <h2>04 · Launch simulation</h2>
                <p>
                  All current assets must be approved. No real ads will run.
                </p>
              </div>
              <button
                disabled={!ready || dirty}
                onClick={() => approve("launch", "Confirm simulated launch")}
              >
                <Rocket />
                Simulate launch
              </button>
            </section>
          )}
        </>
      )}
      <section>
        <h2 className="flex gap-2">
          <History />
          Activity timeline
        </h2>
        {p.audit.map((x) => (
          <article key={x.at}>
            {x.action} <small>v{x.revision}</small>
            <em>
              {x.actor} · {date(x.at)}
            </em>
          </article>
        ))}
      </section>
    </>
  );
}

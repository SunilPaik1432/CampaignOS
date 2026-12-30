import { useState } from "react";
import { MessagesSquare, ChartNoAxesCombined } from "lucide-react";
type Allocation = {
  budget: number;
  cost: number;
  selected: boolean;
  recommended?: number;
};
const fmt = (n: number) =>
  n.toLocaleString("en-US", { maximumFractionDigits: 1 });

export function Insights({
  rows,
  goal,
  budget,
}: {
  rows: Record<string, Allocation>;
  goal: number;
  budget: number;
}) {
  const entries = Object.entries(rows);
  const spend = entries.reduce(
    (s, [, r]) => s + (r.selected ? r.budget : 0),
    0,
  );
  const compare = entries.map(([name, r]) => ({
    name,
    actual: r.selected ? r.budget / r.cost : 0,
    base: (r.recommended ?? r.budget) / r.cost,
  }));
  const max = Math.max(1, ...compare.flatMap((x) => [x.actual, x.base]));
  const current = compare.reduce((n, v) => n + v.actual, 0);
  const recommended = compare.reduce((n, v) => n + v.base, 0);
  const gap = goal - current;
  return (
    <section className="grid md:grid-cols-2 gap-8">
      <div>
        <small className="flex gap-2">
          <ChartNoAxesCombined />
          Registration comparison
        </small>
        <h2>Current vs. recommended</h2>
        <p>
          Purple bars show the current estimate. Gray bars show the original
          mix.
        </p>
        {compare.map(({ name, actual, base }) => (
          <div className="comparison" key={name}>
            <span>{name}</span>
            <div aria-hidden>
              <i style={{ width: (actual / max) * 100 + "%" }} />
              <i style={{ width: (base / max) * 100 + "%" }} />
            </div>
            <span>
              {fmt(actual)} / {fmt(base)}
            </span>
          </div>
        ))}
      </div>
      <div className="outlook">
        <small>Forecast assumptions</small>
        <h2>{fmt(current - recommended)} registrations vs. original mix</h2>
        <p>
          Spend ÷ modeled cost per registration, summed before rounding. Blended
          cost {current ? "$" + fmt(spend / current) : "unavailable"}.
        </p>
        <h2>
          {fmt(current / 1.2)} to {fmt(current / 0.8)} registrations
        </h2>
        <p>
          If all costs rise or fall by 20%. This scenario assumes linear
          response and no audience overlap.
        </p>
        <hr className="my-4 border-indigo-200" />
        <strong className="tip">
          {spend > budget
            ? "Reduce selected spend by $" + fmt(spend - budget)
            : gap > 0
              ? "Aim for a blended cost of $" + fmt(budget / goal) + " or less."
              : "Goal met in the base case."}
        </strong>
        <p>
          {gap > 0
            ? "Check available audiences before shifting funds to lower-cost channels."
            : "Review audience overlap and test the higher-cost scenario before approval."}
        </p>
      </div>
    </section>
  );
}
export function Copilot({ id, revision }: { id: string; revision: number }) {
  const [input, setInput] = useState(""),
    [messages, setMessages] = useState<{ q: string; a: string }[]>([]),
    [busy, setBusy] = useState(false);
  async function ask(question: string) {
    if (!question.trim() || busy) return;
    setBusy(true);
    let a = "Could not load advice. Check your session and retry.";
    try {
      const res = await fetch("/api/plans/" + id + "/assistant", {
        method: "POST",
        headers: { "X-Campaign": "1", "Content-Type": "application/json" },
        body: JSON.stringify({ question, previous: messages.at(-1)?.q || "" }),
      });
      if (res.ok) {
        const result = await res.json();
        a =
          result.revision === revision
            ? result.reply
            : "This plan changed. Reload to get current advice.";
      }
    } catch {
      a = "Connection lost. Try again.";
    }
    setMessages((m) => [...m, { q: question, a }]);
    setInput("");
    setBusy(false);
  }
  return (
    <details className="copilot">
      <summary>
        <MessagesSquare className="inline mr-2" />
        Ask about this plan
      </summary>
      <p>
        Uses saved allocations. Answers are read-only and reset when the plan
        changes.
      </p>
      <div className="flex flex-wrap gap-2 my-3">
        {[
          "Compare Meta vs LinkedIn at $500",
          "How far from goal?",
          "What’s next?",
        ].map((t) => (
          <button
            className="plain"
            disabled={busy}
            key={t}
            onClick={() => ask(t)}
          >
            {t}
          </button>
        ))}
      </div>
      <div role="log" aria-live="polite">
        {messages.map(({ q, a }, i) => (
          <article key={i}>
            <strong className="tip">{q}</strong>
            <p className="whitespace-pre-line">{a}</p>
          </article>
        ))}
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void ask(input);
        }}
      >
        <label>
          Ask a question
          <input
            maxLength={500}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="What if I spent $300 on Search?"
          />
        </label>
        <button disabled={busy || !input.trim()}>
          {busy ? "Checking…" : "Ask assistant"}
        </button>
      </form>
    </details>
  );
}

export function Samples() {
  const examples = [
    [
      "Webinar",
      "Online MBA",
      "Working professionals",
      "MBA live Q&A",
      4000,
      180,
    ],
    [
      "Open house",
      "Computer Science",
      "Families and high school seniors",
      "Explore campus",
      2500,
      100,
    ],
    [
      "Workshop",
      "Data Analytics",
      "Career changers",
      "Data lab workshop",
      1800,
      75,
    ],
  ] as const;
  return (
    <div className="md:col-span-2 flex flex-wrap gap-2 mb-4">
      {examples.map(([event_type, program, audience, title, budget, goal]) => (
        <button
          type="button"
          className="plain"
          key={program}
          onClick={(e) => {
            const form = e.currentTarget.form!;
            for (const [name, value] of Object.entries({
              event_type,
              program,
              audience,
              title,
              budget,
              goal,
              date: new Date(Date.now() + 45 * 86400000)
                .toISOString()
                .slice(0, 10),
              time: "17:00",
            })) {
              const field = form.elements.namedItem(name);
              if (
                field instanceof HTMLInputElement ||
                field instanceof HTMLSelectElement
              )
                field.value = String(value);
            }
          }}
        >
          {program} sample
        </button>
      ))}
    </div>
  );
}

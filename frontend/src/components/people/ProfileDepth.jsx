import { useMemo, useState } from "react";
import { Check, MessageCircleQuestion, Plus, Quote, Search, Sparkles, X } from "lucide-react";
import { toast } from "sonner";
import { api, apiMessage } from "@/lib/api";
import { cn } from "@/lib/utils";

const field = "w-full rounded-2xl border border-[#1a1509]/10 bg-[#ffffff] px-4 py-3 text-sm text-slate-100 outline-none focus:border-gold/60";
const slug = (v) => String(v).toLowerCase().replace(/[^a-z0-9]+/g, "-");

/** Searchable, category-tabbed interest picker — tags, not hundreds of checkboxes. */
export const TagPicker = ({ groups = [], value = [], onChange, max = 25, testId = "tag-picker", allowCustom = true }) => {
  const [q, setQ] = useState("");
  const [tab, setTab] = useState("ALL");
  const all = useMemo(() => groups.flatMap((g) => g.items.map((i) => ({ item: i, group: g.group }))), [groups]);
  const term = q.trim().toLowerCase();
  const visible = all.filter((x) => (tab === "ALL" || x.group === tab) && (!term || x.item.toLowerCase().includes(term)));
  const exact = all.some((x) => x.item.toLowerCase() === term);
  const toggle = (item) => {
    if (value.includes(item)) return onChange(value.filter((v) => v !== item));
    if (value.length >= max) return toast.message(`You can choose up to ${max}.`);
    onChange([...value, item]);
  };
  const addCustom = () => {
    const v = q.trim().slice(0, 30);
    if (!v || exact || value.includes(v)) return;
    toggle(v); setQ("");
  };
  return (
    <div data-testid={testId} className="space-y-3">
      {value.length > 0 && (
        <div className="flex flex-wrap gap-2" data-testid={`${testId}-selected`}>
          {value.map((v) => (
            <button key={v} type="button" onClick={() => toggle(v)} className="inline-flex items-center gap-1 rounded-full bg-gold/[0.16] px-3 py-1.5 text-[13px] font-medium text-gold-deep">
              {v}<X className="h-3.5 w-3.5" />
            </button>
          ))}
          <span className="self-center text-[12px] text-slate-500">{value.length}/{max}</span>
        </div>
      )}
      <div className="relative">
        <Search className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
        <input value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addCustom(); } }}
          placeholder="Search interests — cricket, K-pop, street food…" className={cn(field, "pl-10")} data-testid={`${testId}-search`} />
      </div>
      <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1 no-scrollbar" data-testid={`${testId}-tabs`}>
        {["ALL", ...groups.map((g) => g.group)].map((g) => (
          <button key={g} type="button" onClick={() => setTab(g)} data-testid={`${testId}-tab-${slug(g)}`}
            className={cn("shrink-0 rounded-full px-3.5 py-1.5 text-[12px] font-semibold uppercase tracking-[0.12em] transition",
              tab === g ? "bg-[#1a1509] text-[#ffffff]" : "bg-[#f4efe5] text-slate-400 hover:text-slate-200")}>
            {g === "ALL" ? "All" : g}
          </button>
        ))}
      </div>
      <div className="flex max-h-64 flex-wrap gap-2 overflow-y-auto">
        {visible.map(({ item }) => {
          const on = value.includes(item);
          return (
            <button key={item} type="button" onClick={() => toggle(item)} aria-pressed={on} data-testid={`${testId}-${slug(item)}`}
              className={cn("rounded-full border px-3.5 py-2 text-[13px] transition",
                on ? "border-gold bg-gold/[0.16] font-medium text-gold-deep" : "border-[#1a1509]/10 bg-[#ffffff] text-slate-300 hover:border-gold/40")}>
              {on && <Check className="-ml-0.5 mr-1 inline h-3.5 w-3.5" />}{item}
            </button>
          );
        })}
        {allowCustom && term && !exact && (
          <button type="button" onClick={addCustom} data-testid={`${testId}-add-custom`} className="inline-flex items-center gap-1 rounded-full border border-dashed border-gold/50 px-3.5 py-2 text-[13px] text-gold-deep">
            <Plus className="h-3.5 w-3.5" /> Add “{q.trim().slice(0, 30)}”
          </button>
        )}
        {!visible.length && !term && <p className="text-sm text-slate-500">Nothing here yet.</p>}
      </div>
    </div>
  );
};

/** Free-form tags (places). Enter or comma adds. */
export const TagInput = ({ value = [], onChange, placeholder, max = 10, testId }) => {
  const [draft, setDraft] = useState("");
  const add = () => {
    const v = draft.trim().replace(/,$/, "").slice(0, 40);
    if (!v || value.some((x) => x.toLowerCase() === v.toLowerCase())) { setDraft(""); return; }
    if (value.length >= max) { toast.message(`Up to ${max}.`); return; }
    onChange([...value, v]); setDraft("");
  };
  return (
    <div data-testid={testId} className="flex min-h-[48px] flex-wrap items-center gap-2 rounded-2xl border border-[#1a1509]/10 bg-[#ffffff] px-3 py-2 focus-within:border-gold/60">
      {value.map((v) => (
        <span key={v} className="inline-flex items-center gap-1 rounded-full bg-[#f4efe5] px-3 py-1 text-[13px] text-slate-200">
          {v}<button type="button" aria-label={`Remove ${v}`} onClick={() => onChange(value.filter((x) => x !== v))}><X className="h-3.5 w-3.5" /></button>
        </span>
      ))}
      <input value={draft} onChange={(e) => (e.target.value.endsWith(",") ? (setDraft(e.target.value), setTimeout(add)) : setDraft(e.target.value))}
        onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); add(); } }} onBlur={add}
        placeholder={value.length ? "" : placeholder} className="min-w-[8rem] flex-1 bg-transparent py-1 text-sm text-slate-100 outline-none" data-testid={testId && `${testId}-input`} />
    </div>
  );
};

/** Pick a few "Get to know me" questions and answer them — never a long questionnaire. */
export const QuickAnswersEditor = ({ questions = [], value = [], onChange, max = 6, maxLength = 120 }) => {
  const used = new Set(value.map((v) => v.key));
  const remaining = questions.filter((q) => !used.has(q.key));
  const setAnswer = (key, answer) => onChange(value.map((v) => (v.key === key ? { ...v, answer } : v)));
  return (
    <div className="space-y-3" data-testid="quick-answers-editor">
      {value.map((v) => {
        const q = questions.find((x) => x.key === v.key);
        if (!q) return null;
        return (
          <div key={v.key} className="rounded-2xl bg-[#faf7f1] p-4" data-testid={`quick-answer-${slug(v.key)}`}>
            <div className="mb-2 flex items-start justify-between gap-3">
              <p className="text-sm font-semibold text-slate-100">{q.question}</p>
              <button type="button" aria-label="Remove question" onClick={() => onChange(value.filter((x) => x.key !== v.key))} className="text-slate-500"><X className="h-4 w-4" /></button>
            </div>
            {q.choices?.length > 0 && (
              <div className="mb-2 flex flex-wrap gap-2">
                {q.choices.map((c) => (
                  <button key={c} type="button" onClick={() => setAnswer(v.key, c)}
                    className={cn("rounded-full border px-3 py-1.5 text-[13px]", v.answer === c ? "border-gold bg-gold/[0.16] text-gold-deep" : "border-[#1a1509]/10 bg-[#ffffff] text-slate-300")}>{c}</button>
                ))}
              </div>
            )}
            <input className={field} value={v.answer || ""} maxLength={maxLength} onChange={(e) => setAnswer(v.key, e.target.value)} placeholder="Your answer" data-testid={`quick-answer-input-${slug(v.key)}`} />
          </div>
        );
      })}
      {value.length < max && remaining.length > 0 && (
        <div className="flex flex-wrap gap-2" data-testid="quick-question-options">
          {remaining.map((q) => (
            <button key={q.key} type="button" onClick={() => onChange([...value, { key: q.key, answer: "" }])} data-testid={`add-quick-${slug(q.key)}`}
              className="inline-flex items-center gap-1 rounded-full border border-dashed border-[#1a1509]/15 px-3 py-1.5 text-[13px] text-slate-300 hover:border-gold/50">
              <Plus className="h-3.5 w-3.5" />{q.question}
            </button>
          ))}
        </div>
      )}
      <p className="text-[12px] text-slate-500">Choose up to {max}. Answers become conversation starters on your profile.</p>
    </div>
  );
};

export const PromptsEditor = ({ prompts = [], value = [], onChange, min = 2, max = 5, maxLength = 200 }) => {
  const used = new Set(value.map((v) => v.key));
  const remaining = prompts.filter((p) => !used.has(p.key));
  return (
    <div className="space-y-3" data-testid="prompts-editor">
      {value.map((v) => {
        const p = prompts.find((x) => x.key === v.key);
        if (!p) return null;
        return (
          <div key={v.key} className="rounded-2xl border border-gold/25 bg-[#ffffff] p-4" data-testid={`prompt-${slug(v.key)}`}>
            <div className="mb-2 flex items-start justify-between gap-3">
              <p className="display text-base text-gold-deep">{p.prompt}</p>
              <button type="button" aria-label="Remove prompt" onClick={() => onChange(value.filter((x) => x.key !== v.key))} className="text-slate-500"><X className="h-4 w-4" /></button>
            </div>
            <textarea className={cn(field, "min-h-[72px]")} maxLength={maxLength} value={v.answer || ""} placeholder="Finish the sentence…"
              onChange={(e) => onChange(value.map((x) => (x.key === v.key ? { ...x, answer: e.target.value } : x)))} data-testid={`prompt-input-${slug(v.key)}`} />
          </div>
        );
      })}
      {value.length < max && (
        <div className="flex flex-wrap gap-2" data-testid="prompt-options">
          {remaining.map((p) => (
            <button key={p.key} type="button" onClick={() => onChange([...value, { key: p.key, answer: "" }])} data-testid={`add-prompt-${slug(p.key)}`}
              className="inline-flex items-center gap-1 rounded-full border border-dashed border-gold/40 px-3 py-1.5 text-[13px] text-gold-deep"><Plus className="h-3.5 w-3.5" />{p.prompt}</button>
          ))}
        </div>
      )}
      <p className="text-[12px] text-slate-500">Answer {min}–{max} prompts. {value.filter((v) => v.answer?.trim()).length < min ? `Add at least ${min} to complete your profile.` : "Nice — these are great conversation starters."}</p>
    </div>
  );
};

/* ---------------------------------- Display ---------------------------------- */

export const PromptCards = ({ prompts = [], testId = "person-prompts" }) => prompts.length > 0 && (
  <div className="grid gap-3 sm:grid-cols-2" data-testid={testId}>
    {prompts.map((p) => (
      <div key={p.key} className="rounded-3xl bg-gradient-to-br from-[#f7f0e0] to-[#ffffff] p-5">
        <Quote className="h-4 w-4 text-gold" />
        <p className="mt-2 text-[12px] font-semibold uppercase tracking-[0.14em] text-gold-deep">{p.prompt}</p>
        <p className="mt-1.5 text-base leading-relaxed text-slate-100">{p.answer}</p>
      </div>
    ))}
  </div>
);

export const QuickAnswerList = ({ items = [], testId = "person-quick-answers" }) => items.length > 0 && (
  <dl className="grid gap-2 sm:grid-cols-2" data-testid={testId}>
    {items.map((a) => (
      <div key={a.key} className="rounded-2xl bg-[#faf7f1] px-4 py-3">
        <dt className="text-[12px] text-slate-500">{a.question}</dt>
        <dd className="text-sm font-semibold text-slate-100">{a.answer}</dd>
      </div>
    ))}
  </dl>
);

/** "N things you have in common" — descriptive, never a compatibility claim. */
export const InCommon = ({ items = [], className, testId = "in-common" }) => items.length > 0 && (
  <div className={cn("rounded-3xl border border-gold/25 bg-[#ffffff] p-5", className)} data-testid={testId}>
    <p className="flex items-center gap-2 text-sm font-semibold text-slate-100"><Sparkles className="h-4 w-4 text-gold" />{items.length} thing{items.length > 1 ? "s" : ""} you have in common</p>
    <div className="mt-3 flex flex-wrap gap-2">
      {items.map((x) => <span key={x.label} className="rounded-full bg-gold/[0.12] px-3 py-1.5 text-[13px] font-medium text-gold-deep">{x.label}</span>)}
    </div>
    <p className="mt-3 text-[11px] text-slate-500">Based on what you've both shared — not a prediction.</p>
  </div>
);

/** Today's question — optional, light, answerable in one tap. */
export const DailyQuestionCard = ({ question, onAnswered, className, testId = "daily-question" }) => {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [state, setState] = useState(question);
  const [show, setShow] = useState(question?.show_on_profile ?? true);
  if (!state) return null;
  const submit = async (answer) => {
    if (!answer?.trim()) return;
    setBusy(true);
    try {
      const { data } = await api.post("/discover/daily/answer", { answer, show_on_profile: show });
      setState(data); onAnswered?.(data); toast.success("Answer saved.");
    } catch (err) { toast.error(apiMessage(err)); } finally { setBusy(false); }
  };
  const total = (state.distribution || []).reduce((s, d) => s + d.count, 0);
  return (
    <section data-testid={testId} className={cn("rounded-3xl border border-[#1a1509]/[0.07] bg-[#ffffff] p-5", className)}>
      <p className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-gold-deep"><MessageCircleQuestion className="h-4 w-4" /> Today's question</p>
      <h3 className="display mt-2 text-xl text-slate-100">{state.question}</h3>
      {state.my_answer ? (
        <div className="mt-3 space-y-2" data-testid={`${testId}-answered`}>
          <p className="text-sm text-slate-300">You said <span className="font-semibold text-gold-deep">{state.my_answer}</span>.</p>
          {(state.distribution || []).slice(0, 4).map((d) => (
            <div key={d.answer} className="text-[12px] text-slate-400">
              <div className="flex justify-between"><span>{d.answer}</span><span>{Math.round((d.count / (total || 1)) * 100)}%</span></div>
              <div className="mt-1 h-1.5 rounded-full bg-[#f4efe5]"><div className="h-1.5 rounded-full bg-gold" style={{ width: `${(d.count / (total || 1)) * 100}%` }} /></div>
            </div>
          ))}
          <p className="text-[11px] text-slate-500">{state.answers_today} answer{state.answers_today === 1 ? "" : "s"} today · new question tomorrow</p>
        </div>
      ) : (
        <div className="mt-3 space-y-3">
          <div className="flex flex-wrap gap-2">
            {state.choices.map((c) => (
              <button key={c} type="button" disabled={busy} onClick={() => submit(c)} data-testid={`${testId}-choice-${slug(c)}`}
                className="rounded-full border border-[#1a1509]/10 bg-[#faf7f1] px-4 py-2 text-sm text-slate-200 transition hover:border-gold/50 active:scale-95">{c}</button>
            ))}
          </div>
          <div className="flex gap-2">
            <input value={text} onChange={(e) => setText(e.target.value)} maxLength={80} placeholder="Or your own answer" className={cn(field, "py-2.5")} data-testid={`${testId}-input`} />
            <button type="button" disabled={busy || !text.trim()} onClick={() => submit(text)} className="rounded-full bg-gold px-4 text-sm font-semibold text-obsidian disabled:opacity-50" data-testid={`${testId}-submit`}>Answer</button>
          </div>
          <label className="flex items-center gap-2 text-[12px] text-slate-500"><input type="checkbox" className="accent-[#c8a24a]" checked={show} onChange={(e) => setShow(e.target.checked)} /> Show my answer on my profile this week</label>
        </div>
      )}
    </section>
  );
};

/** Horizontal, swipe-friendly row on mobile; grid on desktop. */
export const Rail = ({ children, className, testId }) => (
  <div data-testid={testId} className={cn("-mx-4 flex snap-x snap-mandatory gap-4 overflow-x-auto px-4 pb-2 no-scrollbar sm:mx-0 sm:grid sm:grid-cols-2 sm:overflow-visible sm:px-0 lg:grid-cols-3 xl:grid-cols-4", className)}>
    {children}
  </div>
);
export const RailItem = ({ children }) => <div className="w-[78%] shrink-0 snap-start sm:w-auto">{children}</div>;

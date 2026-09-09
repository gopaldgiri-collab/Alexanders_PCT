import React, { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Panel, PanelHeading } from "@/components/alexander/Panel";
import { EmptyState, ErrorState, InlineLoader } from "@/components/alexander/States";
import {
  AchievementCard, ChallengeCard, GoldButton, LeaderboardCard, QuietButton, SectionHeading,
  SkillProgress, StatTile,
} from "@/components/alexander/WorkCards";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, apiMessage } from "@/lib/api";
import { formatAlexCompact } from "@/lib/format";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

const TABS = [
  { id: "skills", label: "Skills" },
  { id: "learning", label: "Learning" },
  { id: "challenges", label: "Challenges" },
  { id: "standing", label: "Standing" },
];

export default function Skills() {
  const [params, setParams] = useSearchParams();
  const tab = TABS.some((t) => t.id === params.get("tab")) ? params.get("tab") : "skills";

  const [career, setCareer] = useState(null);
  const [learning, setLearning] = useState([]);
  const [challenges, setChallenges] = useState([]);
  const [boards, setBoards] = useState(null);
  const [title, setTitle] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");

  const setTab = (next) => {
    const updated = new URLSearchParams(params);
    updated.set("tab", next);
    setParams(updated, { replace: true });
  };

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/career/me");
      setCareer(data);
      setTitle(data.title || "");
      const [learningRes, challengeRes, boardRes] = await Promise.allSettled([
        api.get("/learning"), api.get("/challenges"), api.get("/career/leaderboards"),
      ]);
      if (learningRes.status === "fulfilled") setLearning(learningRes.value.data.items || []);
      if (challengeRes.status === "fulfilled") setChallenges(challengeRes.value.data.items || []);
      if (boardRes.status === "fulfilled") setBoards(boardRes.value.data);
    } catch (err) {
      setError(apiMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const saveTitle = async (event) => {
    event.preventDefault();
    setBusy("title");
    try {
      await api.put("/career/me", { title });
      toast.success("Career title updated.");
      await load();
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy("");
    }
  };

  const learn = async (activity) => {
    setBusy(activity.code);
    try {
      const { data } = await api.post(`/learning/${activity.code}/complete`);
      toast.success(`+${data.activity.xp} XP in ${data.activity.title}.`);
      await load();
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy("");
    }
  };

  const claim = async (challenge) => {
    setBusy(challenge.challenge_code);
    try {
      const { data } = await api.post(`/challenges/${challenge.challenge_code}/claim`);
      toast.success(`Claimed +${data.xp} XP and ${formatAlexCompact(data.alex)} ALEX.`);
      await load();
    } catch (err) {
      toast.error(apiMessage(err));
    } finally {
      setBusy("");
    }
  };

  if (loading) return <InlineLoader label="Reading your career record…" />;
  if (error || !career) return <ErrorState message={error} onRetry={load} testId="skills-error" />;

  return (
    <div data-testid="skills-page" className="space-y-8">
      <section>
        <p className="eyebrow mb-3">Your career</p>
        <h1 className="display text-3xl text-slate-100 sm:text-4xl">
          {career.title || "Skills &amp; progression"}
        </h1>
        <p className="mt-3 max-w-2xl text-sm leading-relaxed text-slate-500">
          Experience, levels and reputation are earned through real work inside Alexander. Nothing
          here can be set by hand.
        </p>
      </section>

      <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatTile label="Career level" accent value={career.career_level} />
        <StatTile label="Experience" value={`${(career.total_xp || 0).toLocaleString()} XP`} />
        <StatTile label="Completed work" value={career.work_completed} />
        <StatTile label="Reputation"
          value={career.reputation?.rating ? `${career.reputation.rating} / 5` : "—"}
          hint={`${career.reputation?.reviews || 0} reviews`} />
      </section>

      <nav aria-label="Career sections" className="flex flex-wrap gap-2">
        {TABS.map((item) => (
          <button key={item.id} type="button" onClick={() => setTab(item.id)}
            data-testid={`skills-tab-${item.id}`} aria-pressed={tab === item.id}
            className={cn(
              "mono rounded-full border px-4 py-2 text-[10px] font-semibold uppercase tracking-[0.18em] transition-colors",
              tab === item.id ? "border-gold/60 bg-gold/[0.1] text-gold-deep"
                : "border-white/10 text-slate-500 hover:border-gold/30 hover:text-slate-300"
            )}>
            {item.label}
          </button>
        ))}
      </nav>

      {tab === "skills" && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <Panel className="rounded-2xl lg:col-span-2" testId="skills-list-card">
            <PanelHeading eyebrow="Progression" title="Your skills" />
            {career.skills?.length ? (
              <div className="space-y-5" data-testid="skills-list">
                {career.skills.map((skill) => (
                  <SkillProgress key={skill.skill_code} skill={skill} />
                ))}
              </div>
            ) : (
              <EmptyState title="No skills yet."
                message="Complete a learning activity or approved work to earn your first XP."
                testId="skills-empty" />
            )}
          </Panel>

          <Panel className="rounded-2xl" testId="career-title-card">
            <PanelHeading eyebrow="Identity" title="Professional title" />
            <form onSubmit={saveTitle} className="space-y-3">
              <Label htmlFor="career-title" className="eyebrow">Title</Label>
              <Input id="career-title" value={title} maxLength={career.title_max_length || 48}
                data-testid="career-title-input" placeholder="Digital Architect"
                onChange={(event) => setTitle(event.target.value)} className="h-11" />
              <GoldButton type="submit" disabled={busy === "title"} data-testid="career-title-save">
                {busy === "title" ? "Saving…" : "Save title"}
              </GoldButton>
            </form>
            <div className="gold-rule my-6" />
            <p className="eyebrow mb-3">Achievements</p>
            <div className="space-y-2">
              {(career.achievements || []).slice(0, 4).map((achievement) => (
                <AchievementCard key={achievement.achievement_code} achievement={achievement} />
              ))}
            </div>
          </Panel>
        </div>
      )}

      {tab === "learning" && (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-3"
          data-testid="learning-grid">
          {learning.map((activity) => (
            <Panel key={activity.code} className="rounded-2xl" testId={`learning-${activity.code}`}>
              <p className="eyebrow mb-2">{activity.label}</p>
              <h3 className="display text-base text-slate-100">{activity.title}</h3>
              <p className="mt-2 text-xs leading-relaxed text-slate-500">{activity.summary}</p>
              <p className="mono mt-4 text-[10px] uppercase tracking-[0.16em] text-gold-light">
                +{activity.xp} XP
              </p>
              <div className="mt-4">
                {activity.completed ? (
                  <span className="mono text-[10px] uppercase tracking-[0.16em] text-slate-500">
                    Completed
                  </span>
                ) : (
                  <GoldButton disabled={busy === activity.code} onClick={() => learn(activity)}
                    data-testid={`learning-complete-${activity.code}`}>
                    {busy === activity.code ? "Working…" : "Complete"}
                  </GoldButton>
                )}
              </div>
            </Panel>
          ))}
          {!learning.length && (
            <EmptyState title="No learning activities available." testId="learning-empty" />
          )}
        </div>
      )}

      {tab === "challenges" && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3"
          data-testid="challenges-grid">
          {challenges.map((challenge) => (
            <ChallengeCard key={challenge.challenge_code} challenge={challenge}
              onClaim={claim} busy={busy === challenge.challenge_code} />
          ))}
          {!challenges.length && (
            <EmptyState title="No challenges right now." testId="challenges-empty" />
          )}
        </div>
      )}

      {tab === "standing" && (
        <div className="space-y-6">
          {boards?.enabled ? (
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2 xl:grid-cols-4">
              <LeaderboardCard title="Top experience" entries={boards.boards.top_experience}
                suffix=" XP" />
              <LeaderboardCard title="Top reputation" entries={boards.boards.top_reputation} />
              <LeaderboardCard title="Top creators" entries={boards.boards.top_creators} />
              <LeaderboardCard title="Top earners" entries={boards.boards.top_earners}
                suffix=" ALEX" />
            </div>
          ) : (
            <EmptyState title="Rankings are disabled."
              message="Alexander is a digital life, not only a wealth competition."
              testId="standing-disabled" />
          )}
          <Panel className="rounded-2xl" testId="career-privacy-card">
            <SectionHeading eyebrow="Privacy" title="What other citizens see"
              action={<QuietButton onClick={load}>Refresh</QuietButton>} />
            <ul className="space-y-2 text-xs text-slate-500">
              <li>Career title and level: {career.privacy?.show_career ? "Public" : "Private"}</li>
              <li>Skills: {career.privacy?.show_skills ? "Public" : "Private"}</li>
              <li>Work history: {career.privacy?.show_work_history ? "Public" : "Private"}</li>
              <li>Earnings: {career.privacy?.show_earnings ? "Public" : "Private by default"}</li>
              <li>Leaderboards: {career.privacy?.show_on_leaderboard ? "Included" : "Hidden"}</li>
            </ul>
            <p className="mt-4 text-[10px] text-slate-600">{career.disclaimer}</p>
          </Panel>
        </div>
      )}
    </div>
  );
}

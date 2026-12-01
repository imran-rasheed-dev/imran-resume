import Image from "next/image";
import Nav from "@/components/Nav";
import ScrollEngine from "@/components/ScrollEngine";
import Tour from "@/components/tour/Tour";
import { EDUCATION, EXPERIENCE, PROFILE, PROJECTS, SKILLS, STATS, type Project } from "@/lib/data";
import { STATIONS } from "@/lib/tour";

/* ───────────── shared bits ───────────── */

function Kicker({ n, children, color }: { n: string; children: React.ReactNode; color?: string }) {
  return (
    <p className="flex items-center gap-3 font-mono text-[10px] uppercase tracking-[0.22em] text-bone-faint">
      <span className="text-ember">{n}</span>
      <span className="h-px w-6 bg-line" />
      <span style={color ? { color } : undefined}>{children}</span>
    </p>
  );
}

function Panel({ children, wide = false }: { children: React.ReactNode; wide?: boolean }) {
  return (
    <div className={`tour-panel ${wide ? "tour-panel-wide" : ""}`}>
      <span aria-hidden className="tour-panel-pin" />
      <div className="tour-panel-body">{children}</div>
    </div>
  );
}

const pill =
  "inline-flex items-center gap-2 rounded-full border border-line bg-ink/40 px-3.5 py-2 text-[13px] font-medium text-bone transition-colors hover:border-bone/40";

/* ───────────── cards ───────────── */

function HeroCard() {
  return (
    <div className="tour-hero">
      <div className="inline-flex items-center gap-2.5 rounded-full border border-white/10 bg-ink/50 py-1.5 pl-2.5 pr-4 text-xs text-bone-dim backdrop-blur">
        <span className="pulse-dot h-2 w-2 rounded-full bg-green-400" />
        Open to new opportunities · {PROFILE.location}
      </div>
      <h1 className="mt-5 font-display text-[clamp(3.2rem,11vw,7.5rem)] font-bold leading-[0.9] tracking-[-0.04em]">
        Imran
        <br />
        Rasheed<span className="text-ember">.</span>
      </h1>
      <p className="mt-4 flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <span className="font-serif text-2xl italic text-ember-soft sm:text-3xl">Full Stack Developer</span>
        <span className="font-mono text-[11px] uppercase tracking-[0.2em] text-bone-faint">5+ yrs · Next.js · React · Node.js</span>
      </p>
      <p className="mt-4 max-w-md text-[15px] leading-relaxed text-bone-dim sm:text-base">
        I build fast, accessible web products end to end, from <span className="text-bone">pixel-perfect interfaces</span> to the{" "}
        <span className="text-bone">APIs behind them</span>. Scroll to fly through my work.
      </p>
      <div className="mt-6 flex flex-wrap items-center gap-2.5">
        <a href="#work" className="inline-flex items-center gap-2 rounded-full bg-ember px-5 py-3 text-sm font-semibold text-ink shadow-[0_10px_40px_-10px_rgba(255,106,61,0.7)]">
          View my work <span aria-hidden>↓</span>
        </a>
        <a href={PROFILE.resume} target="_blank" rel="noopener noreferrer" className={pill}>
          Download résumé <span aria-hidden>↗</span>
        </a>
      </div>
      <div className="tour-scroll-cue mt-8 hidden items-center gap-3 font-mono text-[10px] uppercase tracking-[0.25em] text-bone-faint sm:flex">
        <span className="scroll-cue relative h-9 w-px overflow-hidden bg-line" />
        Scroll to fly
      </div>
    </div>
  );
}

function AboutCard() {
  return (
    <Panel>
      <Kicker n="01">About</Kicker>
      <h2 className="tour-title">
        Frontend roots, <span className="font-serif font-normal italic text-ember-soft">full stack today.</span>
      </h2>
      <p className="tour-text">
        I&apos;m a Full Stack Developer with <span className="text-bone">5+ years</span> of experience. I started as a{" "}
        <span className="text-bone">Frontend Developer</span> at Quadtech Technologies, turning Figma and Adobe XD designs into
        responsive React interfaces.
      </p>
      <p className="tour-text">
        Since 2022 I&apos;ve worked full stack at <span className="text-bone">Hashone Digital</span> with{" "}
        <span className="text-bone">Next.js, React and Node.js</span>: the UI, the APIs, the database, payments and real-time
        features. I also ship complete projects through <span className="text-bone">AI engineering with Claude</span>.
      </p>
      <dl className="mt-5 grid grid-cols-3 gap-3 border-t border-line pt-4">
        {STATS.map((s) => (
          <div key={s.v}>
            <dt className="font-display text-3xl font-bold text-bone">{s.k}</dt>
            <dd className="mt-1 text-[11px] leading-snug text-bone-faint">{s.v}</dd>
          </div>
        ))}
      </dl>
    </Panel>
  );
}

function ExperienceCard() {
  return (
    <Panel>
      <Kicker n="02">Experience</Kicker>
      <h2 className="tour-title">Where I&apos;ve worked</h2>
      <ol className="mt-4 space-y-4">
        {EXPERIENCE.map((job) => (
          <li key={job.company} className="relative border-l border-line pl-4">
            <span className={`absolute -left-[5px] top-1.5 h-2.5 w-2.5 rounded-full ${job.current ? "bg-ember" : "border border-bone-faint bg-ink"}`} />
            <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-bone-faint">
              {job.period}
              {job.place ? ` · ${job.place}` : ""}
            </p>
            <h3 className="mt-1 text-[15px] font-semibold text-bone">
              {job.role} <span className="text-ember-soft">· {job.company}</span>
            </h3>
            <ul className="mt-1.5 space-y-1">
              {job.points.slice(0, job.current ? 4 : 2).map((pt) => (
                <li key={pt} className="text-[12.5px] leading-snug text-bone-dim">
                  {pt}
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ol>
      <div className="mt-4 border-t border-line pt-3">
        <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-bone-faint">Education</p>
        <ul className="mt-2 space-y-1.5">
          {EDUCATION.map((ed) => (
            <li key={ed.degree} className="flex items-baseline justify-between gap-3 text-[12.5px]">
              <span className="text-bone">
                {ed.degree} <span className="text-bone-faint">· {ed.institute}</span>
              </span>
              <span className="shrink-0 font-mono text-[11px] text-bone-faint">{ed.period}</span>
            </li>
          ))}
        </ul>
      </div>
    </Panel>
  );
}

function ProjectCard({ p, n }: { p: Project; n: number }) {
  return (
    <Panel>
      <Kicker n={String(n).padStart(2, "0")} color={p.accent}>
        {p.category}
      </Kicker>
      <h2 className="tour-title">{p.name}</h2>
      <p className="tour-text">{p.summary}</p>
      <ul className="tour-highlights mt-3 space-y-1.5">
        {p.highlights.slice(0, 3).map((h) => (
          <li key={h} className="flex gap-2.5 text-[12.5px] leading-snug text-bone-dim">
            <span className="mt-[0.4rem] h-1 w-2.5 shrink-0 rounded-full" style={{ background: p.accent }} />
            {h}
          </li>
        ))}
      </ul>
      {p.shot && (
        <div className="tour-shot mt-4 overflow-hidden rounded-lg border border-white/10">
          <div className="relative aspect-[16/7]">
            <Image src={p.shot.desktop} alt={`${p.name} screenshot`} fill sizes="440px" className={`object-cover ${p.focus ?? "object-top"}`} />
          </div>
        </div>
      )}
      <dl className="mt-4 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 border-t border-line pt-3 text-[12px]">
        <dt className="font-mono text-[10px] uppercase tracking-[0.18em] text-bone-faint">{p.platform ? "Runs on" : "Role"}</dt>
        <dd className="text-bone">{p.platform ?? p.role}</dd>
        <dt className="font-mono text-[10px] uppercase tracking-[0.18em] text-bone-faint">Built with</dt>
        <dd className="text-bone">{p.stack.join(" · ")}</dd>
      </dl>
      {p.url && (
        <a href={p.url} target="_blank" rel="noopener noreferrer" className={`${pill} mt-4 max-w-full self-start`}>
          <span className="min-w-0 truncate">Visit {p.domain}</span>
          <span aria-hidden>↗</span>
        </a>
      )}
    </Panel>
  );
}

function SkillsCard() {
  return (
    <Panel wide>
      <Kicker n="12">Toolkit</Kicker>
      <h2 className="tour-title">
        Full stack, <span className="font-serif font-normal italic text-ember-soft">end to end.</span>
      </h2>
      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        {SKILLS.map((s) => (
          <div key={s.group}>
            <h3 className="text-[13px] font-semibold text-bone">{s.group}</h3>
            <ul className="mt-1.5 flex flex-wrap gap-1.5">
              {s.items.map((item) => (
                <li key={item} className="rounded-full border border-line bg-ink/50 px-2.5 py-1 text-[11px] text-bone-dim">
                  {item}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </Panel>
  );
}

function ContactCard() {
  return (
    <Panel>
      <Kicker n="13">Contact</Kicker>
      <h2 className="tour-title">
        Let&apos;s build something <span className="font-serif font-normal italic text-ember">people love using.</span>
      </h2>
      <p className="tour-text">Hiring for a full stack role, or have a product to ship? I&apos;ll reply within a day.</p>
      <a
        href={`mailto:${PROFILE.email}`}
        className="group mt-5 inline-flex max-w-full items-center gap-3 self-start rounded-[1.4rem] bg-bone px-5 py-3.5 text-sm font-semibold text-ink sm:rounded-full"
      >
        <span className="min-w-0 sm:truncate">
          {PROFILE.email.split("@")[0]}@<wbr />
          {PROFILE.email.split("@")[1]}
        </span>
        <span aria-hidden className="transition-transform group-hover:translate-x-1">
          →
        </span>
      </a>
      <div className="mt-4 grid gap-2 sm:grid-cols-3">
        {[
          { label: "WhatsApp", value: PROFILE.phone, href: PROFILE.whatsapp },
          { label: "LinkedIn", value: "in/imran-rasheed", href: PROFILE.linkedin },
          { label: "Résumé", value: "Download PDF", href: PROFILE.resume },
        ].map((c) => (
          <a key={c.label} href={c.href} target="_blank" rel="noopener noreferrer" className="rounded-xl border border-line bg-ink/40 px-3.5 py-3 transition-colors hover:border-bone/30">
            <span className="block font-mono text-[9px] uppercase tracking-[0.2em] text-bone-faint">{c.label}</span>
            <span className="mt-1 block text-[13px] text-bone">{c.value}</span>
          </a>
        ))}
      </div>
    </Panel>
  );
}

/* ───────────── page ───────────── */

export default function Home() {
  const bySlug = new Map(PROJECTS.map((p) => [p.slug, p]));
  const cards = STATIONS.map((s) => {
    switch (s.id) {
      case "hero":
        return <HeroCard key={s.id} />;
      case "about":
        return <AboutCard key={s.id} />;
      case "experience":
        return <ExperienceCard key={s.id} />;
      case "skills":
        return <SkillsCard key={s.id} />;
      case "contact":
        return <ContactCard key={s.id} />;
      default: {
        const p = bySlug.get(s.project);
        const n = PROJECTS.findIndex((x) => x.slug === s.project) + 3;
        return p ? <ProjectCard key={s.id} p={p} n={n} /> : null;
      }
    }
  });
  return (
    <div className="relative min-h-screen bg-ink">
      <ScrollEngine />
      <Nav />
      <main>
        <Tour>{cards}</Tour>
      </main>
      <footer className="relative z-10 mx-auto max-w-7xl px-5 pb-8 pt-6 sm:px-8">
        <div className="flex flex-col items-center justify-between gap-4 border-t border-line pt-6 text-xs text-bone-faint sm:flex-row">
          <span>© {new Date().getFullYear()} Imran Rasheed · Full Stack Developer</span>
          <a href="#top" className="-my-3 inline-block py-3 transition-colors hover:text-bone">
            Back to top ↑
          </a>
        </div>
      </footer>
    </div>
  );
}

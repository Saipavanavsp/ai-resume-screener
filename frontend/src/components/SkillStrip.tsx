import type { SkillBreakdown } from "../types";

/** Required skills, marked the way a recruiter marks a printed resume. */
export default function SkillStrip({ skills, compact = false }: { skills: SkillBreakdown; compact?: boolean }) {
  const items = [
    ...skills.matched.map((s) => ({ s, kind: "matched" as const, label: "has it" })),
    ...skills.partial.map((s) => ({ s, kind: "partial" as const, label: "related experience" })),
    ...skills.missing.map((s) => ({ s, kind: "missing" as const, label: "missing" })),
  ];
  return (
    <ul className={`skills ${compact ? "skills-compact" : ""}`}>
      {items.map(({ s, kind, label }) => (
        <li key={s} className={`skill skill-${kind}`} title={`${s}: ${label}`}>
          <span className="sr-only">{label}: </span>
          {s}
        </li>
      ))}
    </ul>
  );
}

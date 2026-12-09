import type { Skill } from "../../profile";

export function Skills({
  skills,
  change,
}: {
  skills: Skill[];
  change: (skills: Skill[]) => void;
}) {
  function edit(index: number, patch: Partial<Skill>) {
    change(
      skills.map((skill, i) => (i === index ? { ...skill, ...patch } : skill)),
    );
  }
  return (
    <fieldset>
      <legend>Skills</legend>
      {skills.map((skill, i) => (
        <div key={i} className="my-1 flex flex-wrap items-center gap-1">
          <input
            required
            maxLength={100}
            aria-label="Skill name"
            placeholder="Skill"
            value={skill.name}
            onChange={(e) => edit(i, { name: e.target.value })}
          />
          <select
            aria-label="Skill proficiency"
            value={skill.proficiency}
            onChange={(e) => edit(i, { proficiency: e.target.value })}
          >
            {["beginner", "intermediate", "advanced"].map((level) => (
              <option key={level}>{level}</option>
            ))}
          </select>
          <label>
            <input
              type="checkbox"
              checked={skill.must_have}
              onChange={(e) => edit(i, { must_have: e.target.checked })}
            />{" "}
            Must-have
          </label>
          <button
            type="button"
            onClick={() => change(skills.filter((_, j) => j !== i))}
          >
            Remove skill
          </button>
        </div>
      ))}
      <button
        type="button"
        onClick={() =>
          change([
            ...skills,
            { name: "", proficiency: "intermediate", must_have: false },
          ])
        }
      >
        Add skill
      </button>
    </fieldset>
  );
}

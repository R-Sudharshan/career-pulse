export type Skill = { name: string; proficiency: string; must_have: boolean };
export type Profile = {
  roles: string[];
  locations: string[];
  certifications: string[];
  skills: Skill[];
  relocation: boolean;
  years: number | null;
  salary_min: number | null;
  salary_preferred: number | null;
  currency: string;
  weights: Record<string, number>;
  constraints: Record<string, boolean>;
};
export type ResumeFields = {
  roles: string[];
  skills: Skill[];
  locations: string[];
  certifications: string[];
  years: number | null;
};

function mergeNames(existing: string[], incoming: string[]): string[] {
  const seen = new Set(existing.map((name) => name.toLocaleLowerCase()));
  const added = incoming.filter((name) => {
    const key = name.toLocaleLowerCase();
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
  return [...existing, ...added];
}

export function mergeResume(profile: Profile, fields: ResumeFields): Profile {
  const skills = [...profile.skills];
  for (const skill of fields.skills) {
    if (
      !skills.some(
        (existing) =>
          existing.name.toLocaleLowerCase() === skill.name.toLocaleLowerCase(),
      )
    )
      skills.push(skill);
  }
  return {
    ...profile,
    roles: mergeNames(profile.roles, fields.roles),
    locations: mergeNames(profile.locations, fields.locations),
    certifications: mergeNames(profile.certifications, fields.certifications),
    skills,
    years: fields.years ?? profile.years,
  };
}

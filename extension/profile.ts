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

import type { SkillStat } from "@/types";

/**
 * Skill frequency rankings — drawn from common patterns in Algerian
 * IT job listings (Emploitic, LinkedIn, Telegram, Ouedkniss, etc.).
 * Replace with real EDA output by swapping skillsService.list().
 */
export const skillsMock: SkillStat[] = [
  { skill: "JavaScript", count: 412, growth: 0.18, group: "Languages" },
  { skill: "React", count: 358, growth: 0.27, group: "Web" },
  { skill: "Python", count: 341, growth: 0.32, group: "Languages" },
  { skill: "Java", count: 298, growth: 0.05, group: "Languages" },
  { skill: "SQL", count: 285, growth: 0.08, group: "Data" },
  { skill: "Node.js", count: 244, growth: 0.21, group: "Web" },
  { skill: "Docker", count: 232, growth: 0.34, group: "Cloud" },
  { skill: "TypeScript", count: 221, growth: 0.42, group: "Languages" },
  { skill: "Angular", count: 198, growth: -0.06, group: "Web" },
  { skill: "PHP", count: 187, growth: -0.12, group: "Languages" },
  { skill: "Laravel", count: 172, growth: -0.04, group: "Web" },
  { skill: "AWS", count: 168, growth: 0.39, group: "Cloud" },
  { skill: "Kubernetes", count: 144, growth: 0.45, group: "Cloud" },
  { skill: "Spring Boot", count: 139, growth: 0.11, group: "Web" },
  { skill: "MongoDB", count: 132, growth: 0.15, group: "Data" },
  { skill: "PostgreSQL", count: 126, growth: 0.19, group: "Data" },
  { skill: "Flutter", count: 121, growth: 0.36, group: "Mobile" },
  { skill: "Vue.js", count: 109, growth: 0.14, group: "Web" },
  { skill: "Git", count: 405, growth: 0.06, group: "Tools" },
  { skill: "Azure", count: 98, growth: 0.28, group: "Cloud" },
  { skill: "GCP", count: 71, growth: 0.31, group: "Cloud" },
  { skill: "TensorFlow", count: 86, growth: 0.41, group: "AI" },
  { skill: "PyTorch", count: 74, growth: 0.48, group: "AI" },
  { skill: "Pandas", count: 132, growth: 0.22, group: "AI" },
  { skill: "Scikit-learn", count: 91, growth: 0.18, group: "AI" },
  { skill: "Power BI", count: 88, growth: 0.24, group: "Data" },
  { skill: "Tableau", count: 64, growth: 0.16, group: "Data" },
  { skill: "Redis", count: 79, growth: 0.21, group: "Data" },
  { skill: ".NET", count: 152, growth: 0.03, group: "Languages" },
  { skill: "C#", count: 148, growth: 0.04, group: "Languages" },
  { skill: "Swift", count: 42, growth: 0.07, group: "Mobile" },
  { skill: "Kotlin", count: 65, growth: 0.22, group: "Mobile" },
  { skill: "React Native", count: 97, growth: 0.29, group: "Mobile" },
  { skill: "Penetration Testing", count: 38, growth: 0.33, group: "Security" },
  { skill: "Cisco", count: 67, growth: 0.01, group: "Security" },
  { skill: "Linux", count: 211, growth: 0.09, group: "Tools" },
  { skill: "Jira", count: 142, growth: 0.07, group: "Tools" },
  { skill: "Figma", count: 104, growth: 0.32, group: "Tools" },
  { skill: "GraphQL", count: 67, growth: 0.38, group: "Web" },
  { skill: "Next.js", count: 119, growth: 0.51, group: "Web" },
];

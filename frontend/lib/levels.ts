export const levels = [
  ["beginner", "مبتدی"],
  ["elementary", "مقدماتی"],
  ["intermediate", "متوسط"],
  ["advanced", "پیشرفته"],
  ["expert", "حرفه‌ای"],
] as const;
export const filters = [...levels, ["teacher", "مدرس"]] as const;
export function skillLabel(value: unknown) {
  if (value === "teacher") return "مدرس";
  const index = levels.findIndex(([key]) => key === value);
  return index < 0 ? "سطح نامشخص" : levels[index][1] + " · " + "★".repeat(index + 1);
}

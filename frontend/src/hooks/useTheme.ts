import { useThemeStore } from "@/store/themeStore";

export const useTheme = () => {
  const { theme, toggle, setTheme } = useThemeStore();
  return { theme, isDark: theme === "dark", toggle, setTheme } as const;
};

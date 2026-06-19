import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import { useThemeStore } from "@/store/themeStore";
import "./index.css";

const storedTheme = useThemeStore.getState().theme;
document.documentElement.classList.toggle("dark", storedTheme === "dark");

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);

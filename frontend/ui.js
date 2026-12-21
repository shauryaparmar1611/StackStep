import { animate, hover } from "framer-motion/dom";
import {
  createIcons, ArrowRight, ChevronDown, CodeXml, Layers, Lightbulb,
  ListEnd, Moon, RotateCcw, SlidersHorizontal, Sparkles, Sun, Trophy,
} from "lucide";

createIcons({
  icons: { ArrowRight, ChevronDown, CodeXml, Layers, Lightbulb, ListEnd,
           Moon, RotateCcw, SlidersHorizontal, Sparkles, Sun, Trophy },
  attrs: { "aria-hidden": "true", "stroke-width": 1.9 },
});

const root = document.documentElement;
const toggle = document.querySelector("#theme");
function updateLabel() {
  const next = root.dataset.theme === "light" ? "dark" : "light";
  toggle.title = "Switch to " + next + " mode";
  toggle.setAttribute("aria-label", toggle.title);
}
updateLabel();
toggle.addEventListener("click", () => {
  root.dataset.theme = root.dataset.theme === "light" ? "dark" : "light";
  updateLabel();
  try {
    localStorage.setItem("stackstep.theme", root.dataset.theme);
  } catch {
    // The current page can still switch themes if storage is blocked.
  }
});

const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const spring = { type: "spring", stiffness: 300, damping: 20 };
hover(".glass, .result", element => {
  if (reduced.matches) return;
  animate(element, { y: -4 }, spring);
  return () => animate(element, { y: 0 }, spring);
});

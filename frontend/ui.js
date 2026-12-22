import { animate, hover } from "framer-motion/dom";
import "./report.js";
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

const replay = document.querySelector("[data-replay]");
if (replay) {
  const compare = document.querySelector("[data-compare]");
  const panels = document.querySelector(".comparisons");
  const views = panels.querySelectorAll(".operand-view");
  async function play(both) {
    replay.disabled = compare.disabled = true;
    panels.hidden = false;
    views[1].hidden = !both;
    compare.setAttribute("aria-expanded", String(both));
    try {
      await Promise.all(Array.from(views).filter(view => !view.hidden).map(async view => {
        const tiles = Array.from(view.querySelectorAll("[data-pop]")).reverse();
        for (const tile of tiles) {
          tile.style.transform = "none";
          tile.style.visibility = "visible";
        }
        for (const slot of view.querySelectorAll("[data-slot]")) slot.textContent = "";
        for (const tile of tiles) {
          const slot = view.querySelector('[data-slot="' + tile.dataset.pop + '"]');
          const a = tile.getBoundingClientRect(), b = slot.getBoundingClientRect();
          if (!reduced.matches) {
            await animate(tile, { x: [0, b.left - a.left + (b.width - a.width) / 2],
                                  y: [0, b.top - a.top + (b.height - a.height) / 2] },
                          { duration: 0.72, ease: "easeInOut" });
          }
          slot.textContent = tile.textContent;
          tile.style.visibility = "hidden";
          tile.style.transform = "none";
        }
      }));
    } finally {
      replay.disabled = compare.disabled = false;
    }
  }
  replay.onclick = () => play(false);
  compare.onclick = () => play(true);
}

const badge = document.querySelector(".ai-status");
if (badge && document.querySelector("#model-config").dataset.enabled === "yes") {
  badge.textContent = "Checking local AI…";
  async function updateStatus() {
    if (document.hidden) return;
    let ready = false;
    try {
      const response = await fetch("/model-status", {cache: "no-store"});
      ready = (await response.json()).ready;
    } catch {
      // A missing server still leaves the preset bank available.
    }
    badge.textContent = ready ? "Local AI ready" : "Preset hints";
    badge.classList.toggle("ready", ready);
  }
  updateStatus();
  setInterval(updateStatus, 15000);
  document.addEventListener("visibilitychange", updateStatus);
}

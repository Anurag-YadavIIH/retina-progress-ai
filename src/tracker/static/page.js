"use strict";
document.querySelectorAll("[data-confirm]").forEach((form) =>
  form.addEventListener("submit", (event) => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  }));

const outlines = document.getElementById("outlines");
if (outlines) {
  const apply = () => document.body.classList.toggle("no-outlines", !outlines.checked);
  outlines.addEventListener("change", apply);
  apply();
}

const print = document.getElementById("print");
if (print) print.addEventListener("click", () => window.print());

// Reload when a photo is done, but never while someone is filling in the form.
const wait = document.querySelector("[data-wait]");
if (wait) {
  let before = null;
  const check = async () => {
    try {
      const { waiting } = await (await fetch(wait.dataset.wait)).json();
      if (before !== null && waiting < before || waiting === 0) {
        const typed = [...document.querySelectorAll("input[type=file], input[type=date]")]
          .some((input) => input.value);
        if (!typed) { location.reload(); return; }
        wait.textContent = "A photo is measured. Add your visit or reload the page to see it.";
        return;
      }
      before = waiting;
    } catch { /* the tracker was stopped; try again */ }
    setTimeout(check, 2000);
  };
  check();
}

const tip = document.createElement("div");
tip.className = "tip";
tip.hidden = true;
document.body.append(tip);
document.querySelectorAll("[data-tip]").forEach((dot) => {
  const show = () => {
    const box = dot.querySelector(".mark").getBoundingClientRect();
    tip.textContent = dot.dataset.tip;
    tip.hidden = false;
    const half = tip.offsetWidth / 2;
    const x = Math.min(Math.max(box.x + box.width / 2, half + 8), innerWidth - half - 8);
    tip.style.left = `${x + scrollX}px`;
    tip.style.top = `${box.bottom + scrollY + 10}px`;
  };
  const hide = () => { tip.hidden = true; };
  dot.addEventListener("pointerenter", show);
  dot.addEventListener("pointerleave", hide);
  dot.addEventListener("focus", show);
  dot.addEventListener("blur", hide);
});

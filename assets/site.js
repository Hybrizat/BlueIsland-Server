(() => {
  "use strict";

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  function setupNavigation() {
    const toggle = $(".nav-toggle");
    const nav = $("#site-nav");
    if (!toggle || !nav) return;

    const setOpen = (open) => {
      nav.classList.toggle("is-open", open);
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "关闭导航" : "打开导航");
    };

    toggle.addEventListener("click", () => setOpen(!nav.classList.contains("is-open")));
    nav.addEventListener("click", (event) => {
      if (event.target.closest("a")) setOpen(false);
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && nav.classList.contains("is-open")) {
        setOpen(false);
        toggle.focus();
      }
    });
    window.addEventListener("resize", () => {
      if (window.innerWidth > 1020) setOpen(false);
    });
  }

  async function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      try {
        await navigator.clipboard.writeText(text);
        return;
      } catch {
        // Fall through to the legacy copy path if clipboard permission is denied.
      }
    }

    const helper = document.createElement("textarea");
    helper.value = text;
    helper.setAttribute("readonly", "");
    helper.style.position = "fixed";
    helper.style.top = "-1000px";
    document.body.appendChild(helper);
    helper.select();
    const copied = document.execCommand("copy");
    helper.remove();
    if (!copied) throw new Error("copy failed");
  }

  function setupCopyButtons() {
    $$("[data-copy-target]").forEach((button) => {
      const label = $(".copy-label", button);
      button.addEventListener("click", async () => {
        const target = document.getElementById(button.dataset.copyTarget);
        if (!target) return;
        const text = target.textContent.trim();
        try {
          await copyText(text);
          button.classList.add("is-copied");
          if (label) label.textContent = "已复制";
          window.setTimeout(() => {
            button.classList.remove("is-copied");
            if (label) label.textContent = "复制";
          }, 1800);
        } catch {
          if (label) label.textContent = "请手动复制";
          window.setTimeout(() => {
            if (label) label.textContent = "复制";
          }, 2200);
        }
      });
    });
  }

  async function loadManifestInfo() {
    try {
      const response = await fetch("pack.toml", { cache: "no-store" });
      if (!response.ok) return;
      const text = await response.text();
      const version = text.match(/^version\s*=\s*"([^"]+)"/m);
      if (version) {
        $$("[data-pack-version]").forEach((node) => {
          node.textContent = version[1];
        });
      }
    } catch {
      // Static fallback values stay visible; the page remains usable offline.
    }
  }

  async function loadModCount() {
    try {
      const response = await fetch("tools/last-build.json", { cache: "no-store" });
      if (!response.ok) return;
      const data = await response.json();
      if (Number.isFinite(data.selected)) {
        $$("[data-mod-count]").forEach((node) => {
          node.textContent = String(data.selected);
        });
      }
    } catch {
      // Keep the static fallback count.
    }
  }

  setupNavigation();
  setupCopyButtons();
  loadManifestInfo();
  loadModCount();
})();

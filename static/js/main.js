/**
 * SMRITISETU Common UI Controls:
 * - Accessibility (Large Text, High Contrast)
 * - Visitor Object Bookmarking (localStorage)
 * - Smooth Scroll-Reveal Exhibition Animations
 * - Interactive Artifact Quick-Preview Modal
 * - Mobile Menu Drawer, Delete/Archive Confirmation Modal, Image Lightbox
 */

(function () {
  const BOOKMARK_KEY = "smritisetu_bookmarks";

  function getBookmarks() {
    try {
      return JSON.parse(localStorage.getItem(BOOKMARK_KEY) || "[]");
    } catch {
      return [];
    }
  }

  function saveBookmarks(list) {
    localStorage.setItem(BOOKMARK_KEY, JSON.stringify(list));
    syncBookmarkUI();
  }

  function toggleBookmark(objectId) {
    const list = getBookmarks();
    const idx = list.indexOf(objectId);
    if (idx >= 0) {
      list.splice(idx, 1);
      showToast(`Removed ${objectId} from bookmarks.`, "info");
    } else {
      list.push(objectId);
      showToast(`Saved ${objectId} to your heritage bookmarks.`, "success");
    }
    saveBookmarks(list);
  }

  function syncBookmarkUI() {
    const list = getBookmarks();
    document.querySelectorAll("[data-bookmark-btn]").forEach((btn) => {
      const oid = btn.getAttribute("data-bookmark-btn");
      const saved = list.includes(oid);
      btn.setAttribute("aria-pressed", saved ? "true" : "false");
      btn.classList.toggle("bg-[#C9A227]", saved);
      btn.classList.toggle("text-[#0B162C]", saved);
      btn.classList.toggle("border-[#C9A227]", saved);
      const label = btn.querySelector(".bm-label");
      if (label) label.textContent = saved ? "Bookmarked" : "Bookmark";
    });
    const badge = document.getElementById("bookmark-count-badge");
    if (badge) badge.textContent = list.length;

    const bmToggle = document.getElementById("bookmark-only-toggle");
    if (bmToggle && bmToggle.checked) {
      filterMuseumByBookmarks(true);
    }
  }

  function filterMuseumByBookmarks(onlyBookmarked) {
    const list = getBookmarks();
    let visibleCount = 0;
    document.querySelectorAll("[data-museum-card]").forEach((card) => {
      const oid = card.getAttribute("data-museum-card");
      const show = !onlyBookmarked || list.includes(oid);
      card.style.display = show ? "" : "none";
      if (show) visibleCount++;
    });
    const emptyEl = document.getElementById("bookmark-empty-notice");
    if (emptyEl) {
      emptyEl.classList.toggle("hidden", !(onlyBookmarked && visibleCount === 0));
    }
  }

  function showToast(message, type = "info") {
    let container = document.getElementById("smriti-toast-box");
    if (!container) {
      container = document.createElement("div");
      container.id = "smriti-toast-box";
      container.className = "fixed bottom-5 right-5 z-50 flex flex-col gap-2 max-w-sm";
      document.body.appendChild(container);
    }
    const colors = {
      success: "bg-emerald-950 text-amber-50 border-emerald-400",
      warning: "bg-amber-950 text-amber-50 border-amber-400",
      danger: "bg-red-950 text-white border-red-400",
      info: "bg-[#0B162C] text-[#FCF9F2] border-[#C9A227]"
    };
    const toast = document.createElement("div");
    toast.className = `px-4 py-3 rounded-xl border shadow-2xl text-sm font-medium animate-fade-up ${colors[type] || colors.info}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 3400);
  }

  window.SmritiUI = { toggleBookmark, getBookmarks, showToast, filterMuseumByBookmarks };

  document.addEventListener("DOMContentLoaded", () => {
    // Accessibility toggles persisted in localStorage
    if (localStorage.getItem("smriti_large_text") === "1") {
      document.documentElement.classList.add("a11y-large-text");
    }
    if (localStorage.getItem("smriti_high_contrast") === "1") {
      document.body.classList.add("a11y-high-contrast");
    }

    const textBtn = document.getElementById("a11y-text-btn");
    if (textBtn) {
      textBtn.addEventListener("click", () => {
        const active = document.documentElement.classList.toggle("a11y-large-text");
        localStorage.setItem("smriti_large_text", active ? "1" : "0");
        showToast(active ? "Large text enabled." : "Standard text restored.");
      });
    }

    const contrastBtn = document.getElementById("a11y-contrast-btn");
    if (contrastBtn) {
      contrastBtn.addEventListener("click", () => {
        const active = document.body.classList.toggle("a11y-high-contrast");
        localStorage.setItem("smriti_high_contrast", active ? "1" : "0");
        showToast(active ? "High contrast mode enabled." : "Royal museum theme restored.");
      });
    }

    // Mobile navbar toggle
    const mobileBtn = document.getElementById("mobile-menu-btn");
    const mobileNav = document.getElementById("mobile-nav-drawer");
    if (mobileBtn && mobileNav) {
      mobileBtn.addEventListener("click", () => {
        const expanded = mobileBtn.getAttribute("aria-expanded") === "true";
        mobileBtn.setAttribute("aria-expanded", String(!expanded));
        mobileNav.classList.toggle("hidden");
      });
    }

    // Smooth scroll-reveal observer for museum gallery sections
    const revealEls = document.querySelectorAll(".reveal-on-scroll");
    if ("IntersectionObserver" in window && revealEls.length) {
      const observer = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              entry.target.classList.add("is-visible");
              observer.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.08, rootMargin: "0px 0px -30px 0px" }
      );
      revealEls.forEach((el) => observer.observe(el));
    } else {
      revealEls.forEach((el) => el.classList.add("is-visible"));
    }

    // Bookmark click handlers
    document.querySelectorAll("[data-bookmark-btn]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.preventDefault();
        toggleBookmark(btn.getAttribute("data-bookmark-btn"));
      });
    });

    const bmToggle = document.getElementById("bookmark-only-toggle");
    if (bmToggle) {
      bmToggle.addEventListener("change", (e) => filterMuseumByBookmarks(e.target.checked));
    }

    syncBookmarkUI();

    // Interactive Artifact Quick-Preview Modal (live fetch from /api/objects/<id>)
    const quickModal = document.getElementById("artifact-quick-modal");
    const quickBody = document.getElementById("artifact-quick-body");
    const quickClose = document.getElementById("artifact-quick-close");

    document.querySelectorAll("[data-quick-preview]").forEach((btn) => {
      btn.addEventListener("click", async (e) => {
        e.preventDefault();
        const oid = btn.getAttribute("data-quick-preview");
        if (!quickModal || !quickBody || !oid) return;
        quickBody.innerHTML = `<div class="p-10 text-center text-sm text-stone-500">Loading museum gallery plaque for ${oid}...</div>`;
        quickModal.classList.remove("hidden");
        try {
          const resp = await fetch(`/api/objects/${encodeURIComponent(oid)}`);
          const obj = await resp.json();
          const img = obj.images && obj.images[0] ? obj.images[0].url : "";
          quickBody.innerHTML = `
            <div class="grid grid-cols-1 md:grid-cols-12 gap-6 items-start">
              <div class="md:col-span-5 rounded-xl overflow-hidden bg-[#0B162C] border border-[#C9A227]/40">
                ${img ? `<img src="${img}" alt="${obj.name}" class="w-full h-64 object-cover" />` : `<div class="h-64 flex items-center justify-center text-amber-200/70">Archival Plate</div>`}
              </div>
              <div class="md:col-span-7 space-y-3">
                <div class="flex flex-wrap items-center gap-2">
                  <span class="font-mono text-xs font-bold px-2.5 py-0.5 rounded bg-[#F0E6D2] text-[#0B162C]">${obj.object_id}</span>
                  <span class="text-xs font-bold px-2.5 py-0.5 rounded-full bg-[#0B162C] text-[#F2D67B]">${obj.exhibition_status}</span>
                  <span class="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-[#E5EFF9] text-[#103766]">${obj.evidence_classification}</span>
                </div>
                <h3 class="text-2xl font-heritage font-bold text-[#0B162C]">${obj.name}</h3>
                <p class="text-xs font-semibold text-[#754E34]">${obj.period} · ${obj.estimated_date} · ${obj.origin}</p>
                <p class="text-sm text-stone-700 leading-relaxed">${obj.historical_importance || obj.cultural_significance || ""}</p>
                <div class="text-xs text-stone-600 pt-1"><strong>Materials:</strong> ${(obj.materials || []).join(", ") || "Documented in dossier"}</div>
                <div class="flex flex-wrap gap-2.5 pt-3">
                  <a href="/object/${encodeURIComponent(obj.object_id)}" class="btn-gold !py-2 !px-4 text-xs">Enter Full Exhibition View &amp; 3D</a>
                  <a href="/chatbot?object_id=${encodeURIComponent(obj.object_id)}" class="btn-espresso !py-2 !px-4 text-xs">Ask Museum Guide AI</a>
                </div>
              </div>
            </div>`;
        } catch {
          quickBody.innerHTML = `<div class="p-8 text-center text-sm text-red-800">Unable to load artifact preview.</div>`;
        }
      });
    });

    if (quickClose && quickModal) {
      quickClose.addEventListener("click", () => quickModal.classList.add("hidden"));
      quickModal.addEventListener("click", (e) => {
        if (e.target === quickModal) quickModal.classList.add("hidden");
      });
    }

    // Confirmation modal for dangerous forms (delete / archive)
    const confirmModal = document.getElementById("confirm-action-modal");
    const confirmTitle = document.getElementById("confirm-modal-title");
    const confirmBody = document.getElementById("confirm-modal-body");
    const confirmProceed = document.getElementById("confirm-modal-proceed");
    const confirmCancel = document.getElementById("confirm-modal-cancel");
    let pendingForm = null;

    document.querySelectorAll("form[data-confirm-message]").forEach((form) => {
      form.addEventListener("submit", (e) => {
        if (form.dataset.confirmed === "true") return;
        e.preventDefault();
        pendingForm = form;
        if (confirmModal) {
          confirmTitle.textContent = form.dataset.confirmTitle || "Confirm Museum Action";
          confirmBody.textContent = form.dataset.confirmMessage;
          confirmModal.classList.remove("hidden");
        } else if (window.confirm(form.dataset.confirmMessage)) {
          form.dataset.confirmed = "true";
          form.submit();
        }
      });
    });

    if (confirmProceed) {
      confirmProceed.addEventListener("click", () => {
        if (pendingForm) {
          pendingForm.dataset.confirmed = "true";
          pendingForm.submit();
        }
      });
    }
    if (confirmCancel && confirmModal) {
      confirmCancel.addEventListener("click", () => {
        confirmModal.classList.add("hidden");
        pendingForm = null;
      });
    }

    // Lightbox for archival photographs
    const lightbox = document.getElementById("image-lightbox");
    const lightboxImg = document.getElementById("lightbox-img");
    const lightboxCap = document.getElementById("lightbox-caption");
    document.querySelectorAll("[data-lightbox-src]").forEach((el) => {
      el.addEventListener("click", () => {
        if (!lightbox || !lightboxImg) return;
        lightboxImg.src = el.getAttribute("data-lightbox-src");
        if (lightboxCap) lightboxCap.textContent = el.getAttribute("data-lightbox-caption") || "";
        lightbox.classList.remove("hidden");
      });
    });
    if (lightbox) {
      lightbox.addEventListener("click", (e) => {
        if (e.target === lightbox || e.target.id === "lightbox-close") {
          lightbox.classList.add("hidden");
        }
      });
    }

    // Global Copy Public Link button handler (QR Studio + Object Details)
    document.querySelectorAll("[data-copy-link]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const url = btn.getAttribute("data-copy-link");
        if (!url) return;
        const originalText = btn.textContent;
        try {
          if (navigator.clipboard && navigator.clipboard.writeText) {
            await navigator.clipboard.writeText(url);
          } else {
            const ta = document.createElement("textarea");
            ta.value = url;
            ta.style.position = "fixed";
            ta.style.opacity = "0";
            document.body.appendChild(ta);
            ta.select();
            document.execCommand("copy");
            ta.remove();
          }
          btn.textContent = "Copied!";
          showToast(`Copied public link: ${url}`, "success");
          setTimeout(() => {
            btn.textContent = originalText;
          }, 2000);
        } catch {
          showToast("Could not copy automatically. Please copy the displayed URL.", "warning");
        }
      });
    });

    // Close modals with Escape key
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        lightbox?.classList.add("hidden");
        quickModal?.classList.add("hidden");
        confirmModal?.classList.add("hidden");
      }
    });
  });
})();

/**
 * Module 6: RAG AI Heritage Chatbot Client
 * Reusable for both the full-page /chatbot view and the object-scoped QR viewer chat.
 */

class HeritageChatWidget {
  constructor(rootEl) {
    this.root = rootEl;
    this.objectId = rootEl.dataset.objectId || "";
    this.sessionId = localStorage.getItem("smriti_chat_session") || `sess-${Date.now()}`;
    localStorage.setItem("smriti_chat_session", this.sessionId);

    this.messagesEl = rootEl.querySelector("[data-chat-messages]");
    this.formEl = rootEl.querySelector("[data-chat-form]");
    this.inputEl = rootEl.querySelector("[data-chat-input]");
    this.scopeSelect = rootEl.querySelector("[data-chat-scope]");
    this.submitBtn = rootEl.querySelector("[data-chat-submit]");

    if (this.scopeSelect) {
      this.objectId = this.scopeSelect.value;
      this.scopeSelect.addEventListener("change", () => {
        this.objectId = this.scopeSelect.value;
      });
    }

    if (this.formEl) {
      this.formEl.addEventListener("submit", (e) => {
        e.preventDefault();
        this.send(this.inputEl.value);
      });
    }

    rootEl.querySelectorAll("[data-quick-question]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const q = btn.getAttribute("data-quick-question");
        if (this.inputEl) this.inputEl.value = q;
        this.send(q);
      });
    });
  }

  escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str || "";
    return div.innerHTML;
  }

  formatMarkdownLite(text) {
    return this.escapeHtml(text)
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/`([^`]+)`/g, '<code class="px-1 py-0.5 rounded bg-amber-100 text-amber-950 text-xs">$1</code>')
      .replace(/_(.+?)_/g, '<em class="text-stone-600">$1</em>')
      .replace(/\n\n/g, "</p><p class='mt-2'>")
      .replace(/\n/g, "<br>");
  }

  appendUserMessage(text) {
    const wrap = document.createElement("div");
    wrap.className = "flex justify-end";
    wrap.innerHTML = `<div class="chat-msg-user px-4 py-2.5 max-w-[85%] text-sm shadow-sm">${this.escapeHtml(text)}</div>`;
    this.messagesEl.appendChild(wrap);
    this.messagesEl.scrollTop = this.messagesEl.scrollHeight;
  }

  appendLoading() {
    const wrap = document.createElement("div");
    wrap.className = "flex justify-start";
    wrap.id = "chat-loading-bubble";
    wrap.innerHTML = `
      <div class="chat-msg-ai px-4 py-3 text-sm text-stone-600 flex items-center gap-2">
        <span class="inline-block w-2 h-2 rounded-full bg-amber-600 animate-bounce"></span>
        <span>Retrieving verified historical documents from MongoDB...</span>
      </div>`;
    this.messagesEl.appendChild(wrap);
    this.messagesEl.scrollTop = this.messagesEl.scrollHeight;
    return wrap;
  }

  badgeClass(level) {
    const key = (level || "unknown").toLowerCase().replace(/\s+/g, "-");
    return `ev-${key}`;
  }

  appendAssistantResponse(data) {
    const wrap = document.createElement("div");
    wrap.className = "flex justify-start animate-fade-up";

    let structuredHtml = "";
    if (data.facts && data.facts.length) {
      structuredHtml += `
        <div class="mt-3 p-2.5 rounded-lg bg-emerald-50/80 border border-emerald-200 text-xs">
          <div class="font-bold text-emerald-900 mb-1">Verified / Documented Facts</div>
          <ul class="list-disc pl-4 space-y-0.5 text-emerald-950">
            ${data.facts.map((f) => `<li>${this.escapeHtml(f)}</li>`).join("")}
          </ul>
        </div>`;
    }
    if (data.theories && data.theories.length) {
      structuredHtml += `
        <div class="mt-2 p-2.5 rounded-lg bg-amber-50/90 border border-amber-200 text-xs">
          <div class="font-bold text-amber-900 mb-1">Conflicting Interpretations &amp; Scholarly Theories</div>
          <ul class="list-disc pl-4 space-y-0.5 text-amber-950">
            ${data.theories.map((t) => `<li>${this.escapeHtml(t)}</li>`).join("")}
          </ul>
        </div>`;
    }
    if (data.unknowns && data.unknowns.length) {
      structuredHtml += `
        <div class="mt-2 p-2.5 rounded-lg bg-stone-100 border border-stone-300 text-xs">
          <div class="font-bold text-stone-800 mb-1">Unknown / Missing Information</div>
          <ul class="list-disc pl-4 space-y-0.5 text-stone-700">
            ${data.unknowns.map((u) => `<li>${this.escapeHtml(u)}</li>`).join("")}
          </ul>
        </div>`;
    }

    let sourcesHtml = "";
    if (data.sources && data.sources.length) {
      sourcesHtml = `
        <div class="mt-3 pt-2.5 border-t border-amber-200/70">
          <div class="text-[11px] font-bold uppercase tracking-wider text-stone-500 mb-1.5">Retrieved Archive Sources (${this.escapeHtml(data.engine || "RAG")})</div>
          <div class="flex flex-wrap gap-1.5">
            ${data.sources
              .map((s) => {
                const href = s.object_id && !s.object_id.includes(",") ? `/object/${encodeURIComponent(s.object_id)}` : "/timeline";
                const refText = s.references && s.references.length ? ` · ${this.escapeHtml(s.references[0])}` : "";
                return `<a href="${href}" class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-[#F5EFE3] border border-[#D9C7A7] text-xs text-[#2C1810] hover:border-[#C59B27]">
                  <span class="font-semibold">${this.escapeHtml(s.object_id || s.title)}</span>
                  <span class="ev-badge ${this.badgeClass(s.evidence_level)} !text-[10px] !py-0">${this.escapeHtml(s.evidence_level)}</span>
                  ${refText ? `<span class="text-stone-600 hidden sm:inline">${refText}</span>` : ""}
                </a>`;
              })
              .join("")}
          </div>
        </div>`;
    }

    wrap.innerHTML = `
      <div class="chat-msg-ai px-4 py-3.5 max-w-[92%] text-sm shadow-sm">
        <div class="leading-relaxed"><p>${this.formatMarkdownLite(data.answer || "")}</p></div>
        ${structuredHtml}
        ${sourcesHtml}
      </div>`;
    this.messagesEl.appendChild(wrap);
    this.messagesEl.scrollTop = this.messagesEl.scrollHeight;
  }

  async send(question) {
    const clean = (question || "").trim();
    if (!clean) return;

    this.appendUserMessage(clean);
    if (this.inputEl) this.inputEl.value = "";
    if (this.submitBtn) this.submitBtn.disabled = true;
    const loader = this.appendLoading();

    try {
      const lang = window.SmritiLang ? window.SmritiLang.get() : "en";
      const resp = await fetch("/api/chatbot", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: clean,
          object_id: this.objectId,
          session_id: this.sessionId,
          language: lang
        })
      });
      const data = await resp.json();
      loader.remove();
      if (!resp.ok) {
        this.appendAssistantResponse({ answer: data.error || "Unable to query the archive right now." });
      } else {
        this.appendAssistantResponse(data);
      }
    } catch (err) {
      loader.remove();
      this.appendAssistantResponse({ answer: "Connection error while contacting the SMRITISETU archive." });
    } finally {
      if (this.submitBtn) this.submitBtn.disabled = false;
      if (this.inputEl) this.inputEl.focus();
    }
  }
}

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-heritage-chat]").forEach((el) => new HeritageChatWidget(el));
});

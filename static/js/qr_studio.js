/**
 * Module 3: Public HTTPS QR Code Studio, Copy-Link Controls & Browser QR Scanner
 */

document.addEventListener("DOMContentLoaded", () => {
  // Print a single museum placard
  document.querySelectorAll("[data-print-placard]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-print-placard");
      const card = document.getElementById(targetId);
      if (!card) return;
      const win = window.open("", "_blank", "width=620,height=780");
      win.document.write(`
        <html><head><title>Scan to Explore SMRITISETHU — Exhibition Placard</title>
        <style>
          body { font-family: Georgia, serif; background: #fff; color: #0B162C; padding: 32px; text-align: center; }
          .placard { border: 3px double #C9A227; padding: 28px; max-width: 460px; margin: 0 auto; background: #FCF9F2; border-radius: 14px; }
          img { width: 280px; height: 280px; margin: 16px auto; display: block; }
          .meta { font-family: Arial, sans-serif; font-size: 13px; color: #754E34; margin-top: 8px; }
          .id { font-family: monospace; font-weight: bold; background: #F0E6D2; padding: 4px 10px; border-radius: 6px; display: inline-block; }
        </style></head><body>
        <div class="placard">${card.innerHTML}</div>
        <script>window.onload = function(){ window.print(); };</script>
        </body></html>`);
      win.document.close();
    });
  });

  // Live Camera QR Scanner (using Web BarcodeDetector API where available + graceful fallback)
  const startScanBtn = document.getElementById("btn-start-qr-scan");
  const stopScanBtn = document.getElementById("btn-stop-qr-scan");
  const videoEl = document.getElementById("qr-camera-video");
  const statusEl = document.getElementById("qr-scan-status");
  let stream = null;
  let scanInterval = null;

  function stopScanner() {
    if (scanInterval) clearInterval(scanInterval);
    scanInterval = null;
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      stream = null;
    }
    if (videoEl) videoEl.classList.add("hidden");
    if (stopScanBtn) stopScanBtn.classList.add("hidden");
    if (startScanBtn) startScanBtn.classList.remove("hidden");
  }

  function handleDetectedUrl(rawValue) {
    if (!rawValue) return;
    stopScanner();
    if (statusEl) {
      statusEl.innerHTML = `QR Detected! Opening <a href="${rawValue}" class="underline font-bold">${rawValue}</a>...`;
    }
    if (rawValue.startsWith("https://")) {
      window.location.href = rawValue;
    } else if (rawValue.includes("/object/")) {
      const idx = rawValue.indexOf("/object/");
      window.location.href = rawValue.slice(idx);
    }
  }

  if (startScanBtn && videoEl) {
    startScanBtn.addEventListener("click", async () => {
      if (!("BarcodeDetector" in window)) {
        if (statusEl) {
          statusEl.textContent =
            "Point your phone's built-in Android or iOS Camera app at any SMRITISETU QR placard to open it directly, or jump by Object ID.";
        }
        return;
      }
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
        videoEl.srcObject = stream;
        await videoEl.play();
        videoEl.classList.remove("hidden");
        startScanBtn.classList.add("hidden");
        stopScanBtn?.classList.remove("hidden");
        if (statusEl) statusEl.textContent = "Point your camera at any SMRITISETU public QR placard...";

        const detector = new window.BarcodeDetector({ formats: ["qr_code"] });
        scanInterval = setInterval(async () => {
          try {
            const codes = await detector.detect(videoEl);
            if (codes && codes.length > 0) {
              handleDetectedUrl(codes[0].rawValue);
            }
          } catch {}
        }, 450);
      } catch {
        if (statusEl) statusEl.textContent = "Camera access unavailable or denied. Use your phone's native Camera app or Object ID lookup.";
      }
    });
  }

  if (stopScanBtn) {
    stopScanBtn.addEventListener("click", () => {
      stopScanner();
      if (statusEl) statusEl.textContent = "Camera scanner stopped.";
    });
  }

  // Quick Object ID jump
  const quickForm = document.getElementById("qr-quick-jump-form");
  if (quickForm) {
    quickForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const input = document.getElementById("qr-quick-id");
      const val = (input?.value || "").trim().toUpperCase();
      if (val) {
        window.location.href = `/object/${encodeURIComponent(val)}?src=qr`;
      }
    });
  }
});

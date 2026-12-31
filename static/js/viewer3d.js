/**
 * Module 4: Interactive 3D Historical Object Visualization Controller
 * Drives Google <model-viewer> (GLB/GLTF) with camera presets, zoom, auto-rotate,
 * fullscreen, and interactive annotated feature hotspots.
 */

document.addEventListener("DOMContentLoaded", () => {
  const viewer = document.getElementById("artifact-model-viewer");
  if (!viewer) return;

  let autoRotating = true;
  let currentFov = 35;

  const btnRotate = document.getElementById("btn-3d-rotate");
  const btnZoomIn = document.getElementById("btn-3d-zoom-in");
  const btnZoomOut = document.getElementById("btn-3d-zoom-out");
  const btnReset = document.getElementById("btn-3d-reset");
  const btnFullscreen = document.getElementById("btn-3d-fullscreen");
  const btnHotspots = document.getElementById("btn-3d-hotspots");
  const shell = document.getElementById("viewer-3d-shell");

  if (btnRotate) {
    btnRotate.addEventListener("click", () => {
      autoRotating = !autoRotating;
      if (autoRotating) {
        viewer.setAttribute("auto-rotate", "");
        btnRotate.textContent = "Pause Spin";
      } else {
        viewer.removeAttribute("auto-rotate");
        btnRotate.textContent = "Auto Spin";
      }
    });
  }

  if (btnZoomIn) {
    btnZoomIn.addEventListener("click", () => {
      currentFov = Math.max(14, currentFov - 6);
      viewer.setAttribute("field-of-view", `${currentFov}deg`);
    });
  }

  if (btnZoomOut) {
    btnZoomOut.addEventListener("click", () => {
      currentFov = Math.min(60, currentFov + 6);
      viewer.setAttribute("field-of-view", `${currentFov}deg`);
    });
  }

  if (btnReset) {
    btnReset.addEventListener("click", () => {
      currentFov = 35;
      viewer.setAttribute("camera-orbit", "35deg 72deg 105%");
      viewer.setAttribute("field-of-view", "35deg");
    });
  }

  // Preset camera angles (Front, Side, Top, Rear)
  document.querySelectorAll("[data-camera-orbit]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const orbit = btn.getAttribute("data-camera-orbit");
      viewer.setAttribute("camera-orbit", orbit);
    });
  });

  // Fullscreen viewing
  if (btnFullscreen && shell) {
    btnFullscreen.addEventListener("click", () => {
      if (!document.fullscreenElement) {
        shell.requestFullscreen?.().catch(() => {});
      } else {
        document.exitFullscreen?.();
      }
    });
  }

  // Toggle interactive feature labels / hotspots
  let hotspotsVisible = true;
  if (btnHotspots) {
    btnHotspots.addEventListener("click", () => {
      hotspotsVisible = !hotspotsVisible;
      viewer.querySelectorAll(".hotspot-dot").forEach((dot) => {
        dot.style.display = hotspotsVisible ? "block" : "none";
      });
      btnHotspots.textContent = hotspotsVisible ? "Hide Labels" : "Show Labels";
    });
  }

  // Click hotspot to keep label open (mobile-friendly!)
  viewer.querySelectorAll(".hotspot-dot").forEach((dot) => {
    dot.addEventListener("click", (e) => {
      e.stopPropagation();
      const wasOpen = dot.classList.contains("open");
      viewer.querySelectorAll(".hotspot-dot").forEach((d) => d.classList.remove("open"));
      if (!wasOpen) dot.classList.add("open");
    });
  });
});

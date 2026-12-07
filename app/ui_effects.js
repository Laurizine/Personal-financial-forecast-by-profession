// Hiệu ứng chuột cho giao diện. Streamlit có thể chạy lại script nhiều lần nên chỉ cài đặt một lần.
(() => {
  if (window.__creditFx) return;
  window.__creditFx = true;

  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const CARDS = ".st-key-form_card, .st-key-result_card, .st-key-detail_card";
  const BUTTON = '[data-testid="stBaseButton-primaryFormSubmit"]';
  const BLUE = [31, 79, 216];
  const TONES = { good: [11, 122, 75], fair: [190, 120, 10], bad: [185, 44, 44] };

  // ---- Nền chấm: chấm gần con trỏ lớn lên, bấm chuột tạo sóng lan ra ----
  const GAP = 28, REACH = 130, WAVE_MS = 1100;
  const canvas = document.createElement("canvas");
  canvas.id = "fx-dots";
  canvas.setAttribute("aria-hidden", "true");
  document.body.appendChild(canvas);
  const ctx = canvas.getContext("2d");
  const mouse = { x: 0, y: 0, tx: 0, ty: 0, power: 0, target: 0 };
  let waves = [], frame = 0;

  function resize() {
    const dpr = Math.min(devicePixelRatio || 1, 2);
    canvas.width = innerWidth * dpr;
    canvas.height = innerHeight * dpr;
    canvas.style.width = innerWidth + "px";
    canvas.style.height = innerHeight + "px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    wake();
  }

  function draw(now) {
    frame = 0;
    mouse.x += (mouse.tx - mouse.x) * 0.18;
    mouse.y += (mouse.ty - mouse.y) * 0.18;
    mouse.power += (mouse.target - mouse.power) * 0.1;
    waves = waves.filter((w) => now - w.start < WAVE_MS);

    ctx.clearRect(0, 0, innerWidth, innerHeight);
    for (let x = GAP / 2; x < innerWidth; x += GAP) {
      for (let y = GAP / 2; y < innerHeight; y += GAP) {
        let glow = Math.max(0, 1 - Math.hypot(x - mouse.x, y - mouse.y) / REACH) * mouse.power;
        let color = BLUE;
        for (const w of waves) {
          const t = Math.max(0, (now - w.start) / WAVE_MS);
          const ring = Math.max(0, 1 - Math.abs(Math.hypot(x - w.x, y - w.y) - t * w.size) / 45) * (1 - t);
          if (ring > glow) { glow = ring; color = w.color; }
        }
        ctx.fillStyle = glow > 0.02 ? `rgba(${color},${0.16 + glow * 0.6})` : "rgba(110,125,155,.2)";
        ctx.beginPath();
        ctx.arc(x, y, 1.1 + glow * 2.2, 0, 6.283);
        ctx.fill();
      }
    }
    // Dừng vẽ khi mọi thứ đã đứng yên để không tốn pin
    const moving = Math.abs(mouse.tx - mouse.x) + Math.abs(mouse.ty - mouse.y) > 0.5
      && mouse.power > 0.01 || Math.abs(mouse.target - mouse.power) > 0.01;
    if (moving || waves.length) wake();
  }

  function wake() {
    if (!frame) frame = requestAnimationFrame(draw);
  }

  function wave(x, y, color = BLUE, size = 420) {
    if (still.matches) return;
    waves = [...waves.slice(-3), { x, y, color, size, start: performance.now() }];
    wake();
  }

  // ---- Thang điểm: rê chuột để xem mức điểm tại vị trí đó ----
  let activeTrack = null;
  function readScale(track, clientX) {
    const box = track.getBoundingClientRect();
    const part = Math.min(1, Math.max(0, (clientX - box.left) / box.width));
    const { min, max, fair, good, score } = track.dataset;
    const value = Math.round(+min + part * (max - min));
    const name = value >= +good ? "Tốt" : value >= +fair ? "Trung bình" : "Kém";
    const gap = score ? value - score : 0;
    const tip = track.querySelector(".scale-tip");
    tip.textContent = `${value} · ${name}` + (gap ? ` · ${gap > 0 ? "cao" : "thấp"} hơn bạn ${Math.abs(gap)}` : "");
    const half = tip.offsetWidth / 2;
    tip.style.left = Math.min(box.width - half, Math.max(half, part * box.width)) + "px";
    track.querySelector(".scale-guide").style.left = part * 100 + "%";
  }

  function setTrack(track) {
    if (activeTrack && activeTrack !== track) activeTrack.classList.remove("on");
    if (track) track.classList.add("on");
    activeTrack = track;
  }

  function onMove(e) {
    const el = e.target instanceof Element ? e.target : null;
    const track = el && el.closest(".scale-track");
    setTrack(track);
    if (track) readScale(track, e.clientX);
    if (e.pointerType === "touch") return;

    for (const host of [el && el.closest(CARDS), el && el.closest(BUTTON)]) {
      if (!host) continue;
      const box = host.getBoundingClientRect();
      host.style.setProperty("--mx", e.clientX - box.left + "px");
      host.style.setProperty("--my", e.clientY - box.top + "px");
    }
    if (still.matches) return;
    if (mouse.power < 0.02) { mouse.x = e.clientX; mouse.y = e.clientY; }
    mouse.tx = e.clientX;
    mouse.ty = e.clientY;
    mouse.target = 1;
    wake();
  }

  // ---- Kết quả mới: số điểm chạy lên và một làn sóng theo màu xếp loại ----
  function revealScore(el) {
    el.dataset.shown = "1";
    if (still.matches) return;
    const goal = +el.dataset.score, from = 300, time = 900;
    let start = 0;
    const tick = (now) => {
      start = start || now;
      const t = Math.min(1, (now - start) / time);
      el.textContent = Math.round(from + (goal - from) * (1 - (1 - t) ** 3));
      if (t < 1 && el.isConnected) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
    const box = el.getBoundingClientRect();
    wave(box.left + box.width / 2, box.top + box.height / 2, TONES[el.dataset.tone], 1100);
  }

  function findNewScore() {
    document.querySelectorAll(".score-num:not([data-shown])").forEach(revealScore);
  }

  addEventListener("resize", resize);
  addEventListener("pointermove", onMove, { passive: true });
  addEventListener("pointerdown", (e) => { onMove(e); wave(e.clientX, e.clientY); }, { passive: true });
  document.documentElement.addEventListener("pointerleave", () => { mouse.target = 0; setTrack(null); wake(); });
  new MutationObserver(findNewScore).observe(document.body, { childList: true, subtree: true });
  resize();
  findNewScore();
})();

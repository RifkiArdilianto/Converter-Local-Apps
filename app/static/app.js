/* =========================================================
   0. PERMANENT BRANDING (NAME, LOGO & START MENU)
   ========================================================= */
(function initBranding() {
  const titleEl = document.getElementById("app-title");
  const subtitleEl = document.getElementById("app-subtitle");
  const footerNameEl = document.getElementById("footer-app-name");
  const logoEl = document.getElementById("brand-logo");
  const faviconEl = document.getElementById("app-favicon");

  const editBtn = document.getElementById("edit-name-btn");
  const modal = document.getElementById("branding-modal");
  const backdrop = document.getElementById("branding-backdrop");
  const closeBtn = document.getElementById("branding-close");
  const nameInput = document.getElementById("brand-name-input");
  const subInput = document.getElementById("brand-sub-input");
  const logoInput = document.getElementById("brand-logo-input");
  const previewImg = document.getElementById("brand-preview-img");
  const saveBtn = document.getElementById("branding-save-btn");
  const resetBtn = document.getElementById("branding-reset-btn");
  const shortcutBtn = document.getElementById("branding-shortcut-btn");
  const statusBox = document.getElementById("branding-status");
  const statusText = document.getElementById("branding-status-text");

  function applyBranding(data) {
    const name = (data.app_name || "ARDTZYY CONVERTER").toUpperCase();
    const sub = data.subtitle || "100% LOKAL & OFFLINE // DATA TIDAK KELUAR DARI LAPTOP";
    titleEl.textContent = name;
    if (subtitleEl) subtitleEl.textContent = sub;
    if (footerNameEl) footerNameEl.textContent = name;
    document.title = `${name} // Offline Space Suite`;

    const cacheBust = `/api/branding/logo?t=${Date.now()}`;
    if (logoEl) logoEl.src = cacheBust;
    if (faviconEl) faviconEl.href = cacheBust;
    if (previewImg) previewImg.src = cacheBust;
  }

  async function loadBranding() {
    try {
      const r = await fetch("/api/branding");
      if (r.ok) {
        const data = await r.json();
        applyBranding(data);
        nameInput.value = data.app_name || "";
        subInput.value = data.subtitle || "";
      }
    } catch (_) {}
  }

  function showStatus(msg) {
    statusText.textContent = msg;
    statusBox.classList.remove("hidden");
  }

  editBtn.addEventListener("click", () => {
    statusBox.classList.add("hidden");
    nameInput.value = titleEl.textContent;
    if (subtitleEl) subInput.value = subtitleEl.textContent;
    modal.classList.remove("hidden");
  });

  function closeBrandingModal() {
    modal.classList.add("hidden");
  }
  backdrop.addEventListener("click", closeBrandingModal);
  closeBtn.addEventListener("click", closeBrandingModal);

  logoInput.addEventListener("change", () => {
    const f = logoInput.files && logoInput.files[0];
    if (f) {
      previewImg.src = URL.createObjectURL(f);
    }
  });

  saveBtn.addEventListener("click", async () => {
    saveBtn.disabled = true;
    saveBtn.textContent = "MENYIMPAN...";
    try {
      const fd = new FormData();
      fd.append("app_name", nameInput.value.trim());
      fd.append("subtitle", subInput.value.trim());
      if (logoInput.files && logoInput.files[0]) {
        fd.append("logo", logoInput.files[0]);
      }
      const r = await fetch("/api/branding", { method: "POST", body: fd });
      const data = await r.json();
      applyBranding(data);
      logoInput.value = "";
      showStatus("Nama & logo tersimpan permanen! Klik 'PASANG KE START MENU' jika ingin memperbarui Windows Search.");
    } catch (err) {
      showStatus("Gagal menyimpan pengaturan.");
    } finally {
      saveBtn.disabled = false;
      saveBtn.textContent = "SIMPAN PERMANEN";
    }
  });

  resetBtn.addEventListener("click", async () => {
    const fd = new FormData();
    fd.append("reset", "true");
    const r = await fetch("/api/branding", { method: "POST", body: fd });
    const data = await r.json();
    applyBranding(data);
    nameInput.value = data.app_name;
    subInput.value = data.subtitle;
    logoInput.value = "";
    showStatus("Branding dikembalikan ke pengaturan awal.");
  });

  shortcutBtn.addEventListener("click", async () => {
    shortcutBtn.disabled = true;
    shortcutBtn.textContent = "MEMASANG...";
    try {
      const r = await fetch("/api/install-shortcut", { method: "POST" });
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || "Gagal");
      showStatus(`Berhasil! Cari "${data.app_name}" di Windows Search / Start Menu.`);
    } catch (err) {
      showStatus(err.message || "Gagal membuat shortcut Start Menu.");
    } finally {
      shortcutBtn.disabled = false;
      shortcutBtn.textContent = "PASANG KE START MENU";
    }
  });

  loadBranding();
})();

/* =========================================================
   0B. FLOATING SPACE STARS, METEOROIDS & SCROLL PARALLAX
   ========================================================= */
(function initSpaceEnvironment() {
  const canvas = document.getElementById("space-canvas");
  const galaxyBg = document.getElementById("galaxy-bg");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");

  let width = (canvas.width = window.innerWidth);
  let height = (canvas.height = window.innerHeight);

  window.addEventListener("resize", () => {
    width = canvas.width = window.innerWidth;
    height = canvas.height = window.innerHeight;
  });

  // Twinkling background stars
  const stars = Array.from({ length: 75 }, () => ({
    x: Math.random() * width,
    y: Math.random() * height,
    r: 0.6 + Math.random() * 1.6,
    depth: 0.15 + Math.random() * 0.55,
    twinkle: Math.random() * Math.PI * 2,
    red: Math.random() < 0.16,
  }));

  // Floating zero-gravity meteoroids/asteroids
  function makeAsteroid(x, y, transient = false) {
    const sides = 5 + Math.floor(Math.random() * 3);
    const radius = transient ? 3 + Math.random() * 5 : 4 + Math.random() * 9;
    const verts = Array.from({ length: sides }, (_, i) => {
      const ang = (i / sides) * Math.PI * 2;
      const dist = radius * (0.65 + Math.random() * 0.45);
      return { x: Math.cos(ang) * dist, y: Math.sin(ang) * dist };
    });
    return {
      x: x ?? Math.random() * width,
      y: y ?? Math.random() * height,
      vx: (Math.random() - 0.5) * (transient ? 1.1 : 0.35),
      vy: (Math.random() - 0.5) * (transient ? 1.1 : 0.25) - (transient ? 0.2 : 0),
      angle: Math.random() * Math.PI * 2,
      spin: (Math.random() - 0.5) * 0.02,
      depth: 0.3 + Math.random() * 0.7,
      verts,
      glowRed: Math.random() < 0.35,
      transient,
      life: 1.0,
    };
  }

  const asteroids = Array.from({ length: 16 }, () => makeAsteroid());
  let lastScrollY = window.scrollY;
  let scrollDelta = 0;

  window.addEventListener(
    "scroll",
    () => {
      const sy = window.scrollY;
      scrollDelta += (sy - lastScrollY) * 0.35;
      lastScrollY = sy;
      if (galaxyBg) {
        const offset = Math.max(-40, Math.min(40, -sy * 0.04));
        galaxyBg.style.transform = `translate3d(0, ${offset}px, 0) scale(1.04)`;
      }
    },
    { passive: true }
  );

  // Spawn floating cosmic starlight / meteoroids when dragging or hovering over cards
  let lastSpawn = 0;
  function spawnFloatingCosmic(x, y) {
    const now = performance.now();
    if (now - lastSpawn < 95) return;
    lastSpawn = now;
    if (asteroids.length < 36) {
      asteroids.push(makeAsteroid(x + (Math.random() - 0.5) * 40, y + (Math.random() - 0.5) * 40, true));
    }
  }

  window.addEventListener("dragover", (e) => spawnFloatingCosmic(e.clientX, e.clientY));
  document.addEventListener("mouseover", (e) => {
    if (e.target.closest(".tool-card")) {
      spawnFloatingCosmic(e.clientX, e.clientY);
    }
  });

  function renderSpace() {
    ctx.clearRect(0, 0, width, height);
    scrollDelta *= 0.88;

    // Draw stars
    for (const s of stars) {
      s.twinkle += 0.025;
      s.y -= scrollDelta * s.depth;
      if (s.y < -10) s.y = height + 10;
      if (s.y > height + 10) s.y = -10;

      const alpha = 0.35 + Math.sin(s.twinkle) * 0.35;
      ctx.fillStyle = s.red ? `rgba(255, 60, 60, ${alpha})` : `rgba(255, 255, 255, ${alpha})`;
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
      ctx.fill();
    }

    // Draw floating meteoroids
    for (let i = asteroids.length - 1; i >= 0; i--) {
      const a = asteroids[i];
      a.x += a.vx;
      a.y += a.vy - scrollDelta * a.depth;
      a.angle += a.spin;

      if (a.transient) {
        a.life -= 0.008;
        if (a.life <= 0) {
          asteroids.splice(i, 1);
          continue;
        }
      } else {
        if (a.x < -30) a.x = width + 30;
        if (a.x > width + 30) a.x = -30;
        if (a.y < -30) a.y = height + 30;
        if (a.y > height + 30) a.y = -30;
      }

      ctx.save();
      ctx.translate(a.x, a.y);
      ctx.rotate(a.angle);
      ctx.beginPath();
      a.verts.forEach((v, idx) => {
        if (idx === 0) ctx.moveTo(v.x, v.y);
        else ctx.lineTo(v.x, v.y);
      });
      ctx.closePath();

      const alpha = a.transient ? a.life * 0.7 : 0.45;
      ctx.fillStyle = `rgba(18, 18, 18, ${alpha})`;
      ctx.strokeStyle = a.glowRed
        ? `rgba(255, 45, 45, ${alpha * 0.95})`
        : `rgba(255, 255, 255, ${alpha * 0.7})`;
      ctx.lineWidth = 1.1;
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }

    requestAnimationFrame(renderSpace);
  }

  requestAnimationFrame(renderSpace);
})();

/* =========================================================
   1. RED FALLING METEOR CURSOR ANIMATION
   ========================================================= */
(function initMeteorCursor() {
  const canvas = document.getElementById("meteor-canvas");
  const ctx = canvas.getContext("2d");

  let width = (canvas.width = window.innerWidth);
  let height = (canvas.height = window.innerHeight);

  window.addEventListener("resize", () => {
    width = canvas.width = window.innerWidth;
    height = canvas.height = window.innerHeight;
  });

  const cursor = { x: -100, y: -100, active: false };
  const meteors = [];
  const sparks = [];

  function spawnMeteor(x, y, burst = false) {
    const count = burst ? 6 : 2;
    for (let i = 0; i < count; i++) {
      const speed = burst ? 3 + Math.random() * 5 : 2.2 + Math.random() * 3.8;
      // Diagonal falling meteor trajectory (down-left / down-right slightly)
      const vx = (Math.random() - 0.65) * speed * 1.1;
      const vy = 2.0 + Math.random() * speed * 1.2;
      meteors.push({
        x: x + (Math.random() - 0.5) * 8,
        y: y + (Math.random() - 0.5) * 8,
        vx,
        vy,
        len: 16 + Math.random() * 24,
        size: 1.5 + Math.random() * 2.2,
        life: 1.0,
        decay: 0.025 + Math.random() * 0.025,
      });
    }

    if (Math.random() < 0.7 || burst) {
      const sparkCount = burst ? 8 : 2;
      for (let i = 0; i < sparkCount; i++) {
        sparks.push({
          x,
          y,
          vx: (Math.random() - 0.5) * 4,
          vy: 1 + Math.random() * 3.5,
          size: 1 + Math.random() * 1.8,
          life: 1.0,
          decay: 0.035 + Math.random() * 0.03,
        });
      }
    }
  }

  let lastX = -100;
  let lastY = -100;

  function onPointerMove(x, y) {
    cursor.x = x;
    cursor.y = y;
    cursor.active = true;
    const dist = Math.hypot(x - lastX, y - lastY);
    if (dist > 3) {
      spawnMeteor(x, y, false);
      lastX = x;
      lastY = y;
    }
  }

  window.addEventListener("mousemove", (e) => onPointerMove(e.clientX, e.clientY));
  window.addEventListener("dragover", (e) => onPointerMove(e.clientX, e.clientY));
  window.addEventListener("mousedown", (e) => spawnMeteor(e.clientX, e.clientY, true));
  window.addEventListener("mouseleave", () => {
    cursor.active = false;
  });

  function render() {
    ctx.clearRect(0, 0, width, height);
    ctx.globalCompositeOperation = "lighter";

    // Draw cursor comet head
    if (cursor.active) {
      const grad = ctx.createRadialGradient(cursor.x, cursor.y, 1, cursor.x, cursor.y, 18);
      grad.addColorStop(0, "rgba(255, 220, 220, 0.95)");
      grad.addColorStop(0.25, "rgba(255, 36, 36, 0.85)");
      grad.addColorStop(1, "rgba(255, 0, 0, 0)");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(cursor.x, cursor.y, 18, 0, Math.PI * 2);
      ctx.fill();
    }

    // Update & draw falling meteors
    for (let i = meteors.length - 1; i >= 0; i--) {
      const m = meteors[i];
      const tailX = m.x - m.vx * (m.len * 0.35);
      const tailY = m.y - m.vy * (m.len * 0.35);

      const grad = ctx.createLinearGradient(m.x, m.y, tailX, tailY);
      grad.addColorStop(0, `rgba(255, 230, 230, ${m.life})`);
      grad.addColorStop(0.3, `rgba(255, 32, 32, ${m.life * 0.9})`);
      grad.addColorStop(1, "rgba(140, 0, 0, 0)");

      ctx.strokeStyle = grad;
      ctx.lineWidth = m.size;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(m.x, m.y);
      ctx.lineTo(tailX, tailY);
      ctx.stroke();

      m.x += m.vx;
      m.y += m.vy;
      m.vy += 0.14; // gravity pull downward like a falling meteor
      m.life -= m.decay;

      if (m.life <= 0) {
        meteors.splice(i, 1);
      }
    }

    // Update & draw ember sparks
    for (let i = sparks.length - 1; i >= 0; i--) {
      const s = sparks[i];
      ctx.fillStyle = `rgba(255, ${Math.floor(40 + s.life * 90)}, 30, ${s.life})`;
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.size, 0, Math.PI * 2);
      ctx.fill();

      s.x += s.vx;
      s.y += s.vy;
      s.vy += 0.12;
      s.life -= s.decay;

      if (s.life <= 0) {
        sparks.splice(i, 1);
      }
    }

    ctx.globalCompositeOperation = "source-over";
    requestAnimationFrame(render);
  }

  requestAnimationFrame(render);
})();

/* =========================================================
   2. TOOLS CATALOG (FULL CROSS-FORMAT MATRICES)
   ========================================================= */
function buildImageMatrixTools() {
  const formats = [
    { key: "jpg", label: "JPG", accept: "image/jpeg,.jpg,.jpeg", popular: true },
    { key: "jpeg", label: "JPEG", accept: "image/jpeg,.jpg,.jpeg", popular: true },
    { key: "png", label: "PNG", accept: "image/png,.png", popular: true },
    { key: "webp", label: "WebP", accept: "image/webp,.webp", popular: true },
    { key: "bmp", label: "BMP", accept: "image/bmp,.bmp", popular: false },
    { key: "tiff", label: "TIFF", accept: "image/tiff,.tif,.tiff", popular: false },
    { key: "gif", label: "GIF", accept: "image/gif,.gif", popular: false },
  ];
  const list = [];
  for (const src of formats) {
    for (const dst of formats) {
      if (src.key === dst.key) continue;
      const isPopular = src.popular && dst.popular;
      const opts = dst.key === "jpg" || dst.key === "jpeg" || dst.key === "webp" ? ["quality"] : [];
      list.push({
        id: `${src.key}-to-${dst.key}`,
        name: `${src.label} → ${dst.label}`,
        desc: `Konversi gambar ${src.label} menjadi ${dst.label} secara offline.`,
        accept: src.accept,
        multiple: true,
        badge: isPopular ? "POPULER" : "JARANG",
        options: opts,
      });
    }
  }
  list.push(
    { id: "png-to-ico", name: "PNG → ICO", desc: "Buat ikon aplikasi Windows / favicon (.ico) dari PNG.", accept: "image/*", multiple: true, badge: "JARANG", options: [] },
    { id: "jpg-to-ico", name: "JPG → ICO", desc: "Ubah foto JPG menjadi ikon Windows (.ico).", accept: "image/*", multiple: true, badge: "JARANG", options: [] },
    { id: "jpeg-to-ico", name: "JPEG → ICO", desc: "Ubah foto JPEG menjadi ikon Windows (.ico).", accept: "image/*", multiple: true, badge: "JARANG", options: [] },
    { id: "ico-to-png", name: "ICO → PNG", desc: "Ekstrak file ikon (.ico) kembali menjadi PNG.", accept: ".ico,image/x-icon", multiple: true, badge: "JARANG", options: [] },
    { id: "img-compress", name: "Kompres Foto (Skala)", desc: "Kecilkan ukuran foto JPG/WebP dengan slider kualitas.", accept: "image/*", multiple: true, badge: "UTILITY", options: ["quality"] },
    { id: "img-hd", name: "HD-in Foto (2x–4x + Pertajam)", desc: "Tingkatkan resolusi foto, bersihkan noise, dan pertajam detail ke HD.", accept: "image/*", multiple: true, badge: "UNGGULAN", options: ["upscale", "sharpen"] },
    { id: "img-resize", name: "Resize Foto (%)", desc: "Perkecil resolusi foto berdasarkan persentase dimensi.", accept: "image/*", multiple: true, badge: "UTILITY", options: ["resize_percent", "quality"] },
    { id: "img-grayscale", name: "Foto Hitam Putih", desc: "Ubah foto berwarna menjadi monokrom / grayscale.", accept: "image/*", multiple: true, badge: "UTILITY", options: ["quality"] },
    { id: "img-rotate", name: "Putar & Flip Foto", desc: "Putar 90°/180°/270° atau balik foto horizontal/vertikal.", accept: "image/*", multiple: true, badge: "UTILITY", options: ["rotate_deg", "flip_mode"] },
  );
  return list;
}

function buildDocToImageTools() {
  const docSources = [
    { key: "pdf", label: "PDF", accept: ".pdf,application/pdf", popular: true },
    { key: "docx", label: "DOCX", accept: ".docx", popular: true },
    { key: "pptx", label: "PPTX", accept: ".pptx", popular: true },
    { key: "xlsx", label: "XLSX", accept: ".xlsx", popular: true },
    { key: "txt", label: "TXT", accept: ".txt,text/plain", popular: false },
    { key: "html", label: "HTML", accept: ".html,.htm,text/html", popular: false },
    { key: "md", label: "MD", accept: ".md,text/markdown", popular: false },
    { key: "rtf", label: "RTF", accept: ".rtf,application/rtf", popular: false },
  ];
  const imgTargets = [
    { key: "jpg", label: "JPG", opts: ["dpi", "quality"] },
    { key: "jpeg", label: "JPEG", opts: ["dpi", "quality"] },
    { key: "png", label: "PNG", opts: ["dpi"] },
    { key: "webp", label: "WebP", opts: ["dpi", "quality"] },
  ];
  const list = [];
  for (const src of docSources) {
    for (const dst of imgTargets) {
      list.push({
        id: `${src.key}-to-${dst.key}`,
        name: `${src.label} → ${dst.label}`,
        desc: `Render halaman dokumen ${src.label} menjadi gambar ${dst.label}.`,
        accept: src.accept,
        multiple: false,
        badge: src.popular && dst.key !== "webp" ? "POPULER" : "JARANG",
        options: dst.opts,
      });
    }
  }
  return list;
}

function buildDocMatrixTools() {
  const list = [
    { id: "compress-pdf", name: "Kompres PDF (Skala)", desc: "Kecilkan ukuran PDF dengan slider skala kompresi 10%–95%.", accept: ".pdf,application/pdf", multiple: false, badge: "UNGGULAN", options: ["pdf_scale"] },
    { id: "pdf-hd", name: "HD-in PDF / Scan (Pertajam)", desc: "Jernihkan dan pertajam halaman PDF scan/buram ke kualitas HD.", accept: ".pdf,application/pdf", multiple: false, badge: "UNGGULAN", options: ["dpi", "sharpen"] },
    { id: "merge-pdf", name: "Gabungkan PDF", desc: "Satukan 2 atau lebih file PDF menjadi 1 dokumen utuh.", accept: ".pdf,application/pdf", multiple: true, badge: "POPULER", options: [] },
    { id: "split-pdf", name: "Pisahkan PDF (Split)", desc: "Ambil halaman tertentu (1-3,5) atau pecah semua halaman.", accept: ".pdf,application/pdf", multiple: false, badge: "POPULER", options: ["page_range"] },
    { id: "rotate-pdf", name: "Putar Halaman PDF", desc: "Putar halaman PDF miring 90°, 180°, atau 270°.", accept: ".pdf,application/pdf", multiple: false, badge: "UTILITY", options: ["rotate_deg", "page_range"] },
    { id: "delete-pdf-pages", name: "Hapus Halaman PDF", desc: "Buang halaman yang tidak diperlukan dari file PDF.", accept: ".pdf,application/pdf", multiple: false, badge: "UTILITY", options: ["page_range_req"] },
    { id: "watermark-pdf", name: "Watermark PDF", desc: "Tambahkan teks watermark diagonal di setiap halaman PDF.", accept: ".pdf,application/pdf", multiple: false, badge: "UTILITY", options: ["watermark_text"] },
    { id: "protect-pdf", name: "Kunci PDF (Password)", desc: "Lindungi file PDF sensitif dengan enkripsi AES-256.", accept: ".pdf,application/pdf", multiple: false, badge: "KEAMANAN", options: ["password"] },
    { id: "unlock-pdf", name: "Buka Kunci PDF", desc: "Hapus proteksi password dari PDF yang kamu miliki.", accept: ".pdf,application/pdf", multiple: false, badge: "KEAMANAN", options: ["password"] },
  ];

  const docFormats = [
    { key: "pdf", label: "PDF", accept: ".pdf,application/pdf", popular: true },
    { key: "docx", label: "DOCX", accept: ".docx", popular: true },
    { key: "pptx", label: "PPTX", accept: ".pptx", popular: true },
    { key: "xlsx", label: "XLSX", accept: ".xlsx", popular: true },
    { key: "txt", label: "TXT", accept: ".txt,text/plain", popular: false },
    { key: "html", label: "HTML", accept: ".html,.htm,text/html", popular: false },
    { key: "md", label: "MD", accept: ".md,text/markdown", popular: false },
    { key: "rtf", label: "RTF", accept: ".rtf,application/rtf", popular: false },
  ];

  for (const src of docFormats) {
    for (const dst of docFormats) {
      if (src.key === dst.key) continue;
      const isPopular = src.popular && dst.popular;
      list.push({
        id: `${src.key}-to-${dst.key}`,
        name: `${src.label} → ${dst.label}`,
        desc: `Konversi dokumen ${src.label} menjadi ${dst.label} secara offline.`,
        accept: src.accept,
        multiple: false,
        badge: isPopular ? "POPULER" : "JARANG",
        options: [],
      });
    }
  }
  return list;
}

const CATEGORIES = [
  {
    id: "foto-to-foto",
    index: "01",
    title: "FOTO → FOTO",
    desc: "Setiap format foto (JPG, PNG, WebP, BMP, TIFF, GIF, ICO) bisa dikonversi ke semua format lainnya secara bolak-balik.",
    tools: buildImageMatrixTools(),
  },
  {
    id: "foto-to-dokumen",
    index: "02",
    title: "FOTO → DOKUMEN",
    desc: "Ubah satu atau gabungkan banyak foto sekaligus menjadi file PDF atau Word (DOCX).",
    tools: [
      { id: "img-to-pdf", name: "Foto → PDF", desc: "Konversi foto satuan menjadi dokumen PDF siap cetak.", accept: "image/*", multiple: false, badge: "POPULER", options: ["page_mode"] },
      { id: "merge-img-to-pdf", name: "Gabung Banyak Foto → PDF", desc: "Satukan puluhan foto menjadi 1 file PDF berurutan.", accept: "image/*", multiple: true, badge: "POPULER", options: ["page_mode"] },
      { id: "img-to-docx", name: "Foto → DOCX", desc: "Masukkan foto langsung ke dalam dokumen Word (.docx).", accept: "image/*", multiple: false, badge: "DOKUMEN", options: [] },
      { id: "merge-img-to-docx", name: "Gabung Banyak Foto → DOCX", desc: "Gabungkan banyak foto per halaman ke 1 file DOCX.", accept: "image/*", multiple: true, badge: "DOKUMEN", options: [] },
    ],
  },
  {
    id: "dokumen-to-foto",
    index: "03",
    title: "DOKUMEN → FOTO",
    desc: "Render halaman PDF, DOCX, PPTX, XLSX, TXT, HTML, MD, maupun RTF menjadi gambar JPG, PNG, atau WebP.",
    tools: buildDocToImageTools(),
  },
  {
    id: "dokumen-to-dokumen",
    index: "04",
    title: "DOKUMEN → DOKUMEN & PDF TOOLS",
    desc: "Kompres PDF berskala, edit PDF, serta konversi silang antar 8 format dokumen (PDF, DOCX, PPTX, XLSX, TXT, HTML, MD, RTF).",
    tools: buildDocMatrixTools(),
  },
];

/* =========================================================
   3. RENDER GRID, SEARCH & CATEGORY FILTER
   ========================================================= */
const toolsContainer = document.getElementById("tools-container");
const searchInput = document.getElementById("search-input");
const clearSearchBtn = document.getElementById("clear-search");
const categoryPills = document.getElementById("category-pills");

let activeCategory = "all";
let searchQuery = "";

function renderTools() {
  toolsContainer.innerHTML = "";
  const q = searchQuery.trim().toLowerCase();

  let renderedCount = 0;

  for (const cat of CATEGORIES) {
    if (activeCategory !== "all" && activeCategory !== cat.id) continue;

    const filteredTools = cat.tools.filter((t) => {
      if (!q) return true;
      return (
        t.name.toLowerCase().includes(q) ||
        t.desc.toLowerCase().includes(q) ||
        t.badge.toLowerCase().includes(q) ||
        cat.title.toLowerCase().includes(q)
      );
    });

    if (filteredTools.length === 0) continue;
    renderedCount += filteredTools.length;

    const section = document.createElement("section");
    section.className = "category-section";
    section.id = cat.id;

    section.innerHTML = `
      <div class="category-header">
        <div>
          <div class="category-title-wrap">
            <span class="category-index">${cat.index} //</span>
            <h2 class="category-title">${cat.title}</h2>
          </div>
          <p class="category-desc">${cat.desc}</p>
        </div>
        <span class="category-count">${filteredTools.length} TOOLS</span>
      </div>
      <div class="cards-grid"></div>
    `;

    const grid = section.querySelector(".cards-grid");
    for (const tool of filteredTools) {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "tool-card";
      card.innerHTML = `
        <div class="card-top">
          <span class="card-badge ${tool.badge === "JARANG" ? "rare" : ""}">${tool.badge}</span>
          <span class="card-arrow">↗</span>
        </div>
        <div>
          <h3 class="card-title">${tool.name}</h3>
          <p class="card-desc">${tool.desc}</p>
        </div>
      `;
      card.addEventListener("click", () => openToolModal(cat, tool));
      grid.appendChild(card);
    }

    toolsContainer.appendChild(section);
  }

  if (renderedCount === 0) {
    toolsContainer.innerHTML = `
      <div style="text-align:center; padding:60px 20px; border:1px dashed #333;">
        <p style="font-weight:700; font-size:1.05rem;">Tool tidak ditemukan</p>
        <p style="color:#9a9a9a; font-size:0.85rem; margin-top:6px;">Coba kata kunci lain seperti "pdf", "jpg", "kompres", atau "docx".</p>
      </div>
    `;
  }
}

searchInput.addEventListener("input", (e) => {
  searchQuery = e.target.value;
  clearSearchBtn.classList.toggle("hidden", !searchQuery);
  renderTools();
});

clearSearchBtn.addEventListener("click", () => {
  searchInput.value = "";
  searchQuery = "";
  clearSearchBtn.classList.add("hidden");
  renderTools();
});

categoryPills.addEventListener("click", (e) => {
  const btn = e.target.closest(".pill");
  if (!btn) return;
  categoryPills.querySelectorAll(".pill").forEach((p) => p.classList.remove("active"));
  btn.classList.add("active");
  activeCategory = btn.dataset.target;
  renderTools();
});

/* =========================================================
   4. MODAL WORKSPACE & FILE CONVERSION
   ========================================================= */
const modal = document.getElementById("tool-modal");
const modalBackdrop = document.getElementById("modal-backdrop");
const modalClose = document.getElementById("modal-close");
const modalCategory = document.getElementById("modal-category");
const modalTitle = document.getElementById("modal-title");
const modalDesc = document.getElementById("modal-desc");
const dropZone = document.getElementById("drop-zone");
const fileInput = document.getElementById("file-input");
const dropAcceptHint = document.getElementById("drop-accept-hint");
const fileListEl = document.getElementById("file-list");
const toolOptionsEl = document.getElementById("tool-options");
const resultBox = document.getElementById("result-box");
const resultStats = document.getElementById("result-stats");
const downloadBtn = document.getElementById("download-btn");
const errorBox = document.getElementById("error-box");
const convertBtn = document.getElementById("convert-btn");
const resetBtn = document.getElementById("reset-btn");

let currentTool = null;
let selectedFiles = [];
let lastBlobUrl = null;

function formatBytes(bytes) {
  if (!bytes || bytes <= 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  return `${(bytes / Math.pow(1024, i)).toFixed(i === 0 ? 0 : 2)} ${units[i]}`;
}

function openToolModal(cat, tool) {
  currentTool = tool;
  selectedFiles = [];
  clearResultAndError();

  modalCategory.textContent = `${cat.index} // ${cat.title}`;
  modalTitle.textContent = tool.name;
  modalDesc.textContent = tool.desc;

  fileInput.accept = tool.accept || "*/*";
  fileInput.multiple = Boolean(tool.multiple);
  dropAcceptHint.textContent = tool.multiple
    ? "Bisa pilih atau tarik banyak file sekaligus"
    : "Pilih atau tarik 1 file ke kotak ini";

  renderToolOptions(tool);
  renderFileList();
  modal.classList.remove("hidden");
}

function closeModal() {
  modal.classList.add("hidden");
  if (lastBlobUrl) {
    URL.revokeObjectURL(lastBlobUrl);
    lastBlobUrl = null;
  }
}

modalBackdrop.addEventListener("click", closeModal);
modalClose.addEventListener("click", closeModal);
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !modal.classList.contains("hidden")) closeModal();
});

function clearResultAndError() {
  resultBox.classList.add("hidden");
  errorBox.classList.add("hidden");
  errorBox.textContent = "";
  if (lastBlobUrl) {
    URL.revokeObjectURL(lastBlobUrl);
    lastBlobUrl = null;
  }
}

function renderToolOptions(tool) {
  const opts = tool.options || [];
  if (opts.length === 0) {
    toolOptionsEl.classList.add("hidden");
    toolOptionsEl.innerHTML = "";
    return;
  }

  toolOptionsEl.classList.remove("hidden");
  let html = "";

  if (opts.includes("pdf_scale")) {
    html += `
      <div class="option-row">
        <div class="option-label">
          <span>Skala Kompresi PDF (10% Ekstrem &ndash; 95% Ringan)</span>
          <span class="mono" id="opt-scale-val">50% (Sedang)</span>
        </div>
        <input type="range" id="opt-scale" min="10" max="95" value="50" />
      </div>
    `;
  }

  if (opts.includes("quality")) {
    html += `
      <div class="option-row">
        <div class="option-label">
          <span>Kualitas Gambar</span>
          <span class="mono" id="opt-quality-val">88%</span>
        </div>
        <input type="range" id="opt-quality" min="15" max="100" value="88" />
      </div>
    `;
  }

  if (opts.includes("resize_percent")) {
    html += `
      <div class="option-row">
        <div class="option-label">
          <span>Skala Dimensi Foto</span>
          <span class="mono" id="opt-resize-val">75%</span>
        </div>
        <input type="range" id="opt-resize" min="10" max="95" value="75" />
      </div>
    `;
  }

  if (opts.includes("dpi")) {
    html += `
      <div class="option-row">
        <div class="option-label"><span>Resolusi Render (DPI)</span></div>
        <select id="opt-dpi" class="option-select">
          <option value="100">100 DPI (Cepat &amp; Ringan)</option>
          <option value="150" selected>150 DPI (Standar Tajam)</option>
          <option value="220">220 DPI (Tinggi)</option>
          <option value="300">300 DPI (Kualitas Cetak)</option>
        </select>
      </div>
    `;
  }

  if (opts.includes("page_mode")) {
    html += `
      <div class="option-row">
        <div class="option-label"><span>Ukuran Halaman PDF</span></div>
        <select id="opt-page-mode" class="option-select">
          <option value="auto" selected>Sesuai Ukuran Asli Foto</option>
          <option value="a4">Standar Kertas A4 (Otomatis Fit)</option>
        </select>
      </div>
    `;
  }

  if (opts.includes("rotate_deg")) {
    html += `
      <div class="option-row">
        <div class="option-label"><span>Sudut Putar (Searah Jarum Jam)</span></div>
        <select id="opt-rotate" class="option-select">
          <option value="90" selected>90°</option>
          <option value="180">180°</option>
          <option value="270">270°</option>
          <option value="0">0° (Tidak diputar)</option>
        </select>
      </div>
    `;
  }

  if (opts.includes("flip_mode")) {
    html += `
      <div class="option-row">
        <div class="option-label"><span>Balik Gambar (Flip)</span></div>
        <select id="opt-flip" class="option-select">
          <option value="none" selected>Tidak dibalik</option>
          <option value="horizontal">Flip Horizontal (Cermin)</option>
          <option value="vertical">Flip Vertikal</option>
        </select>
      </div>
    `;
  }

  if (opts.includes("page_range") || opts.includes("page_range_req")) {
    const req = opts.includes("page_range_req");
    html += `
      <div class="option-row">
        <div class="option-label">
          <span>Rentang Halaman ${req ? "(Wajib)" : "(Opsional)"}</span>
          <span class="mono">contoh: 1-3,5</span>
        </div>
        <input type="text" id="opt-page-range" class="option-input" placeholder="${req ? "Misal: 2,4-6" : "Kosongkan untuk semua halaman"}" />
      </div>
    `;
  }

  if (opts.includes("watermark_text")) {
    html += `
      <div class="option-row">
        <div class="option-label"><span>Teks Watermark</span></div>
        <input type="text" id="opt-watermark" class="option-input" value="CONFIDENTIAL" placeholder="Masukkan teks watermark" />
      </div>
    `;
  }

  if (opts.includes("password")) {
    html += `
      <div class="option-row">
        <div class="option-label"><span>Password PDF</span></div>
        <input type="password" id="opt-password" class="option-input" placeholder="Masukkan password" />
      </div>
    `;
  }

  if (opts.includes("upscale")) {
    html += `
      <div class="option-row">
        <div class="option-label"><span>Skala Perbesaran HD</span></div>
        <select id="opt-upscale" class="option-select">
          <option value="2" selected>2x HD (Cepat &amp; Tajam)</option>
          <option value="3">3x Ultra HD</option>
          <option value="4">4x Maksimal</option>
        </select>
      </div>
    `;
  }

  if (opts.includes("sharpen")) {
    html += `
      <div class="option-row">
        <div class="option-label">
          <span>Tingkat Ketajaman (Sharpen)</span>
          <span class="mono" id="opt-sharpen-val">55%</span>
        </div>
        <input type="range" id="opt-sharpen" min="10" max="100" value="55" />
      </div>
    `;
  }

  toolOptionsEl.innerHTML = html;

  const sharpenSlider = document.getElementById("opt-sharpen");
  if (sharpenSlider) {
    sharpenSlider.addEventListener("input", () => {
      document.getElementById("opt-sharpen-val").textContent = `${sharpenSlider.value}%`;
    });
  }

  const scaleSlider = document.getElementById("opt-scale");
  if (scaleSlider) {
    scaleSlider.addEventListener("input", () => {
      const v = Number(scaleSlider.value);
      const label = v <= 30 ? "Ekstrem" : v <= 65 ? "Sedang" : "Ringan";
      document.getElementById("opt-scale-val").textContent = `${v}% (${label})`;
    });
  }

  const qualitySlider = document.getElementById("opt-quality");
  if (qualitySlider) {
    qualitySlider.addEventListener("input", () => {
      document.getElementById("opt-quality-val").textContent = `${qualitySlider.value}%`;
    });
  }

  const resizeSlider = document.getElementById("opt-resize");
  if (resizeSlider) {
    resizeSlider.addEventListener("input", () => {
      document.getElementById("opt-resize-val").textContent = `${resizeSlider.value}%`;
    });
  }
}

function addFiles(files) {
  clearResultAndError();
  const list = Array.from(files);
  if (!list.length) return;
  if (currentTool && currentTool.multiple) {
    selectedFiles.push(...list);
  } else {
    selectedFiles = [list[0]];
  }
  renderFileList();
}

function renderFileList() {
  if (!selectedFiles.length) {
    fileListEl.classList.add("hidden");
    fileListEl.innerHTML = "";
    convertBtn.disabled = true;
    return;
  }

  fileListEl.classList.remove("hidden");
  fileListEl.innerHTML = "";
  selectedFiles.forEach((f, idx) => {
    const item = document.createElement("div");
    item.className = "file-item";
    item.innerHTML = `
      <span style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${f.name}</span>
      <div style="display:flex; align-items:center; gap:8px; flex-shrink:0;">
        <span class="file-item-meta">${formatBytes(f.size)}</span>
        <button type="button" class="file-remove" data-idx="${idx}" title="Hapus">✕</button>
      </div>
    `;
    item.querySelector(".file-remove").addEventListener("click", () => {
      selectedFiles.splice(idx, 1);
      renderFileList();
    });
    fileListEl.appendChild(item);
  });

  convertBtn.disabled = false;
}

dropZone.addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", (e) => {
  addFiles(e.target.files);
  fileInput.value = "";
});

dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("drag-over");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("drag-over");
});

dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("drag-over");
  addFiles(e.dataTransfer.files);
});

resetBtn.addEventListener("click", () => {
  selectedFiles = [];
  clearResultAndError();
  renderFileList();
});

convertBtn.addEventListener("click", async () => {
  if (!currentTool || !selectedFiles.length) return;
  clearResultAndError();
  convertBtn.disabled = true;
  convertBtn.textContent = "MEMPROSES...";

  try {
    const fd = new FormData();
    fd.append("tool_id", currentTool.id);
    for (const f of selectedFiles) {
      fd.append("files", f);
    }

    const getVal = (id, fallback) => {
      const el = document.getElementById(id);
      return el ? el.value : fallback;
    };

    fd.append("scale", getVal("opt-scale", "50"));
    fd.append("quality", getVal("opt-quality", "88"));
    fd.append("resize_percent", getVal("opt-resize", "100"));
    fd.append("dpi", getVal("opt-dpi", "150"));
    fd.append("page_mode", getVal("opt-page-mode", "auto"));
    fd.append("rotate_deg", getVal("opt-rotate", "90"));
    fd.append("flip_mode", getVal("opt-flip", "none"));
    fd.append("page_range", getVal("opt-page-range", ""));
    fd.append("watermark_text", getVal("opt-watermark", "CONFIDENTIAL"));
    fd.append("password", getVal("opt-password", ""));
    fd.append("upscale", getVal("opt-upscale", "2"));
    fd.append("sharpen", getVal("opt-sharpen", "55"));

    const resp = await fetch("/api/convert", {
      method: "POST",
      body: fd,
    });

    if (!resp.ok) {
      let msg = "Gagal memproses file.";
      try {
        const err = await resp.json();
        msg = err.detail || msg;
      } catch (_) {}
      throw new Error(msg);
    }

    const blob = await resp.blob();
    const origSize = Number(resp.headers.get("X-Original-Size") || 0);
    const outSize = Number(resp.headers.get("X-Output-Size") || blob.size);
    const rawName = resp.headers.get("X-Output-Filename");
    const outName = rawName ? decodeURIComponent(rawName) : "hasil_konversi";

    lastBlobUrl = URL.createObjectURL(blob);
    downloadBtn.href = lastBlobUrl;
    downloadBtn.download = outName;

    let diffText = "";
    if (origSize > 0) {
      const pct = (((outSize - origSize) / origSize) * 100).toFixed(1);
      const sign = outSize <= origSize ? "" : "+";
      diffText = ` (${sign}${pct}%)`;
    }
    resultStats.textContent = `${outName} — ${formatBytes(origSize)} → ${formatBytes(outSize)}${diffText}`;
    resultBox.classList.remove("hidden");
  } catch (err) {
    errorBox.textContent = err.message || "Terjadi kesalahan saat konversi.";
    errorBox.classList.remove("hidden");
  } finally {
    convertBtn.disabled = !selectedFiles.length;
    convertBtn.textContent = "PROSES SEKARANG";
  }
});

// Initial render
renderTools();

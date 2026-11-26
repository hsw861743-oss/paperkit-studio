/* ============================================================================
 * PaperKit v3.5 Hybrid — Bespoke 3D Paper-Sculpture Diorama & Beat-Synced Engine
 * Fully preserves 100% of PaperKit v2.9 Pro (OpticalStage 3-Plane GPU Bokeh DoF,
 * Rack Focus, 4x Shutter Blur, evalBeatCam, stageSlide, ink callouts, stamp slam)
 * NEW in v3.5 Hybrid (Inspired by Stop-Motion Paper-Craft Documentary Cinema!):
 *   - `PKP.drawPaperDiorama`: Seamless alpha-matted 3D miniature paper sculpture
 *     renderer with jagged torn-paper unfold reveal, 12fps organic stop-motion
 *     micro-boil, and 2.5D parallax foreground/gold separation!
 *   - `PKP.drawTornRibbonArrow`: Thick jagged hand-torn 3D folded paper tape arrows
 *   - `PKP.drawLogicCallout`: Editorial torn-paper callout label with pin stem & dot
 *   - `PKP.drawPaperParticles`: Floating/falling torn gold coins & paper shards
 *   - `PKP.drawRollingStatCard`: Live rolling beat-synced financial stat placard
 * ============================================================================ */
(function (global) {
  "use strict";

  const W = 1920;
  const H = 1080;

  function mulberry32(seed) {
    let a = seed >>> 0;
    return function () {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const Ease = {
    clamp: (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v)),
    norm: (t, t0, t1) => Math.max(0, Math.min(1, (t - t0) / Math.max(0.0001, t1 - t0))),
    lerp: (a, b, t) => a + (b - a) * t,
    smooth: (t0, t1, t) => {
      const x = Math.max(0, Math.min(1, (t - t0) / Math.max(0.0001, t1 - t0)));
      return x * x * (3 - 2 * x);
    },
    outCubic: (x) => 1 - Math.pow(1 - Math.max(0, Math.min(1, x)), 3),
    inOutCubic: (x) => {
      const c = Math.max(0, Math.min(1, x));
      return c < 0.5 ? 4 * c * c * c : 1 - Math.pow(-2 * c + 2, 3) / 2;
    },
    outBack: (x) => {
      const c = Math.max(0, Math.min(1, x));
      const c1 = 1.70158, c3 = c1 + 1;
      return 1 + c3 * Math.pow(c - 1, 3) + c1 * Math.pow(c - 1, 2);
    },
    spring: (t, t0, k = 175, d = 15.5) => {
      const dt = t - t0;
      if (dt <= 0) return 0;
      if (dt > 4.0) return 1;
      const w0 = Math.sqrt(k);
      const z = d / (2 * w0);
      if (z < 0.999) {
        const wd = w0 * Math.sqrt(1 - z * z);
        return 1 - Math.exp(-z * w0 * dt) * (Math.cos(wd * dt) + (z / Math.sqrt(1 - z * z)) * Math.sin(wd * dt));
      }
      return 1 - Math.exp(-w0 * dt) * (1 + w0 * dt);
    },
  };

  function makeOffscreen(w, h) {
    const c = document.createElement("canvas");
    c.width = w; c.height = h;
    return c;
  }

  const Textures = {};
  const Images = {};

  function buildCharcoalBg(bw = W + 220, bh = H + 160) {
    const c = makeOffscreen(bw, bh);
    const ctx = c.getContext("2d");
    const rng = mulberry32(20261126);
    ctx.fillStyle = "#141414";
    ctx.fillRect(0, 0, bw, bh);

    for (let i = 0; i < 120; i++) {
      const cx = rng() * bw, cy = rng() * bh, rx = 160 + rng() * 480, ry = 100 + rng() * 320;
      const g = ctx.createRadialGradient(cx, cy, 10, cx, cy, Math.max(rx, ry));
      const v = rng() > 0.48 ? 38 + Math.floor(rng() * 14) : 10 + Math.floor(rng() * 8);
      g.addColorStop(0, `rgba(${v},${v},${v},0.34)`);
      g.addColorStop(1, "rgba(20,20,20,0)");
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.ellipse(cx, cy, rx, ry, rng() * Math.PI, 0, Math.PI * 2); ctx.fill();
    }
    for (let i = 0; i < 48; i++) {
      const x1 = rng() * bw, y1 = rng() * bh, ang = (rng() - 0.5) * Math.PI, len = 240 + rng() * 680;
      const x2 = x1 + Math.cos(ang) * len, y2 = y1 + Math.sin(ang) * len;
      ctx.strokeStyle = "rgba(255,250,240,0.036)"; ctx.lineWidth = 2.0;
      ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
      ctx.strokeStyle = "rgba(0,0,0,0.38)"; ctx.lineWidth = 3.0;
      ctx.beginPath(); ctx.moveTo(x1 + 2.5, y1 + 3.5); ctx.lineTo(x2 + 2.5, y2 + 3.5); ctx.stroke();
    }
    for (let layer = 0; layer < 4; layer++) {
      const baseY = bh * (0.18 + layer * 0.22);
      ctx.save();
      ctx.beginPath(); ctx.moveTo(-20, baseY);
      let x = -20;
      while (x <= bw + 20) {
        x += 22 + rng() * 34;
        ctx.lineTo(x, baseY + Math.sin(x * 0.004 + layer * 2.1) * 30 + (rng() - 0.5) * 14);
      }
      ctx.lineTo(bw + 20, bh + 20); ctx.lineTo(-20, bh + 20); ctx.closePath();
      ctx.shadowColor = "rgba(0,0,0,0.6)"; ctx.shadowBlur = 20; ctx.shadowOffsetY = -6;
      ctx.fillStyle = layer % 2 === 0 ? "rgba(28,27,26,0.44)" : "rgba(16,16,16,0.46)";
      ctx.fill();
      ctx.strokeStyle = "rgba(255,250,240,0.045)"; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.restore();
    }
    const img = ctx.getImageData(0, 0, bw, bh);
    const d = img.data;
    for (let i = 0; i < d.length; i += 4) {
      const n = (rng() - 0.5) * 15;
      d[i] = Math.max(0, Math.min(255, d[i] + n));
      d[i + 1] = Math.max(0, Math.min(255, d[i + 1] + n));
      d[i + 2] = Math.max(0, Math.min(255, d[i + 2] + n));
    }
    ctx.putImageData(img, 0, 0);
    return c;
  }

  function buildPaperTile(baseRGB, grainAmp, fiberColor, seed) {
    const S = 256, c = makeOffscreen(S, S), ctx = c.getContext("2d"), rng = mulberry32(seed);
    ctx.fillStyle = `rgb(${baseRGB[0]},${baseRGB[1]},${baseRGB[2]})`;
    ctx.fillRect(0, 0, S, S);
    for (let i = 0; i < 28; i++) {
      const x = rng() * S, y = rng() * S, r = 18 + rng() * 58;
      const g = ctx.createRadialGradient(x, y, 2, x, y, r);
      g.addColorStop(0, rng() > 0.5 ? "rgba(0,0,0,0.06)" : "rgba(255,255,255,0.07)");
      g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
    }
    const img = ctx.getImageData(0, 0, S, S), d = img.data;
    for (let i = 0; i < d.length; i += 4) {
      const n = (rng() - 0.5) * grainAmp;
      d[i] = Math.max(0, Math.min(255, d[i] + n));
      d[i + 1] = Math.max(0, Math.min(255, d[i + 1] + n));
      d[i + 2] = Math.max(0, Math.min(255, d[i + 2] + n));
    }
    ctx.putImageData(img, 0, 0);
    ctx.strokeStyle = fiberColor; ctx.lineWidth = 0.7;
    for (let i = 0; i < 160; i++) {
      const x = rng() * S, y = rng() * S, a = rng() * Math.PI * 2, l = 3 + rng() * 10;
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); ctx.stroke();
    }
    return c;
  }

  function buildHatchTile(density, cross, seed) {
    const S = 128, c = makeOffscreen(S, S), ctx = c.getContext("2d"), rng = mulberry32(seed);
    ctx.strokeStyle = "rgba(28,25,22,0.23)"; ctx.lineWidth = 1.1;
    for (let i = -S; i < S * 2; i += density) {
      ctx.beginPath(); ctx.moveTo(i + (rng() - 0.5) * 2, 0); ctx.lineTo(i - S * 0.75 + (rng() - 0.5) * 2, S); ctx.stroke();
    }
    if (cross) {
      ctx.strokeStyle = "rgba(28,25,22,0.14)";
      for (let i = -S; i < S * 2; i += density * 1.3) {
        ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i + S * 0.75, S); ctx.stroke();
      }
    }
    return c;
  }

  function buildGridTile() {
    const S = 64, c = makeOffscreen(S, S), ctx = c.getContext("2d");
    ctx.strokeStyle = "rgba(45,42,36,0.13)"; ctx.lineWidth = 1;
    ctx.strokeRect(0.5, 0.5, S - 1, S - 1);
    return c;
  }

  function initTextures(ctx) {
    if (Textures.ready) return;
    Textures.bg = buildCharcoalBg(W + 220, H + 160);
    Textures.cream = ctx.createPattern(buildPaperTile([235, 227, 212], 18, "rgba(110,98,82,0.13)", 101), "repeat");
    Textures.lightCream = ctx.createPattern(buildPaperTile([246, 241, 230], 14, "rgba(130,120,105,0.09)", 102), "repeat");
    Textures.grey = ctx.createPattern(buildPaperTile([178, 171, 160], 20, "rgba(65,60,55,0.14)", 103), "repeat");
    Textures.dark = ctx.createPattern(buildPaperTile([54, 51, 49], 18, "rgba(220,215,205,0.08)", 104), "repeat");
    Textures.charcoal = ctx.createPattern(buildPaperTile([28, 27, 26], 16, "rgba(220,215,205,0.06)", 105), "repeat");
    Textures.gold = ctx.createPattern(buildPaperTile([242, 183, 8], 22, "rgba(155,105,0,0.16)", 106), "repeat");
    Textures.crimson = ctx.createPattern(buildPaperTile([168, 36, 28], 20, "rgba(60,12,8,0.16)", 107), "repeat");
    Textures.burlap = ctx.createPattern(buildPaperTile([186, 152, 102], 26, "rgba(95,68,36,0.22)", 108), "repeat");
    Textures.hatch = ctx.createPattern(buildHatchTile(7, false, 201), "repeat");
    Textures.crossHatch = ctx.createPattern(buildHatchTile(6, true, 202), "repeat");
    Textures.grid = ctx.createPattern(buildGridTile(), "repeat");
    Textures.ready = true;
  }

  async function loadImages(manifest) {
    const entries = Object.entries(manifest);
    await Promise.all(entries.map(([key, url]) => new Promise((resolve) => {
      const img = new Image();
      img.crossOrigin = "anonymous";
      img.onload = () => { Images[key] = img; resolve(); };
      img.onerror = () => { console.warn("Optional image skipped:", url); resolve(); };
      img.src = url;
    })));
    return Images;
  }

  function tornPolygon(pts, roughness = 3.0, segLen = 13, seed = 1) {
    const rng = mulberry32(seed);
    const out = [];
    for (let i = 0; i < pts.length; i++) {
      const p0 = pts[i], p1 = pts[(i + 1) % pts.length];
      const dx = p1[0] - p0[0], dy = p1[1] - p0[1], dist = Math.hypot(dx, dy);
      const steps = Math.max(1, Math.round(dist / segLen));
      const nx = -dy / (dist || 1), ny = dx / (dist || 1);
      for (let s = 0; s < steps; s++) {
        const u = s / steps;
        const j = s === 0 ? (rng() - 0.5) * roughness * 0.5 : (rng() - 0.5) * 2 * roughness;
        out.push([p0[0] + dx * u + nx * j, p0[1] + dy * u + ny * j]);
      }
    }
    return out;
  }

  function tracePoly(ctx, pts) {
    if (!pts.length) return;
    ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    ctx.closePath();
  }

  function drawPaperPoly(ctx, pts, opts = {}) {
    const {
      fill = "cream", rough = 2.8, seg = 13, seed = 1,
      deckle = true, deckleColor = "#F5F0E4", deckleWidth = 3.0,
      shadow = true, shadowBlur = 20, shadowX = 6, shadowY = 12,
      hatch = false, grid = false, outline = "rgba(32,28,24,0.72)", outlineWidth = 1.6,
      shade = null, thickness = 0, sideColor = "#9E9689",
    } = opts;
    const poly = rough > 0 ? tornPolygon(pts, rough, seg, seed) : pts;

    if (thickness > 0) {
      ctx.save();
      if (shadow) { ctx.shadowColor = "rgba(0,0,0,0.72)"; ctx.shadowBlur = shadowBlur; ctx.shadowOffsetX = shadowX; ctx.shadowOffsetY = shadowY + thickness; }
      ctx.translate(thickness * 0.45, thickness);
      tracePoly(ctx, poly);
      ctx.fillStyle = fill === "gold" ? "#B88104" : fill === "crimson" ? "#6E1510" : fill === "burlap" ? "#7C5E34" : sideColor;
      ctx.fill();
      ctx.restore();
    }
    ctx.save();
    if (shadow && thickness === 0) { ctx.shadowColor = "rgba(0,0,0,0.68)"; ctx.shadowBlur = shadowBlur; ctx.shadowOffsetX = shadowX; ctx.shadowOffsetY = shadowY; }
    tracePoly(ctx, poly);
    if (deckle) { ctx.lineJoin = "round"; ctx.lineWidth = deckleWidth * 2; ctx.strokeStyle = deckleColor; ctx.stroke(); }
    ctx.fillStyle = Textures[fill] || fill || Textures.cream;
    ctx.fill();
    ctx.restore();

    if (hatch || shade || grid) {
      ctx.save(); tracePoly(ctx, poly); ctx.clip();
      if (grid) { ctx.fillStyle = Textures.grid; ctx.fillRect(-2500, -2500, 5000, 5000); }
      if (hatch) { ctx.fillStyle = hatch === "cross" ? Textures.crossHatch : Textures.hatch; ctx.fillRect(-2500, -2500, 5000, 5000); }
      if (shade) {
        let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
        for (const p of poly) { if (p[0] < minX) minX = p[0]; if (p[0] > maxX) maxX = p[0]; if (p[1] < minY) minY = p[1]; if (p[1] > maxY) maxY = p[1]; }
        const g = shade === "right" ? ctx.createLinearGradient(minX, 0, maxX, 0) : shade === "left" ? ctx.createLinearGradient(maxX, 0, minX, 0) : ctx.createLinearGradient(0, minY, 0, maxY);
        g.addColorStop(0, "rgba(0,0,0,0)"); g.addColorStop(1, "rgba(18,16,14,0.28)");
        ctx.fillStyle = g; ctx.fillRect(minX - 5, minY - 5, maxX - minX + 10, maxY - minY + 10);
      }
      ctx.restore();
    }
    if (outline) {
      ctx.save(); tracePoly(ctx, poly); ctx.strokeStyle = outline; ctx.lineWidth = outlineWidth; ctx.lineJoin = "round"; ctx.stroke(); ctx.restore();
    }
  }

  function drawTornRect(ctx, x, y, w, h, opts = {}) {
    drawPaperPoly(ctx, [[x, y], [x + w, y], [x + w, y + h], [x, y + h]], opts);
  }

  function drawTornBadge(ctx, cx, cy, text, opts = {}) {
    const { size = 44, fill = "gold", textColor = null, padX = 32, padY = 16, rot = 0, seed = 11, thickness = 6 } = opts;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(rot);
    ctx.font = `900 ${size}px "Noto Serif SC", "STZhongsong", "Impact", "SimHei", serif`;
    const tw = ctx.measureText(text).width;
    const bw = tw + padX * 2, bh = size + padY * 2;
    drawTornRect(ctx, -bw / 2, -bh / 2, bw, bh, {
      fill, seed, rough: 3.0, thickness, deckle: true,
      deckleColor: fill === "gold" ? "#FCE07E" : fill === "crimson" ? "#E88B82" : "#F6F1E6",
    });
    ctx.fillStyle = textColor || (fill === "dark" || fill === "charcoal" || fill === "crimson" ? "#F7F3EA" : "#181715");
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, 0, 2);
    ctx.restore();
  }

  function drawPortraitStandee(ctx, imgKey, x, y, height = 420, opts = {}) {
    const img = Images[imgKey];
    if (!img) return;
    const aspect = img.width / img.height;
    const w = height * aspect, h = height;
    const rot = opts.rot || 0, flipX = opts.flipX ? -1 : 1;
    ctx.save();
    ctx.translate(x, y); ctx.rotate(rot); ctx.scale(flipX, 1);
    ctx.shadowColor = "rgba(0,0,0,0.75)";
    ctx.shadowBlur = opts.shadowBlur || 28;
    ctx.shadowOffsetX = opts.shadowX || 10;
    ctx.shadowOffsetY = opts.shadowY || 16;
    ctx.drawImage(img, -w / 2, -h, w, h);
    if (opts.label) {
      ctx.shadowBlur = 0; ctx.shadowOffsetX = 0; ctx.shadowOffsetY = 0;
      ctx.scale(flipX, 1);
      drawTornBadge(ctx, 0, 14, opts.label, {
        size: opts.labelSize || 28, fill: opts.labelFill || "gold", padX: 20, padY: 8, thickness: 4, seed: opts.seed || 71,
      });
    }
    ctx.restore();
  }

  function drawArchivalPlate(ctx, imgKey, cx, cy, w, h, opts = {}) {
    const img = Images[imgKey];
    const seed = opts.seed || 55, rot = opts.rot || 0, crack = opts.crack || 0;
    ctx.save();
    ctx.translate(cx, cy); ctx.rotate(rot);
    drawTornRect(ctx, -w / 2, -h / 2, w, h, { fill: "cream", rough: 3.0, seed, thickness: opts.thickness !== undefined ? opts.thickness : 9, deckleWidth: 3.8 });
    if (img) {
      ctx.save();
      ctx.beginPath(); ctx.rect(-w / 2 + 14, -h / 2 + 14, w - 28, h - 28); ctx.clip();
      ctx.drawImage(img, -w / 2 + 14, -h / 2 + 14, w - 28, h - 28);
      ctx.fillStyle = Textures.hatch; ctx.globalAlpha = 0.22;
      ctx.fillRect(-w / 2 + 14, -h / 2 + 14, w - 28, h - 28);
      ctx.restore();
    }
    if (opts.caption) {
      drawTornBadge(ctx, 0, h / 2 + 10, opts.caption, { size: 28, fill: opts.captionFill || "gold", padX: 22, padY: 8, thickness: 4, seed: seed + 9 });
    }
    ctx.restore();
  }

  function drawNewsBackdrop(ctx, t, opts = {}) {
    const keys = ["news1", "news2"];
    const opacity = opts.opacity !== undefined ? opts.opacity : 0.16;
    const count = opts.count || 6;
    ctx.save();
    ctx.globalAlpha = opacity;
    const slots = [
      [250, 260, -0.14, 520], [960, 210, 0.07, 560], [1660, 270, 0.12, 520],
      [310, 770,  0.11, 500], [1010, 790,-0.08, 540], [1640, 760,-0.13, 500],
    ];
    for (let i = 0; i < Math.min(count, slots.length); i++) {
      const img = Images[keys[i % keys.length]];
      if (!img) continue;
      const [x, y, rot, sz] = slots[i];
      ctx.save();
      ctx.translate(x + Math.sin(t * 0.35 + i) * 14, y + Math.cos(t * 0.28 + i) * 10);
      ctx.rotate(rot + Math.sin(t * 0.2 + i) * 0.015);
      ctx.shadowColor = "rgba(0,0,0,0.6)"; ctx.shadowBlur = 22;
      ctx.drawImage(img, -sz / 2, -sz / 2, sz, sz);
      ctx.restore();
    }
    ctx.restore();
  }

  // ---- v2.9 Pro Beat-Synced Core APIs ----
  function evalBeatCam(lt, keyframes) {
    if (!keyframes || !keyframes.length) return { cam: { x: 0, y: 0, scale: 1, rot: 0 }, focusDepth: 1.0 };
    let x = keyframes[0].x || 0, y = keyframes[0].y || 0;
    let scale = keyframes[0].scale !== undefined ? keyframes[0].scale : 1.0;
    let rot = keyframes[0].rot || 0;
    let focusDepth = keyframes[0].focusDepth !== undefined ? keyframes[0].focusDepth : 1.0;
    for (let i = 1; i < keyframes.length; i++) {
      const prev = keyframes[i - 1], cur = keyframes[i];
      const t0 = cur.t !== undefined ? cur.t : 0, dur = cur.dur !== undefined ? cur.dur : 0.85;
      const u = Ease.inOutCubic(Ease.norm(lt, t0, t0 + dur));
      x += ((cur.x || 0) - (prev.x || 0)) * u;
      y += ((cur.y || 0) - (prev.y || 0)) * u;
      scale += ((cur.scale !== undefined ? cur.scale : 1.0) - (prev.scale !== undefined ? prev.scale : 1.0)) * u;
      rot += ((cur.rot || 0) - (prev.rot || 0)) * u;
      focusDepth += ((cur.focusDepth !== undefined ? cur.focusDepth : 1.0) - (prev.focusDepth !== undefined ? prev.focusDepth : 1.0)) * u;
    }
    x += Math.sin(lt * 0.9) * 5;
    y += Math.cos(lt * 0.72) * 3.5;
    return { cam: { x, y, scale, rot }, focusDepth };
  }

  function breathe(ctx, t, seed = 1, amp = 1.0) {
    ctx.translate(Math.sin(t * 1.6 + seed) * 2.5 * amp, Math.cos(t * 1.9 + seed * 1.3) * 3.5 * amp);
    ctx.rotate(Math.sin(t * 1.3 + seed * 2.1) * 0.009 * amp);
  }

  function stageSlide(ctx, lt, enterT, exitT, drawFn, opts = {}) {
    if (lt < enterT - 0.05) return;
    const en = Ease.spring(lt, enterT, opts.k || 165, opts.d || 15);
    const ex = exitT < 999 ? Ease.inOutCubic(Ease.norm(lt, exitT, exitT + 0.55)) : 0;
    if (ex >= 0.995) return;
    const dir = opts.dir || 1;
    const dx = (1 - Math.min(1, en)) * 110 * dir - ex * 1150 * dir;
    ctx.save();
    ctx.globalAlpha *= Ease.clamp(Math.min(1, en * 1.4) * (1 - ex));
    ctx.translate(dx, ex * 40);
    ctx.rotate(-ex * 0.06 * dir);
    drawFn(ctx, en, ex);
    ctx.restore();
  }

  function drawInkCircle(ctx, cx, cy, rx, ry, prog, opts = {}) {
    if (prog <= 0.01) return;
    const p = Ease.clamp(prog), col = opts.color || "#C62820", lw = opts.width || 8, steps = 42;
    const maxI = Math.max(2, Math.floor(steps * p));
    ctx.save();
    ctx.translate(cx, cy); ctx.rotate(opts.rot || -0.05);
    ctx.strokeStyle = col; ctx.lineWidth = lw; ctx.lineCap = "round";
    ctx.shadowColor = "rgba(0,0,0,0.4)"; ctx.shadowBlur = 8;
    ctx.beginPath();
    for (let i = 0; i <= maxI; i++) {
      const a = -Math.PI * 0.65 + (i / steps) * Math.PI * 2.18;
      const wobble = 1 + Math.sin(i * 1.9) * 0.035;
      const px = Math.cos(a) * rx * wobble, py = Math.sin(a) * ry * wobble;
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.stroke();
    ctx.restore();
  }

  function drawInkUnderline(ctx, x1, y, x2, prog, opts = {}) {
    if (prog <= 0.01) return;
    const p = Ease.outCubic(Ease.clamp(prog));
    ctx.save();
    ctx.strokeStyle = opts.color || "#F2B705"; ctx.lineWidth = opts.width || 10; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(x1, y);
    const curX = Ease.lerp(x1, x2, p);
    ctx.quadraticCurveTo((x1 + curX) * 0.5, y - 5, curX, y + 2);
    ctx.stroke();
    ctx.restore();
  }

  function drawStampSlam(ctx, cx, cy, text, lt, t0, opts = {}) {
    if (lt < t0) return;
    const dt = lt - t0, p = Ease.clamp(dt / 0.24);
    const sc = p < 1 ? Ease.lerp(1.85, 0.96, Ease.outCubic(p)) : Ease.lerp(0.96, 1.0, Ease.outCubic(Math.min(1, (dt - 0.24) / 0.18)));
    ctx.save();
    ctx.translate(cx, cy); ctx.scale(sc, sc);
    ctx.globalAlpha = Math.min(1, dt / 0.08);
    drawTornBadge(ctx, 0, 0, text, opts);
    ctx.restore();
  }

  // ============================================================================
  // NEW v3.5 Hybrid Primitives: Living 2.5D Stop-Motion Paper-Sculpture Cinema!
  // ============================================================================

  /**
   * Renders an alpha-matted bespoke 3D paper-sculpture diorama seamlessly on the charcoal stage!
   * Supports torn-paper reveal unfold + authentic 12fps stop-motion micro-boil + organic breathing!
   */
  function drawPaperDiorama(ctx, imgKey, cx, cy, w, h, lt, opts = {}) {
    const img = Images[imgKey];
    if (!img) return;
    const revealT0 = opts.revealT0 !== undefined ? opts.revealT0 : 0.05;
    const revealDur = opts.revealDur !== undefined ? opts.revealDur : 0.78;
    const rev = Ease.outCubic(Ease.norm(lt, revealT0, revealT0 + revealDur));
    if (rev <= 0.005) return;

    const dir = opts.revealDir || "up"; // "up" | "left" | "radial" | "fold"
    const seed = opts.seed || 351;
    const stopMotion = opts.stopMotion !== false;
    const boilAmp = opts.boilAmp !== undefined ? opts.boilAmp : 1.0;

    // 12fps quantized stop-motion organic paper jitter (classic handcrafted stop-motion tactility!)
    let jx = 0, jy = 0, jrot = 0, jsc = 1.0;
    if (stopMotion) {
      const qStep = Math.floor(lt * 10); // 10-12fps tactile paper boil!
      const brng = mulberry32(seed * 997 + qStep * 31);
      jx = (brng() - 0.5) * 3.0 * boilAmp;
      jy = (brng() - 0.5) * 3.0 * boilAmp;
      jrot = (brng() - 0.5) * 0.007 * boilAmp;
      jsc = 1 + (brng() - 0.5) * 0.006 * boilAmp;
    }

    // Continuous smooth documentary life motion
    const driftY = Math.sin(lt * 1.45 + seed) * 5.0;
    const driftScale = 1 + Math.sin(lt * 0.9 + seed) * 0.007;
    const extraScale = opts.scale || 1.0;
    const extraRot = opts.rot || 0;

    ctx.save();
    ctx.translate(cx + jx, cy + jy + driftY);
    ctx.rotate(extraRot + jrot);
    ctx.scale(extraScale * jsc * driftScale, extraScale * jsc * driftScale);

    // Optional soft ground shadow beneath floating sculpture
    if (opts.shadow !== false) {
      ctx.shadowColor = "rgba(0,0,0,0.72)";
      ctx.shadowBlur = opts.shadowBlur || 34;
      ctx.shadowOffsetX = 8;
      ctx.shadowOffsetY = 18;
    }

    if (dir === "fold") {
      // Pop-up book hinge fold from bottom edge!
      const sp = Ease.spring(lt, revealT0, 155, 14.5);
      const skew = (1 - Math.min(1, sp)) * 0.16;
      ctx.translate(0, h * 0.42);
      ctx.transform(1, 0, skew, Math.max(0.02, sp), 0, 0);
      ctx.drawImage(img, -w / 2, -h * 0.92, w, h);
    } else if (rev < 0.995) {
      // Jagged hand-torn paper clip reveal!
      const rng = mulberry32(seed + 77);
      ctx.beginPath();
      if (dir === "up") {
        const cutY = h / 2 - rev * (h + 30);
        ctx.moveTo(-w / 2 - 20, h / 2 + 20);
        ctx.lineTo(w / 2 + 20, h / 2 + 20);
        ctx.lineTo(w / 2 + 20, cutY);
        for (let x = w / 2 + 20; x >= -w / 2 - 20; x -= 28) {
          ctx.lineTo(x, cutY + (rng() - 0.5) * 24);
        }
        ctx.closePath();
      } else if (dir === "left") {
        const cutX = -w / 2 + rev * (w + 30);
        ctx.moveTo(-w / 2 - 20, -h / 2 - 20);
        ctx.lineTo(cutX, -h / 2 - 20);
        for (let y = -h / 2 - 20; y <= h / 2 + 20; y += 26) {
          ctx.lineTo(cutX + (rng() - 0.5) * 24, y);
        }
        ctx.lineTo(-w / 2 - 20, h / 2 + 20);
        ctx.closePath();
      } else {
        const rad = rev * Math.hypot(w, h) * 0.62;
        for (let i = 0; i <= 40; i++) {
          const a = (i / 40) * Math.PI * 2;
          const rr = rad * (0.94 + rng() * 0.12);
          const px = Math.cos(a) * rr, py = Math.sin(a) * rr;
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.closePath();
      }
      ctx.clip();
      ctx.drawImage(img, -w / 2, -h / 2, w, h);
    } else {
      ctx.drawImage(img, -w / 2, -h / 2, w, h);
    }

    ctx.restore();
  }

  /**
   * Iconic hand-torn 3D folded paper ribbon arrow (inspired by 捞金客's signature jagged yellow tape arrows!)
   */
  function drawTornRibbonArrow(ctx, pts, prog = 1, opts = {}) {
    if (prog <= 0.02 || pts.length < 2) return;
    const width = opts.width || 30;
    const fill = opts.fill || "gold";
    const seed = opts.seed || 412;

    // Sample points along polyline up to prog
    let total = 0; const lens = [0];
    for (let i = 1; i < pts.length; i++) {
      total += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
      lens.push(total);
    }
    const target = total * Ease.outCubic(Ease.clamp(prog));
    const sampled = [];
    const step = 22;
    for (let d = 0; d <= target; d += step) {
      let seg = 0;
      while (seg < lens.length - 2 && lens[seg + 1] < d) seg++;
      const f = (d - lens[seg]) / Math.max(0.0001, lens[seg + 1] - lens[seg]);
      sampled.push([
        Ease.lerp(pts[seg][0], pts[seg + 1][0], f),
        Ease.lerp(pts[seg][1], pts[seg + 1][1], f),
      ]);
    }
    if (sampled.length < 2) return;

    const leftEdge = [], rightEdge = [];
    const rng = mulberry32(seed);
    for (let i = 0; i < sampled.length; i++) {
      const pPrev = sampled[Math.max(0, i - 1)];
      const pNext = sampled[Math.min(sampled.length - 1, i + 1)];
      const dx = pNext[0] - pPrev[0], dy = pNext[1] - pPrev[1];
      const l = Math.hypot(dx, dy) || 1;
      const nx = -dy / l, ny = dx / l;
      const hw = width * 0.5 * (0.88 + rng() * 0.24);
      leftEdge.push([sampled[i][0] + nx * hw, sampled[i][1] + ny * hw]);
      rightEdge.push([sampled[i][0] - nx * hw, sampled[i][1] - ny * hw]);
    }

    const last = sampled[sampled.length - 1];
    const prev = sampled[sampled.length - 2];
    const ang = Math.atan2(last[1] - prev[1], last[0] - prev[0]);
    const headLen = width * 1.45, headW = width * 1.15;
    const hx = last[0] + Math.cos(ang) * headLen;
    const hy = last[1] + Math.sin(ang) * headLen;
    const nx = -Math.sin(ang), ny = Math.cos(ang);

    const ribbonPoly = [
      ...leftEdge,
      [last[0] + nx * headW, last[1] + ny * headW],
      [hx, hy],
      [last[0] - nx * headW, last[1] - ny * headW],
      ...rightEdge.reverse(),
    ];

    drawPaperPoly(ctx, ribbonPoly, {
      fill, rough: 1.4, seg: 18, seed: seed + 5, thickness: 6,
      deckle: true, deckleColor: fill === "gold" ? "#FFF2B2" : "#F5B8B2", deckleWidth: 2.5,
      outline: "#1B1916", outlineWidth: 2.2,
    });
  }

  /**
   * Iconic editorial torn-paper callout label with crisp dotted pointer pin to a feature on the 3D sculpture!
   */
  function drawLogicCallout(ctx, x, y, text, lt, t0, opts = {}) {
    if (lt < t0) return;
    const sp = Ease.spring(lt, t0, 185, 14.5);
    const fill = opts.fill || "gold";
    const pinTo = opts.pinTo || null; // [px, py]

    if (pinTo) {
      const lp = Ease.outCubic(Ease.norm(lt, t0, t0 + 0.35));
      const ex = Ease.lerp(x, pinTo[0], lp), ey = Ease.lerp(y, pinTo[1], lp);
      ctx.save();
      ctx.strokeStyle = fill === "crimson" ? "#E85A50" : "#F2B705";
      ctx.lineWidth = 4; ctx.setLineDash([8, 6]);
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(ex, ey); ctx.stroke();
      ctx.setLineDash([]);
      if (lp > 0.7) {
        ctx.fillStyle = "#F7F3EA"; ctx.strokeStyle = "#181715"; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.arc(pinTo[0], pinTo[1], 8, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      }
      ctx.restore();
    }

    popScale(ctx, x, y, sp, (c) => {
      drawTornBadge(c, 0, 0, text, {
        size: opts.size || 34, fill, padX: opts.padX || 24, padY: opts.padY || 11,
        rot: opts.rot || 0, seed: opts.seed || 91, thickness: 5,
      });
    });
  }

  /**
   * Animated drifting/falling paper-craft coins & torn gold sparks for organic tabletop life!
   */
  function drawPaperParticles(ctx, t, opts = {}) {
    const count = opts.count || 14;
    const mode = opts.mode || "float"; // "float" | "fall" | "rise"
    const seed = opts.seed || 888;
    const rng = mulberry32(seed);
    ctx.save();
    for (let i = 0; i < count; i++) {
      const bx = rng() * W;
      const by = rng() * H;
      const sp = 28 + rng() * 55;
      const sz = 8 + rng() * 14;
      const isGold = rng() > 0.35;
      let px = bx + Math.sin(t * 1.2 + i * 2.1) * 28;
      let py = by;
      if (mode === "fall") py = ((by + t * sp * 2.4) % (H + 120)) - 60;
      else if (mode === "rise") py = H - (((by + t * sp * 1.8) % (H + 120)) - 60);
      else py = by + Math.cos(t * 1.1 + i * 1.7) * 22;

      ctx.save();
      ctx.translate(px, py);
      ctx.rotate(t * (0.8 + rng()) * (i % 2 ? 1 : -1) + i);
      ctx.globalAlpha = 0.42 + rng() * 0.35;
      ctx.fillStyle = isGold ? "#F2B705" : "#EFE9DB";
      ctx.strokeStyle = "#1E1C1A"; ctx.lineWidth = 1.5;
      if (i % 3 === 0) {
        ctx.beginPath(); ctx.arc(0, 0, sz * 0.75, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      } else {
        ctx.beginPath();
        ctx.moveTo(-sz, -sz * 0.5); ctx.lineTo(sz * 0.8, -sz * 0.7);
        ctx.lineTo(sz, sz * 0.6); ctx.lineTo(-sz * 0.7, sz * 0.8);
        ctx.closePath(); ctx.fill(); ctx.stroke();
      }
      ctx.restore();
    }
    ctx.restore();
  }

  /**
   * Live rolling beat-synced stat box (black charcoal card + glowing gold/crimson value)
   */
  function drawRollingStatCard(ctx, cx, cy, lt, t0, opts = {}) {
    if (lt < t0) return;
    const sp = Ease.spring(lt, t0, 175, 14.5);
    const u = Ease.outCubic(Ease.norm(lt, t0 + 0.08, t0 + (opts.rollDur || 1.1)));
    const val = Ease.lerp(opts.from || 0, opts.to || 100, u);
    const fmt = opts.format ? opts.format(val, u) : Math.round(val).toString();

    popScale(ctx, cx, cy, sp, (c) => {
      const bw = opts.w || 420, bh = opts.h || 168;
      drawTornRect(c, -bw / 2, -bh / 2, bw, bh, { fill: opts.fill || "dark", thickness: 8, seed: opts.seed || 777 });
      if (opts.label) {
        c.fillStyle = opts.labelColor || (opts.fill === "gold" || opts.fill === "cream" ? "#181715" : "#E8DFC8");
        c.font = '700 26px "Noto Serif SC", serif';
        c.textAlign = "center"; c.textBaseline = "middle";
        c.fillText(opts.label, 0, -bh * 0.28);
      }
      c.fillStyle = opts.valColor || "#F2B705";
      c.font = `900 ${opts.valSize || 66}px "Impact", "Noto Serif SC", sans-serif`;
      c.textAlign = "center"; c.textBaseline = "middle";
      c.fillText(fmt, 0, bh * 0.14);
    }, opts.rot || 0);
  }

  function foldUp(ctx, ax, ay, prog, drawFn, opts = {}) {
    if (prog <= 0.005) return;
    const p = Ease.clamp(prog, 0, 1.15);
    const skew = (1 - Math.min(1, p)) * (opts.skewDir || 0.22);
    ctx.save();
    ctx.translate(ax, ay);
    if (opts.groundShadow !== false) {
      ctx.fillStyle = `rgba(0,0,0,${0.38 * Math.min(1, p)})`;
      ctx.beginPath(); ctx.ellipse(0, 8, (opts.shadowW || 175) * Math.min(1, p), 16, 0, 0, Math.PI * 2); ctx.fill();
    }
    ctx.transform(1, 0, skew, Math.max(0.02, p), 0, 0);
    drawFn(ctx);
    ctx.restore();
  }

  function popScale(ctx, cx, cy, prog, drawFn, rot = 0) {
    if (prog <= 0.005) return;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(rot + (1 - Math.min(1, prog)) * 0.10);
    ctx.scale(Math.max(0.01, prog), Math.max(0.01, prog));
    drawFn(ctx);
    ctx.restore();
  }

  function drawChip(ctx, x, y, r = 46, sym = "$", rot = 0, opts = {}) {
    const fill = opts.fill || "gold";
    ctx.save();
    ctx.translate(x, y); ctx.rotate(rot);
    ctx.shadowColor = "rgba(0,0,0,0.58)"; ctx.shadowBlur = 16; ctx.shadowOffsetY = 8;
    ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2);
    ctx.fillStyle = Textures[fill] || fill; ctx.fill();
    ctx.lineWidth = 5; ctx.strokeStyle = "#F5F0E4"; ctx.stroke();
    ctx.lineWidth = 2.5; ctx.strokeStyle = "#1E1C1A"; ctx.stroke();
    ctx.shadowBlur = 0;
    ctx.strokeStyle = fill === "gold" ? "#7C5200" : "#8E1D15";
    ctx.lineWidth = 4; ctx.setLineDash([10, 8]);
    ctx.beginPath(); ctx.arc(0, 0, r * 0.76, 0, Math.PI * 2); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = fill === "crimson" || fill === "dark" ? "#F7F3EA" : "#181715";
    let fs = Math.round(r * 0.96);
    ctx.font = `900 ${fs}px "Impact", Georgia, serif`;
    const mw = ctx.measureText(sym).width;
    if (mw > r * 1.42) {
      fs = Math.max(16, Math.floor(fs * ((r * 1.42) / mw)));
      ctx.font = `900 ${fs}px "Impact", Georgia, serif`;
    }
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(sym, 0, 3);
    ctx.restore();
  }

  function drawArrow(ctx, pts, prog = 1, opts = {}) {
    if (prog <= 0.01 || pts.length < 2) return;
    const col = opts.color || "#F2B705", lw = opts.width || 11;
    let total = 0; const lens = [0];
    for (let i = 1; i < pts.length; i++) {
      total += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
      lens.push(total);
    }
    const target = total * Ease.clamp(prog);
    ctx.save();
    ctx.shadowColor = "rgba(0,0,0,0.5)"; ctx.shadowBlur = 10; ctx.shadowOffsetY = 5;
    ctx.strokeStyle = col; ctx.lineWidth = lw; ctx.lineCap = "round"; ctx.lineJoin = "round";
    if (opts.dashed) ctx.setLineDash([18, 12]);
    ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
    let tx = pts[0][0], ty = pts[0][1], ta = 0;
    for (let i = 1; i < pts.length; i++) {
      if (lens[i] <= target) {
        ctx.lineTo(pts[i][0], pts[i][1]); tx = pts[i][0]; ty = pts[i][1];
        ta = Math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0]);
      } else {
        const f = (target - lens[i - 1]) / Math.max(0.0001, lens[i] - lens[i - 1]);
        tx = Ease.lerp(pts[i - 1][0], pts[i][0], f); ty = Ease.lerp(pts[i - 1][1], pts[i][1], f);
        ta = Math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0]);
        ctx.lineTo(tx, ty); break;
      }
    }
    ctx.stroke();
    if (opts.head !== false && prog > 0.12) {
      ctx.setLineDash([]);
      const hs = opts.headSize || lw * 2.1;
      ctx.translate(tx, ty); ctx.rotate(ta); ctx.fillStyle = col;
      ctx.beginPath(); ctx.moveTo(hs * 0.5, 0); ctx.lineTo(-hs * 0.7, -hs * 0.55); ctx.lineTo(-hs * 0.42, 0); ctx.lineTo(-hs * 0.7, hs * 0.55); ctx.closePath(); ctx.fill();
    }
    ctx.restore();
  }

  function drawTransition(ctx, prog, modeIdx = 0, seed = 91) {
    if (prog >= 0.999) return;
    const e = Ease.inOutCubic(prog);
    const mode = modeIdx % 3;
    ctx.save();
    if (mode === 0) {
      const gap = e * (W * 0.60);
      for (const s of [-1, 1]) {
        const rng = mulberry32(seed + (s > 0 ? 11 : 0));
        const ex = W / 2 + s * gap;
        ctx.save(); ctx.beginPath();
        ctx.moveTo(s < 0 ? 0 : W, 0); ctx.lineTo(ex, 0);
        for (let y = 0; y <= H; y += 24) ctx.lineTo(ex + (rng() - 0.5) * 32, y);
        ctx.lineTo(s < 0 ? 0 : W, H); ctx.closePath();
        ctx.shadowColor = "rgba(0,0,0,0.7)"; ctx.shadowBlur = 24;
        ctx.fillStyle = "#161616"; ctx.fill();
        ctx.strokeStyle = "#EFE9DB"; ctx.lineWidth = 10; ctx.stroke();
        ctx.restore();
      }
    } else if (mode === 1) {
      const shift = e * (W + H * 0.65);
      const rng = mulberry32(seed + 33);
      ctx.beginPath(); ctx.moveTo(-220 + shift, -40);
      for (let i = 0; i <= 48; i++) {
        const u = i / 48;
        ctx.lineTo(-220 + shift - u * 420 + (rng() - 0.5) * 32, -40 + u * (H + 80));
      }
      ctx.lineTo(W + 300, H + 40); ctx.lineTo(W + 300, -40); ctx.closePath();
      ctx.shadowColor = "rgba(0,0,0,0.75)"; ctx.shadowBlur = 28;
      ctx.fillStyle = "#151515"; ctx.fill();
      ctx.strokeStyle = "#EFE9DB"; ctx.lineWidth = 14; ctx.stroke();
    } else {
      const cutY = H * (1 - e);
      const rng = mulberry32(seed + 55);
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(W, 0); ctx.lineTo(W, cutY);
      for (let x = W; x >= 0; x -= 26) ctx.lineTo(x, cutY + (rng() - 0.5) * 26);
      ctx.closePath();
      ctx.shadowColor = "rgba(0,0,0,0.75)"; ctx.shadowBlur = 30;
      ctx.fillStyle = Textures.cream; ctx.fill();
    }
    ctx.restore();
  }

  class OpticalStage {
    constructor(outCanvas) {
      this.out = outCanvas;
      this.octx = outCanvas.getContext("2d", { alpha: false });
      this.farC = makeOffscreen(W, H); this.farCtx = this.farC.getContext("2d");
      this.midC = makeOffscreen(W, H); this.midCtx = this.midC.getContext("2d");
      this.fgC  = makeOffscreen(W, H); this.fgCtx  = this.fgC.getContext("2d");
      this.subC = makeOffscreen(W, H); this.subCtx = this.subC.getContext("2d", { alpha: false });
      initTextures(this.octx);
    }

    _drawSubframe(targetCtx, t, sceneDrawFn) {
      const cfg = sceneDrawFn({ far: this.farCtx, mid: this.midCtx, fg: this.fgCtx }, t, true) || {};
      const cam = cfg.cam || { x: 0, y: 0, scale: 1, rot: 0 };
      const focusDepth = cfg.focusDepth !== undefined ? cfg.focusDepth : 1.0;
      const aperture = cfg.aperture !== undefined ? cfg.aperture : 9.0;

      const bx = -110 + cam.x * 0.22 + Math.sin(t * 0.16) * 18;
      const by = -80 + cam.y * 0.22 + Math.cos(t * 0.12) * 12;
      targetCtx.drawImage(Textures.bg, bx, by);

      const planes = [
        { c: this.farC, ctx: this.farCtx, depth: 0.44, draw: cfg.drawFar },
        { c: this.midC, ctx: this.midCtx, depth: 1.00, draw: cfg.drawMid },
        { c: this.fgC,  ctx: this.fgCtx,  depth: 1.44, draw: cfg.drawFg  },
      ];

      for (const pl of planes) {
        if (!pl.draw) continue;
        pl.ctx.clearRect(0, 0, W, H);
        pl.ctx.save();
        const s = 1 + (cam.scale - 1) * pl.depth;
        pl.ctx.translate(W / 2 + cam.x * pl.depth, H / 2 + cam.y * pl.depth);
        pl.ctx.rotate((cam.rot || 0) * pl.depth);
        pl.ctx.scale(s, s);
        pl.ctx.translate(-W / 2, -H / 2);
        pl.draw(pl.ctx);
        pl.ctx.restore();

        const blurPx = Math.min(18, Math.max(0, Math.abs(pl.depth - focusDepth) * aperture - 0.6));
        targetCtx.save();
        if (blurPx > 0.35) targetCtx.filter = `blur(${blurPx.toFixed(2)}px)`;
        targetCtx.drawImage(pl.c, 0, 0);
        targetCtx.restore();
      }

      const spX = cfg.spotX !== undefined ? cfg.spotX : 960;
      const spY = cfg.spotY !== undefined ? cfg.spotY : 440;
      const g = targetCtx.createRadialGradient(spX, spY, 95, spX, spY, W * 0.66);
      g.addColorStop(0, `rgba(255,244,218,${cfg.spotIntensity !== undefined ? cfg.spotIntensity : 0.085})`);
      g.addColorStop(0.55, "rgba(20,20,20,0)");
      g.addColorStop(1, "rgba(0,0,0,0.52)");
      targetCtx.fillStyle = g;
      targetCtx.fillRect(0, 0, W, H);
      return cfg;
    }

    renderFrame(t, sceneDrawFn, opts = {}) {
      const fps = opts.fps || 30;
      const probe = sceneDrawFn({ far: this.farCtx, mid: this.midCtx, fg: this.fgCtx }, t, true) || {};
      const samples = opts.forceSamples || (probe.fastMotion ? 4 : 1);
      const shutter = probe.shutter !== undefined ? probe.shutter : 0.62;
      const dt = 1.0 / fps;
      if (samples <= 1) {
        this._drawSubframe(this.octx, t, sceneDrawFn);
      } else {
        for (let s = 0; s < samples; s++) {
          const frac = (s + 0.5) / samples;
          const ts = t - shutter * dt * (1.0 - frac);
          this._drawSubframe(this.subCtx, ts, sceneDrawFn);
          this.octx.save();
          this.octx.globalAlpha = 1.0 / (s + 1);
          this.octx.drawImage(this.subC, 0, 0);
          this.octx.restore();
        }
      }
      return probe;
    }
  }

  function drawSubtitle(ctx, text) {
    if (!text) return;
    ctx.save();
    let fs = 44;
    ctx.font = `700 ${fs}px "Noto Serif SC", "STZhongsong", "SimHei", serif`;
    let tw = ctx.measureText(text).width;
    if (tw > W - 210) {
      fs = Math.floor(fs * ((W - 210) / tw));
      ctx.font = `700 ${fs}px "Noto Serif SC", "STZhongsong", "SimHei", serif`;
      tw = ctx.measureText(text).width;
    }
    const bw = tw + 66, bh = fs + 28, cx = W / 2, cy = 972;
    ctx.shadowColor = "rgba(0,0,0,0.65)"; ctx.shadowBlur = 18;
    ctx.fillStyle = "rgba(12, 12, 12, 0.86)";
    ctx.beginPath(); ctx.roundRect(cx - bw / 2, cy - bh / 2, bw, bh, 11); ctx.fill();
    ctx.shadowBlur = 2;
    ctx.fillStyle = "#F7F3EA";
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(text, cx, cy + 2);
    ctx.restore();
  }

  function drawFilmDust(ctx, t) {
    const rng = mulberry32(Math.floor(t * 8) * 4409 + 71);
    ctx.save();
    ctx.fillStyle = "rgba(255,248,232,0.032)";
    for (let i = 0; i < 48; i++) ctx.fillRect(rng() * W, rng() * H, 1 + rng() * 1.8, 1 + rng() * 1.8);
    ctx.restore();
  }

  global.PKP = {
    W, H, Ease, Textures, Images, mulberry32,
    initTextures, loadImages,
    drawPaperPoly, drawTornRect, drawTornBadge,
    drawPortraitStandee, drawArchivalPlate, drawNewsBackdrop,
    evalBeatCam, breathe, stageSlide, drawInkCircle, drawInkUnderline, drawStampSlam,
    // NEW v3.5 Hybrid APIs!
    drawPaperDiorama, drawTornRibbonArrow, drawLogicCallout, drawPaperParticles, drawRollingStatCard,
    foldUp, popScale, drawChip, drawArrow, drawTransition,
    OpticalStage, drawSubtitle, drawFilmDust,
  };
})(window);

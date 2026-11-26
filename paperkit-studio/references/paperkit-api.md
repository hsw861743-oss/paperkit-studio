# PaperKit Engine API Reference (`v3.5 Hybrid` & `v2.9 Pro`)

Both `engine/paperkit_v35hybrid.js` and `engine/paperkit_v29pro.js` expose `window.PKP`. `v3.5 Hybrid` is 100% backward-compatible with `v2.9 Pro`.

## 1. Stage & Scene Return Contract
Every scene function receives `(layers, t, lt, dur, beats, beatEnds)` and returns:
```js
return {
  cam: bc.cam,               // { x, y, scale, rot } from PKP.evalBeatCam
  focusDepth: bc.focusDepth, // 0.44 = Far, 1.00 = Mid, 1.44 = Fg (Rack Focus!)
  aperture: 9.0,             // Bokeh strength (0..12)
  fastMotion: false,         // true activates 4x GPU shutter motion blur
  drawFar: (ctx) => { ... },
  drawMid: (ctx) => { ... },
  drawFg:  (ctx) => { ... },
};
```

## 2. Beat-Synced Camera & Life Motion (`v2.9 Pro` + `v3.5 Hybrid`)
- `PKP.evalBeatCam(lt, [{ t, x, y, scale, rot, focusDepth, dur }, ...])` — Smoothly springs camera + focusDepth on every spoken beat with continuous subtle documentary breathing.
- `PKP.breathe(ctx, t, seed, amp)` — Gentle organic paper-puppet micro-life transform.
- `PKP.stageSlide(ctx, lt, enterT, exitT, drawFn, { dir })` — Clean mid-scene Act A -> Act B handoff.
- `PKP.foldUp(ctx, ax, ay, springProg, drawFn, { shadowW })` — Pop-up book bottom-hinge unfold.
- `PKP.popScale(ctx, cx, cy, springProg, drawFn, rot)` — Spring pop-in scale.

## 3. v3.5 Hybrid Signature Cinema Primitives
- `PKP.drawPaperDiorama(ctx, imgKey, cx, cy, w, h, lt, { revealT0, revealDur, revealDir, seed, stopMotion, boilAmp, shadow })`
  - Renders alpha-matted 3D miniature paper sculptures seamlessly on the charcoal tabletop with jagged torn-paper reveal (`"up" | "left" | "radial" | "fold"`) and authentic 10fps stop-motion micro-boil.
  - Pair `*_cut` on `drawMid` with `*_gold` on `drawFg` (`globalAlpha ~ 0.25`) for 2.5D selective mustard-gold parallax.
- `PKP.drawTornRibbonArrow(ctx, pts, prog, { fill: "gold"|"crimson", width: 28, seed })`
  - Thick 3D folded hand-torn paper tape arrows with deckled edges and drop shadows.
- `PKP.drawLogicCallout(ctx, x, y, text, lt, t0, { size, fill, rot, pinTo: [px, py], seed })`
  - Editorial torn-paper label with optional dashed pointer pin & dot landing directly on a sculpture detail.
- `PKP.drawRollingStatCard(ctx, cx, cy, lt, t0, { from, to, rollDur, w, h, fill, label, format, valColor, valSize, seed })`
  - Live rolling beat-synced financial stat placard (automatically switches label ink dark on `"gold"` / `"cream"` cards).
- `PKP.drawPaperParticles(ctx, t, { count, mode: "float"|"fall"|"rise", seed })`
  - Drifting/falling miniature paper coins & torn shards.

## 4. Paper Cutout, Portrait, Plate & Kinetic Callout Primitives
- `PKP.drawPaperPoly(ctx, pts, { fill, rough, thickness, hatch, grid, shade, seed })`
  - Texture fills: `"cream"`, `"lightCream"`, `"grey"`, `"dark"`, `"charcoal"`, `"gold"`, `"crimson"`, `"burlap"`.
- `PKP.drawTornRect(ctx, x, y, w, h, opts)` & `PKP.drawTornBadge(ctx, cx, cy, text, { size, fill, padX, padY, rot, seed })`
- `PKP.drawPortraitStandee(ctx, imgKey, x, y, height, { rot, label, labelSize, labelFill, seed })`
- `PKP.drawArchivalPlate(ctx, imgKey, cx, cy, w, h, { rot, crack, tape, caption, seed })`
- `PKP.drawNewsBackdrop(ctx, t, { opacity, count })`
- `PKP.drawChip(ctx, x, y, r, sym, rot, { fill })` (auto-fits multi-character labels!)
- `PKP.drawInkCircle(ctx, cx, cy, rx, ry, prog, { color, width })`
- `PKP.drawInkUnderline(ctx, x1, y, x2, prog, { color, width })`
- `PKP.drawStampSlam(ctx, cx, cy, text, lt, t0, opts)`
- `PKP.drawArrow(ctx, pts, prog, { color, width, dashed, headSize })`

## 5. Assets Manifest Schema (`assets_manifest.json`)
```json
{
  "portraits": [
    { "key": "hero_a", "wiki": "Jensen Huang", "commons": "Jensen Huang portrait" }
  ],
  "plates": [
    { "key": "nasdaq", "wiki": "Nasdaq MarketSite", "commons": "Nasdaq MarketSite Times Square" }
  ],
  "dioramas": [
    { "src": "assets/raw/diorama_01.jpg", "stem": "diorama_01", "top_safe": true }
  ],
  "newspapers": [
    {
      "file": "news_1.jpg",
      "masthead": "WALL STREET LEDGER • NY",
      "date": "NOVEMBER 2026",
      "h1": "HISTORIC MARKET REVERSAL!",
      "h2": "Subhead summary",
      "h3": "KEY METRIC",
      "paragraphs": ["FULL UPPERCASE ARCHIVAL BODY COPY..."]
    }
  ]
}
```

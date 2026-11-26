/* Starter PaperKit v3.5 Hybrid Beat-Synced Scene Example */
(function (global) {
  "use strict";
  const E = PKP.Ease;
  const SCENES = (global.EPISODE_SCENES = {});

  SCENES.s01 = (layers, t, lt, dur, beats) => {
    const [b0 = 0.2, b1 = dur * 0.34, b2 = dur * 0.67] = beats;
    const bc = PKP.evalBeatCam(lt, [
      { t: 0,  x: 45,  y: 12, scale: 0.96, rot: -0.006, focusDepth: 1.00 },
      { t: b1, x: -35, y: 0,  scale: 1.04, rot: 0.005,  focusDepth: 1.00, dur: 0.75 },
      { t: b2, x: 0,   y: -6, scale: 1.08, rot: 0,      focusDepth: 1.44, dur: 0.72 },
    ]);

    return {
      cam: bc.cam, focusDepth: bc.focusDepth, aperture: 9.5,
      drawFar: (ctx) => {
        PKP.drawNewsBackdrop(ctx, t, { opacity: 0.18 });
        PKP.drawPaperParticles(ctx, t, { count: 14, mode: "rise", seed: 101 });
      },
      drawMid: (ctx) => {
        PKP.drawLogicCallout(ctx, 480, 210, "Beat 0：开场悬念引入", lt, b0, { size: 36, fill: "gold", seed: 101 });
        if (lt >= b1) {
          PKP.drawTornRibbonArrow(ctx, [[360, 680], [680, 520], [1040, 380]], E.norm(lt, b1, b1 + 1.0), { fill: "gold", width: 28, seed: 112 });
          PKP.drawRollingStatCard(ctx, 1380, 380, lt, b1 + 0.2, {
            from: 0, to: 98, rollDur: 1.1, w: 420, h: 175,
            label: "Beat 1：关键数据实时滚动", format: (v) => `${Math.round(v)}%`, valColor: "#F2B705", seed: 115,
          });
        }
      },
      drawFg: (ctx) => {
        if (lt >= b2) {
          PKP.drawStampSlam(ctx, 960, 640, "Beat 2：前景拉焦核心结论！", lt, b2 + 0.2, {
            size: 48, fill: "crimson", rot: -0.025, padX: 34, padY: 14, seed: 129,
          });
        }
      },
    };
  };
})(window);

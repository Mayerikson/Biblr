// Production entrypoint: scheduled events only; no fetch/HTTP handler.
// Deploy only with a privately populated Wrangler config and no public routes.
import { collectWindow } from "./window.mjs";

export default {
  async scheduled(controller, env) {
    if (typeof controller?.noRetry === "function") controller.noRetry();
    if (!["pilot", "window"].includes(env?.WINDOW_PHASE)) return;
    const status = await collectWindow(controller, env, {
      phase: env.WINDOW_PHASE,
      transport: (url, options) => fetch(url, options),
    });
    // Only bounded protocol status, not RSS contents, URLs or private IDs.
    console.info("rss-window", status);
  },
};

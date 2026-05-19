import { getMe } from "./services/api";
import { getRuntimeConfig, getSession } from "./utils/storage";
import { updateSession } from "./utils/session";
import type { AuthTokenBundle, RuntimeConfig } from "./types/models";

interface MiniappGlobalData {
  session: AuthTokenBundle | null;
  runtimeConfig: RuntimeConfig;
}

App({
  globalData: {
    session: null,
    runtimeConfig: getRuntimeConfig(),
  } as MiniappGlobalData,

  onLaunch() {
    this.globalData.runtimeConfig = getRuntimeConfig();
    this.globalData.session = getSession();
    this.hydrateSession();
  },

  setSession(session: AuthTokenBundle | null) {
    this.globalData.session = session;
  },

  setRuntimeConfig(config: RuntimeConfig) {
    this.globalData.runtimeConfig = config;
  },

  async hydrateSession() {
    if (!this.globalData.session) {
      return;
    }
    try {
      const session = await getMe();
      updateSession(session);
    } catch {
      // Ignore bootstrap failures and let per-page requests handle redirects.
    }
  },
});

/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_SHOWCASE?: string
  readonly VITE_BASE?: string
  readonly VITE_MARKET_TARGET?: string
  readonly VITE_AI_TARGET?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}

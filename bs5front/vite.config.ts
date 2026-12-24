import { defineConfig } from 'vite'
import react, { reactCompilerPreset } from '@vitejs/plugin-react'
import babel from '@rolldown/plugin-babel'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    babel({ presets: [reactCompilerPreset()] })
  ],
    server: {
    port: 3002,
    proxy: {
      "/celery/api/": {
        target: "http://localhost:8000",
        changeOrigin: true,
        secure: false,
      },
      "/static": {
        target: "http://localhost:8000",
        changeOrigin: true,
        secure: false,
      },
    },
  },
  build: {
    sourcemap: true,
    manifest: true,
    outDir: "build/static/",
    rollupOptions: {
      output: {
        // this is to make sure our static files are in the write place when we build
        assetFileNames: (assetInfo) => {
          let extType = assetInfo?.name?.split(".").at(1);
          if (extType){
            if (/png|jpe?g|svg|gif|tiff|bmp|ico/i.test(extType)) {
              extType = "img";
            }
          }
          // fake the path, we copy them over properly later
          return `static/celeryanalytics/static/${extType}/[name]-[hash][extname]`;
        },
        manualChunks(id) {
          // split vendor libs out of the main bundle
          if (id.includes("react-query")) {
            return "@app-libs";
          }
          if (id.includes("react-bootstrap") || id.includes("bootstrap")) {
            return "@bootstrap-libs";
          }
          if (id.includes("i18next")) {
            return "@lang-libs";
          }
        },
      },
    },
  }
})

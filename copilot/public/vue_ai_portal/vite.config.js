import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue()],
  define: {
    // Completely replace process with a minimal object
    'process.env.NODE_ENV': '"production"',
    'process.env': '{}',
    'process.platform': '"browser"',
    'process.version': '"browser"',
    'process.versions': '{}',
    'process.browser': 'true',
    'process': '{"env":{"NODE_ENV":"production"},"platform":"browser","version":"browser","versions":{},"browser":true}',
    global: 'globalThis',
    __VUE_OPTIONS_API__: true,
    __VUE_PROD_DEVTOOLS__: false,
    __VUE_PROD_HYDRATION_MISMATCH_DETAILS__: false,
  },
  build: {
    outDir: path.resolve(__dirname, '../vue_build'), // outputs to copilot/public/vue_build
    emptyOutDir: true,
    target: 'es2015', // Better browser compatibility
    lib: {
      entry: path.resolve(__dirname, 'src/main.js'),
      name: 'CopilotVue',           // window.CopilotVue
      formats: ['iife'],           // single browser-ready bundle
      fileName: () => 'copilot_vue.iife.js', // stable filename (no hashes)
    },
    rollupOptions: {
      external: ['frappe'],
      output: {
        globals: {
          frappe: 'frappe'
        },
        assetFileNames: (assetInfo) => {
          if (assetInfo.name && assetInfo.name.endsWith('.css')) return 'copilot_vue.css'
          return 'assets/[name][extname]'
        },
      },
    },
  },
})

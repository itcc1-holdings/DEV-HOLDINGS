import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'

// CREDIT: https://github.com/vitejs/vite/discussions/1736#discussioncomment-3155016
const libs: Record<string, { entry: string }> = {
  core: {
    entry: './src/index.ts',
  },
  backend: {
    entry: './src/backend.ts',
  },
}
const LIB = process.env.LIB ?? 'core'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  return {
    define: {
      'process.env.NODE_ENV': JSON.stringify(env.NODE_ENV),
    },
    plugins: [vue()],
    resolve: {
      alias: {
        '@/': new URL('./src/', import.meta.url).pathname,
      },
    },
    build: {
      outDir: '../static/dist',
      emptyOutDir: false,
      minify: mode == 'development' ? false : true,
      lib: {
        entry: libs[LIB]?.entry ?? libs.core,
        fileName: (format, entryName) => entryName + '.js',
        formats: ['iife'],
        name: 'cloud_link',
      },
    },
  }
})

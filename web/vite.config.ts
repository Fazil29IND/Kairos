import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

const proxy = { '/api': 'http://127.0.0.1:3001' }
export default defineConfig({
    plugins: [react(), tailwindcss()],
    build: { assetsInlineLimit: 0 },
    server: { proxy },
    preview: { proxy },
})

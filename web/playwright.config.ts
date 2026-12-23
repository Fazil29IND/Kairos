import { defineConfig } from '@playwright/test'

export default defineConfig({
    testDir: 'tests',
    workers: 1,
    use: {
        baseURL: 'http://127.0.0.1:3001',
        channel: process.env.BROWSER_CHANNEL || 'chrome',
        reducedMotion: 'reduce',
    },
    webServer: {
        command: 'cargo run --locked --bin server',
        cwd: '..',
        url: 'http://127.0.0.1:3001/api/health',
        reuseExistingServer: !process.env.CI,
        timeout: 180000,
    },
})

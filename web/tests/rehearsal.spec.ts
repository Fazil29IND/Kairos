import { test, expect } from '@playwright/test'
import { mkdirSync } from 'node:fs'

test.beforeEach(async ({ page }) => {
    page.on('pageerror', (e) => {
        throw e
    })
    page.on('console', (m) => {
        if (m.type() === 'error') throw new Error(m.text().slice(0, 200))
    })
})
const chapters = [
    '/',
    '/evolution',
    '/pilot',
    '/sandbox',
    '/security',
    '/cohort',
    '/judge',
    '/verification',
]
for (const [width, height] of [
    [390, 844],
    [1280, 720],
    [1920, 1080],
]) {
    test('Deep links and layout at ' + width, async ({ page }) => {
        test.setTimeout(90000)
        await page.setViewportSize({ width, height })
        for (const [i, path] of chapters.entries()) {
            await page.goto(path)
            await page.waitForLoadState('networkidle')
            await expect(page.locator('h1')).toBeVisible()
            await expect(page.locator('.hold')).toContainText('HOLD')
            await expect(page.getByText(/API unavailable|Request failed/)).toHaveCount(0)
            expect(
                await page.evaluate(() => document.documentElement.scrollWidth),
                path,
            ).toBeLessThanOrEqual(width)
            if (process.env.CAPTURE) {
                mkdirSync('../rehearsal', { recursive: true })
                await page.screenshot({
                    path: '../rehearsal/' + width + '-' + (i + 1) + '.png',
                    fullPage: true,
                })
            }
        }
    })
}
test('Presentation, navigation and probe', async ({ page: p }) => {
    await p.goto('/')
    await p.getByText('Play flow').click()
    await p.getByText('Pause').click()
    await p.getByText('Present', { exact: true }).click()
    await p.keyboard.press('n')
    await expect(p.getByText('Speaker notes')).toBeVisible()
    await p.keyboard.press('ArrowRight')
    await p.getByRole('button', { name: 'Blanked' }).click()
    await expect(p.getByText('5 / 5')).toBeVisible()
    await expect(p.getByText('1 / 5')).toBeVisible()
    await p.getByRole('button', { name: 'Reversed' }).click()
    await expect(p.getByText('T7 · D1')).toHaveCount(2)
    await p.keyboard.press('ArrowLeft')
    await expect(p.locator('h1')).toContainText('Why a score')
    await p.getByLabel('Dark theme').click()
    await expect(p.getByLabel('Light theme')).toBeVisible()
})
test('Media streaming and evidence', async ({ page: p, request }) => {
    for (const name of ['deck.pdf', 'pitch.wav', 'Kairos_Scoring_Review.pdf']) {
        const res = await request.get('/demo/' + name, { headers: { Range: 'bytes=0-63' } })
        expect(res.status()).toBe(206)
        expect((await res.body()).length).toBe(64)
    }
    await p.goto('/pilot')
    await p.getByText('as shelter', { exact: true }).click()
    await expect
        .poll(() => p.locator('audio').evaluate((a) => (a as HTMLAudioElement).currentTime))
        .toBeGreaterThanOrEqual(20)
    await p.getByRole('button', { name: 'PDF', exact: true }).click()
    await expect(p.locator('iframe')).toBeVisible()
    await expect(p.locator('.heat tbody tr')).toHaveCount(13)
    await p.getByLabel('Run').selectOption('3')
    await expect(p.getByText(/qwen3 · run 3/)).toBeVisible()
})
test('Evidence, abstention and thresholds', async ({ page: p }) => {
    await p.goto('/sandbox')
    const score = p.locator('.value')
    await expect(score).toHaveText('3 / 5')
    for (const field of ['Verified baseline', 'Independent replication', 'Declared limit'])
        await p.getByText(field).click()
    await expect(score).toHaveText('5 / 5')
    await p.getByText('Unsupported AI wording').click()
    await expect(score).toHaveText('2 / 5')
    for (const label of ['P1', 'P2', 'P3'])
        await p.getByLabel(label + ' role').selectOption('unassigned')
    await expect(score).toHaveText('Abstain')
    await p.getByText('Reset').click()
    await p.getByRole('button', { name: 'pitch', exact: true }).click()
    await p.getByText('Declared limit').click()
    await p.getByText('Demonstrated exception').click()
    await expect(score).toHaveText('5 / 5')
    await p.getByText('Unverified scale claim').click()
    await expect(score).toHaveText('3 / 5')
    await p.goto('/cohort')
    await p.getByRole('button', { name: 'Try 0' }).click()
    await expect(p.getByText('7 / 60', { exact: true })).toBeVisible()
    await p.getByLabel('Disagreement limit').press('End')
    await expect(p.getByText('0 / 60', { exact: true })).toHaveCount(3)
    await p.getByText('Changed in v3 only').click()
    await expect(p.locator('tbody tr')).toHaveCount(9)
    await p.getByText('Inspect Team #129').click()
    await expect(p.getByRole('dialog')).toContainText('Hidden shared error')
})
test('Quarantine and audit tamper', async ({ page: p }) => {
    await p.goto('/security')
    await p.getByRole('button', { name: 'Clean' }).click()
    await expect(p.getByText('No tripwire match')).toBeVisible()
    for (const name of ['Direct', 'Obfuscated', 'Zero-width', 'Base64', 'Multilingual']) {
        await p.getByRole('button', { name, exact: true }).click()
        await expect(p.getByText('suspected_injection')).toBeVisible()
    }
    await p.getByRole('button', { name: 'Record 9', exact: true }).click()
    await p.getByText('Flip one character').click()
    await expect(p.getByText('Record 9 · hash mismatch')).toBeVisible()
    await p.getByText('Restore').click()
    await expect(p.getByText('24 records verified')).toBeVisible()
})
test('Blind lock, reason requirement and WS8', async ({ page: p }) => {
    await p.goto('/judge')
    await expect(p.getByLabel('Advisory pitch')).toHaveCount(0)
    await p.getByPlaceholder('Team #001').fill('Team #001')
    await p.getByPlaceholder('J001').fill('J001')
    for (const field of ['pitch', 'delivery'])
        await p
            .locator('input[name=' + field + ']+span')
            .first()
            .click()
    await p.getByPlaceholder('MM:SS').fill('00:16')
    await p.getByLabel('Evidence observed').fill('UI validation test only')
    await p.getByText('Lock independent ratings').click()
    await expect(p.getByPlaceholder('Team #001')).toBeDisabled()
    await p.getByText('Use archived v2 pitch').click()
    await p.getByLabel('Illustrative gap limit').fill('1')
    await expect(p.getByText('Validate observation')).toBeDisabled()
    await p.getByLabel('Written reason').fill('UI validation test only')
    await p.getByText('Validate observation').click()
    await expect(p.getByText('Download demo JSON')).toBeVisible()
    await p.getByText('WS8 math', { exact: true }).click()
    await p.getByText('Load illustrative Plan example').click()
    await expect(p.getByText('A weighted total · 45')).toBeVisible()
    await expect(p.getByText('B weighted total · 55')).toBeVisible()
    await expect(p.locator('.value')).toHaveText('55')
    await p.getByRole('button', { name: 'Calibration' }).click()
    await p.getByLabel('Series A', { exact: true }).fill('2,2,2')
    await p.getByLabel('Series B', { exact: true }).fill('3,4,5')
    await expect(p.getByText('HOLD · Constant series')).toBeVisible()
})

import { expect, test } from '@playwright/test'

test.describe('LEARNVERSE End-to-End Verification (Prompt 01 + Prompt 02 + Prompt 03)', () => {
  test('navigates all workspaces, auth states, Prompt 02 AI Tutor & RAG, Prompt 03 Video Studio & 3D Lab, and mobile layout', async ({
    page,
  }) => {
    test.setTimeout(420_000)
    const consoleErrors: string[] = []
    const pageErrors: string[] = []
    const failedResponses: Array<{ url: string; status: number }> = []

    page.on('console', (msg) => {
      if (msg.type() === 'error') {
        consoleErrors.push(msg.text())
      }
    })
    page.on('pageerror', (err) => {
      pageErrors.push(err.message)
    })
    page.on('response', (res) => {
      if (res.status() >= 400 && !res.url().includes('favicon')) {
        failedResponses.push({ url: res.url(), status: res.status() })
      }
    })

    const assertNoHorizontalOverflow = async (routeLabel: string) => {
      const overflow = await page.evaluate(() => {
        return document.documentElement.scrollWidth > window.innerWidth
      })
      expect(overflow, `Horizontal overflow detected on ${routeLabel}`).toBe(false)
    }

    // 1. Desktop Viewport & Home Page (Unauthenticated)
    await page.setViewportSize({ width: 1280, height: 800 })
    await page.goto('/')
    await expect(page.getByText(/Ask, build, or explore any topic/i)).toBeVisible()
    await assertNoHorizontalOverflow('/ (desktop guest)')

    // 2. Authentication Flow (Register new learner account)
    const uniqueEmail = `ada.${Date.now()}@learnverse.dev`
    await page.getByRole('link', { name: /Sign in/i }).first().click()
    await expect(page).toHaveURL(/\/auth/)
    await page.getByRole('button', { name: 'Create account' }).click()
    await page.getByPlaceholder('Ada Lovelace').fill('Ada Lovelace')
    await page.getByPlaceholder('learner@university.edu').fill(uniqueEmail)
    await page.getByPlaceholder('Minimum 8 characters').fill('StrongPassword123!')
    await page.getByRole('button', { name: 'Create account' }).last().click()
    await expect(page).toHaveURL(/\/$/)
    await expect(page.getByText(/Ask, build, or explore any topic in Ada/i)).toBeVisible()
    await expect(page.getByText(/Your learning workspace starts blank by design/i)).toBeVisible()

    // 3. AI Tutor Workspace (/tutor) — Modes, Providers & Honest Unconfigured State
    await page.getByRole('link', { name: 'AI Tutor' }).click()
    await expect(page).toHaveURL(/\/tutor/)
    await expect(page.getByRole('heading', { name: 'AI Tutor Workspace' })).toBeVisible()

    // Switch through Prompt 02 modes
    await page.getByRole('tab', { name: 'Socratic' }).click()
    await expect(page.getByRole('tab', { name: 'Socratic' })).toHaveAttribute('aria-selected', 'true')
    await page.getByRole('tab', { name: 'Math Tutor' }).click()
    await expect(page.getByRole('tab', { name: 'Math Tutor' })).toHaveAttribute(
      'aria-selected',
      'true',
    )

    // Select an unconfigured provider (anthropic) and confirm honest setup_required behavior
    await page.getByLabel('Select AI provider').selectOption('anthropic')
    await expect(page.getByText(/Configure an LLM Provider to stream live responses/i)).toBeVisible()
    await page
      .getByPlaceholder(/Ask a question/i)
      .fill('What is the derivative of $x^3 + 2x$?')
    await page.getByRole('button', { name: 'Send' }).click()
    await expect(page.getByText(/not configured yet/i).first()).toBeVisible()
    await assertNoHorizontalOverflow('/tutor (desktop)')

    // 4. Video Lesson Studio (/video-studio) — Blueprint, Storyboard & Real MP4 Render
    await page.getByRole('link', { name: 'Video Studio' }).click()
    await expect(page).toHaveURL(/\/video-studio/)
    await page
      .getByPlaceholder('Eigenvalues as Geometric Transformations')
      .fill('Fourier Series Intuition')
    await page
      .getByPlaceholder(/Explain invariant subspaces/i)
      .fill('Visualizing orthogonal frequency basis functions')
    await page.getByRole('button', { name: /Create Lesson Blueprint/i }).click()
    await expect(page.getByText(/Interactive Storyboard \(3 Scenes\)/i)).toBeVisible()
    await page.getByRole('button', { name: /Render MP4 Video/i }).click()
    await expect(page.getByText(/Rendered MP4/i)).toBeVisible({ timeout: 180_000 })
    await expect(page.locator('video')).toBeVisible()
    await expect(page.getByRole('button', { name: /Download MP4/i })).toBeVisible()
    await assertNoHorizontalOverflow('/video-studio (desktop)')

    // 5. Interactive 3D Laboratory (/lab) — Dynamic Scene Generation, Inspector, Sliders & 2D Map
    await page.getByRole('link', { name: 'Interactive Lab' }).click()
    await expect(page).toHaveURL(/\/lab/)
    await expect(
      page.getByRole('heading', { name: 'Interactive 3D & Simulation Laboratory' }),
    ).toBeVisible({ timeout: 20_000 })
    await page
      .getByPlaceholder(/Describe ANY 3D model or simulation/i)
      .fill('Visualize Fourier transform signal with adjustable frequency')
    await page.getByRole('button', { name: /Generate 3D Scene/i }).click()
    await expect(page.getByText(/Component Inspector/i)).toBeVisible({ timeout: 90_000 })
    await expect(page.getByText(/interactive parts/i)).toBeVisible()

    const canvas = page.locator('canvas').first()
    await expect(canvas).toBeVisible({ timeout: 20_000 })
    await expect(async () => {
      const box = await canvas.boundingBox()
      expect(box?.width).toBeGreaterThan(300)
      expect(box?.height).toBeGreaterThan(250)
    }).toPass({ timeout: 10_000 })

    await page.getByRole('button', { name: /2D Map/i }).click()
    await expect(page.getByText(/2D Schematic Architecture View/i)).toBeVisible()
    await page.getByRole('button', { name: /3D View/i }).click()
    await expect(page.locator('canvas').first()).toBeVisible()
    await expect(page.getByText(/Component Inspector/i)).toBeVisible()
    await assertNoHorizontalOverflow('/lab (desktop)')

    // 6. Dynamic Practice & Adaptive Assessment Studio (/practice)
    await page.getByRole('link', { name: 'Practice' }).click()
    await expect(page).toHaveURL(/\/practice/)
    await expect(
      page.getByRole('heading', { name: /Dynamic Practice & Adaptive Assessment Studio/i }),
    ).toBeVisible()
    await assertNoHorizontalOverflow('/practice (desktop)')

    // 7. My Learning Library (/library) — Upload + RAG Semantic Query + Notes
    await page.getByRole('link', { name: 'My Library' }).click()
    await expect(page).toHaveURL(/\/library/)
    const fileChooserPromise = page.waitForEvent('filechooser')
    await page.getByRole('button', { name: /Upload document/i }).click()
    const fileChooser = await fileChooserPromise
    await fileChooser.setFiles({
      name: 'eigenvalues.md',
      mimeType: 'text/markdown',
      buffer: Buffer.from(
        '# Eigenvalues\nAn eigenvector only scales by lambda under a linear transformation A.',
      ),
    })
    await expect(page.getByText('eigenvalues.md', { exact: true })).toBeVisible({ timeout: 20_000 })
    await expect(page.getByText('indexed', { exact: true })).toBeVisible()

    await page
      .getByPlaceholder(/Semantic search across your indexed/i)
      .fill('eigenvector linear transformation')
    await page.getByRole('button', { name: 'Search Knowledge' }).click()
    await expect(page.getByText(/Retrieved Passages \(1\)/i)).toBeVisible()

    await page.getByPlaceholder('New collection name...').fill('Calculus Notes')
    await page.getByRole('button', { name: 'Add', exact: true }).click()
    await expect(page.locator('span').filter({ hasText: 'Calculus Notes' })).toBeVisible()
    await page.getByPlaceholder(/Note title/i).fill('Gradient Theorem Summary')
    await page.getByRole('button', { name: /Save Note to Library/i }).click()
    await expect(page.getByText('Gradient Theorem Summary')).toBeVisible()
    await assertNoHorizontalOverflow('/library (desktop)')

    // 8. Dynamic Knowledge Space (/knowledge)
    await page.getByRole('link', { name: 'Knowledge Space' }).click()
    await expect(page).toHaveURL(/\/knowledge/)
    await expect(page.getByRole('heading', { name: 'Dynamic Knowledge Space' })).toBeVisible({
      timeout: 15_000,
    })
    await expect(page.getByText(/Your Knowledge Space Is Ready to Grow/i)).toBeVisible()
    await assertNoHorizontalOverflow('/knowledge (desktop)')

    // 9. Profile & Settings (/settings) — Theme, Preferences & Encrypted Credential
    await page.getByRole('link', { name: 'Settings' }).click()
    await expect(page).toHaveURL(/\/settings/)
    await expect(page.getByRole('heading', { name: 'Profile & Settings' })).toBeVisible({
      timeout: 15_000,
    })
    await page.getByRole('button', { name: 'Dark theme', exact: true }).click()
    await expect(page.locator('html')).toHaveClass(/dark/)
    await page.getByRole('button', { name: 'Light theme', exact: true }).click()
    await page
      .getByPlaceholder(/Undergraduate studying/i)
      .fill('Studying differential geometry and physics.')
    await page.getByRole('button', { name: /Save changes/i }).click()
    await expect(page.getByText(/Profile and preferences saved/i)).toBeVisible()

    // Save an encrypted dummy key & confirm raw key is not echoed
    const dummySecret = 'sk-e2e-test-secret-key-9999'
    await page.getByPlaceholder(/API key \(stored encrypted/i).fill(dummySecret)
    await page.getByRole('button', { name: /Save Encrypted Credential/i }).click()
    await expect(page.getByText(/Encrypted credential saved for openai/i)).toBeVisible()
    await expect(page.getByText(dummySecret)).toHaveCount(0)
    await assertNoHorizontalOverflow('/settings (desktop)')

    // 10. Responsive Mobile Viewport (390x844)
    await page.setViewportSize({ width: 390, height: 844 })
    for (const route of [
      '/',
      '/tutor',
      '/lab',
      '/knowledge',
      '/practice',
      '/video-studio',
      '/library',
      '/settings',
    ]) {
      await page.goto(route)
      await expect(page.locator('main h1')).toBeVisible()
      await assertNoHorizontalOverflow(`${route} (mobile 390px)`)
    }
    await page.getByRole('button', { name: 'Open navigation menu' }).click()
    await expect(page.getByRole('button', { name: 'Close navigation menu' })).toBeVisible()

    expect(consoleErrors, `Browser console errors: ${consoleErrors.join('; ')}`).toEqual([])
    expect(pageErrors, `Uncaught page errors: ${pageErrors.join('; ')}`).toEqual([])
    expect(failedResponses, `Failed HTTP responses: ${JSON.stringify(failedResponses)}`).toEqual(
      [],
    )
  })
})

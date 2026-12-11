import { expect, test } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { copyFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

async function signIn(page) {
  await page.goto('/')
  await page.getByLabel('Email address').fill(process.env.DEMO_REVIEWER_EMAIL)
  await page.locator('input[name=password]').fill(process.env.DEMO_REVIEWER_PASSWORD)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Workspace overview' })).toBeVisible()
}

test('a connector proposal appears in the queue and a human issues a versioned clearance', async ({ page }, info) => {
  const errors = []
  page.on('pageerror', (error) => errors.push(error.message))
  await page.goto('/')
  await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeVisible()
  await page.evaluate(() => document.fonts.ready)
  await page.waitForTimeout(450)
  await page.screenshot({ path: info.outputPath('sign-in.png') })
  await signIn(page)
  await page.waitForTimeout(450)
  const workspaceShot = info.outputPath('workspace.png')
  await page.screenshot({ path: workspaceShot, fullPage: true })
  if (!process.env.CI) {
    copyFileSync(workspaceShot, fileURLToPath(new URL('../../docs/workspace.png', import.meta.url)))
  }

  await page.getByRole('link', { name: 'Open review queue' }).click()
  await expect(page.getByRole('heading', { name: 'Review queue' })).toBeVisible()
  const title = 'Knowledge base access renewal'
  const output = execFileSync(
    process.env.TRUSTGATE_TEST_PYTHON,
    [
      '-m',
      'app.mcp.verify',
      process.env.APP_BASE_URL + '/mcp',
      '--submit',
      '--title',
      title,
      '--idempotency-key',
      'browser-review',
    ],
    { cwd: fileURLToPath(new URL('../../backend/', import.meta.url)), encoding: 'utf8' },
  )
  const request = JSON.parse(output)
  expect(request.clearance).toBe('HOLD')
  const entry = page.getByRole('link', { name: title })
  await expect(entry).toBeVisible({ timeout: 16000 })
  await entry.click()
  await expect(page).toHaveURL(request.url)
  await expect(page.getByRole('heading', { name: 'Vendor Risk Diff' })).toBeVisible()
  await expect(page.locator('.review-state').getByText('Claude MCP')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Approve', exact: true })).toBeDisabled()
  await page.waitForTimeout(300)
  await page.screenshot({ path: info.outputPath('risk-diff.png'), fullPage: true })

  // Verify Risk Diff filter tabs operate cleanly
  await page.getByRole('button', { name: /Blocking/ }).click()
  await expect(page.getByText('TG-005').first()).toBeVisible()
  await page.getByRole('button', { name: /Unchanged/ }).click()
  await expect(page.getByText('AI training').first()).toBeVisible()
  await page.getByRole('button', { name: /All changes/ }).click()

  await page.getByRole('button', { name: 'Edit proposed scope' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Retention (days)').fill('30')
  await dialog
    .getByPlaceholder('internal_storage, internal_knowledge_base')
    .fill('internal_storage, internal_knowledge_base')
  await dialog.getByRole('button', { name: 'Save and reevaluate' }).click()
  await expect(dialog).toHaveCount(0)
  await page.getByRole('button', { name: 'Approve', exact: true }).click()
  await dialog
    .getByLabel('Decision reason')
    .fill('Confirmed the internal knowledge-base scope and current evidence.')
  await dialog.getByRole('button', { name: 'Confirm approval' }).click()
  await expect(dialog).toHaveCount(0)
  await page.reload()
  await expect(page.locator('.review-state').getByText('Approved', { exact: true })).toBeVisible()

  await page.getByRole('link', { name: 'Vendor registry' }).click()
  await page.getByRole('link', { name: /NovaDesk AI/ }).click()
  const history = page.getByLabel('Passport history')
  await expect(history).toHaveValue('2')
  await history.selectOption('1')
  await expect(history).toHaveValue('1')

  await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Evidence Guard' }).click()
  await expect(page.getByText('PayCloud').first()).toBeVisible()
  await page.getByLabel('Filter evidence by status').selectOption('EXPIRED')
  await expect(page.getByText('PayCloud').first()).toBeVisible()

  await page.getByRole('link', { name: 'MCP Connect' }).click()
  await expect(page.getByRole('heading', { name: 'MCP Connect' })).toBeVisible()
  await expect(page.getByText(/zero AI inference/i)).toBeVisible()

  await page.getByRole('link', { name: 'Audit history' }).click()
  await expect(page.getByText('Request approved', { exact: true }).first()).toBeVisible()

  await page.getByRole('link', { name: 'Team & access' }).click()
  await expect(page.getByRole('heading', { name: 'Team & access' })).toBeVisible()
  await page.getByRole('button', { name: 'Add user' }).click()
  await dialog.getByLabel('Work email address').fill('teammate@trustgate.example')
  await dialog.getByLabel('Initial password', { exact: true }).fill('TeammatePass123!')
  await dialog.getByRole('button', { name: 'Add workspace member' }).click()
  await expect(dialog).toHaveCount(0)
  await expect(page.getByText('teammate@trustgate.example')).toBeVisible()
  await page.waitForTimeout(250)
  await page.screenshot({ path: info.outputPath('team-access.png'), fullPage: true })

  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeVisible()

  // Verify the newly created teammate can sign in and change their password
  await page.getByLabel('Email address').fill('teammate@trustgate.example')
  await page.locator('input[name=password]').fill('TeammatePass123!')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Team & access' })).toBeVisible()

  await page.getByRole('button', { name: 'Change password' }).click()
  await dialog.getByLabel('Current password', { exact: true }).fill('TeammatePass123!')
  await dialog.getByLabel('New password', { exact: true }).fill('UpdatedTeammate123!')
  await dialog.getByLabel('Confirm new password', { exact: true }).fill('UpdatedTeammate123!')
  await dialog.getByRole('button', { name: 'Update password' }).click()
  await expect(dialog).toHaveCount(0)

  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeVisible()

  await page.getByLabel('Email address').fill('teammate@trustgate.example')
  await page.locator('input[name=password]').fill('UpdatedTeammate123!')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Team & access' })).toBeVisible()

  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeVisible()
  expect(errors).toEqual([])
})

test('light mobile workspace, keyboard feedback, persistent mute and reduced motion', async ({
  page,
}, info) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.emulateMedia({ colorScheme: 'dark', reducedMotion: 'reduce' })
  await page.addInitScript(() => {
    window.testTones = 0
    const start = OscillatorNode.prototype.start
    OscillatorNode.prototype.start = function (...args) {
      window.testTones++
      return start.apply(this, args)
    }
  })
  await page.goto('/')
  const audio = page.getByRole('button', { name: 'Click sounds' })
  const reveal = page.getByRole('button', { name: 'Show password' })
  await expect(audio).toHaveAttribute('aria-pressed', 'true')
  await reveal.focus()
  await reveal.press('Enter')
  expect(await page.evaluate(() => window.testTones)).toBeGreaterThan(0)
  await audio.click()
  await page.reload()
  await expect(audio).toHaveAttribute('aria-pressed', 'false')
  await reveal.click()
  expect(await page.evaluate(() => window.testTones)).toBe(0)
  await signIn(page)
  await page.screenshot({ path: info.outputPath('mobile-overview.png'), fullPage: true })
  await expect(page.getByRole('button', { name: 'Open navigation' })).toBeVisible()
  await page.getByRole('button', { name: 'Open navigation' }).click()
  await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Evidence Guard' }).click()
  await expect(page.getByRole('heading', { name: 'Evidence Guard' })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  expect(await page.evaluate(() => getComputedStyle(document.documentElement).colorScheme)).toContain(
    'light',
  )
})

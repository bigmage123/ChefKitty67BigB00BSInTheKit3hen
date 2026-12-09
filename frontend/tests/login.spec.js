import { expect, test } from '@playwright/test'

test('shows validation errors when submitting an empty login form', async ({ page }) => {
  await page.goto('/login')
  await page.locator('form').getByRole('button', { name: 'Войти' }).click()

  await expect(page.getByText('Укажите email', { exact: true })).toBeVisible()
  await expect(page.getByText('Введите пароль', { exact: true })).toBeVisible()
})

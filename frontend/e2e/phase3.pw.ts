import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test('open case and topic timelines, then switch to accessible list', async ({ page }) => {
  await page.goto('/timeline?case=2020_1_1_100');
  await expect(page.getByRole('heading', { name: 'Case timeline' })).toBeVisible();
  await expect(new AxeBuilder({ page }).analyze()).resolves.toMatchObject({ violations: [] });
  await page.getByRole('button', { name: 'List view' }).click();
  await expect(page.getByRole('table')).toBeVisible();
  await expect(new AxeBuilder({ page }).analyze()).resolves.toMatchObject({ violations: [] });
  await page.goto('/timeline?topic=a01.01');
  await expect(page.getByRole('heading', { name: 'Case timeline' })).toBeVisible();
});

test('browse topics, review flagged evidence, and inspect the case network', async ({ page }) => {
  await page.goto('/topics');
  await expect(page.getByRole('heading', { name: 'Topics' })).toBeVisible();
  await expect(new AxeBuilder({ page }).analyze()).resolves.toMatchObject({ violations: [] });
  await page.goto('/topics/a01');
  await expect(new AxeBuilder({ page }).analyze()).resolves.toMatchObject({ violations: [] });
  await page.goto('/topics/a01/a01.01');
  await expect(new AxeBuilder({ page }).analyze()).resolves.toMatchObject({ violations: [] });
  await page.goto('/review');
  await expect(page.getByRole('heading', { name: 'Review queue' })).toBeVisible();
  await expect(new AxeBuilder({ page }).analyze()).resolves.toMatchObject({ violations: [] });
  await page.goto('/cases/2020_1_1_100');
  await page.getByRole('button', { name: 'Network' }).click();
  await expect(page.getByRole('heading', { name: 'Case network' })).toBeVisible();
  await expect(new AxeBuilder({ page }).analyze()).resolves.toMatchObject({ violations: [] });
});

test('home and case pages have no automated accessibility violations', async ({ page }) => {
  for (const route of ['/', '/search?q=constitutional', '/cases/2020_1_1_100', '/topics', '/review', '/timeline?case=2020_1_1_100']) {
    await page.goto(route);
    await expect(page.locator('main h1').first()).toBeVisible();
    await expect(new AxeBuilder({ page }).analyze()).resolves.toMatchObject({ violations: [] });
  }
});

import { mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';
import { test, expect, type Page } from '@playwright/test';

async function capture(page: Page, name: string, width: number, folder: string) {
  await page.setViewportSize({ width, height: 900 });
  await page.screenshot({ path: resolve(folder, `${name}-${width}.png`), fullPage: true });
}

test('capture Phase 2 and 3 views at desktop and mobile widths', async ({ page }, testInfo) => {
  const folder = resolve(testInfo.config.rootDir, '..', 'QA_artifacts');
  await mkdir(folder, { recursive: true });

  for (const width of [1280, 360]) {
    await page.goto('/');
    await expect(page.getByRole('heading', { name: 'Find the cases that shape the rule.' })).toBeVisible();
    await capture(page, `home`, width, folder);

    await page.goto('/search?q=constitutional');
    await expect(page.getByRole('heading', { name: 'Search judgments' })).toBeVisible();
    await capture(page, 'search', width, folder);

    await page.goto('/cases/2020_1_1_100');
    await expect(page.getByRole('heading', { name: 'Fixture Case 1 v State' })).toBeVisible();
    await capture(page, 'case', width, folder);


    await page.goto('/timeline?case=2020_1_1_100');
    await expect(page.getByRole('button', { name: 'List view' })).toBeVisible();
    await page.waitForFunction(() => document.querySelector('.timeline-canvas svg')?.getAttribute('data-force-layout') === 'ready');
    await capture(page, 'timeline-graph', width, folder);
    await page.getByRole('button', { name: 'List view' }).click();
    await capture(page, 'timeline-list', width, folder);

    await page.goto('/cases/2020_1_1_100');
    await page.getByRole('button', { name: 'Network' }).click();
    await expect(page.getByRole('heading', { name: 'Case network' })).toBeVisible();
    await page.waitForFunction(() => document.querySelector('.network-view svg') !== null);
    await capture(page, 'network', width, folder);
  }
});

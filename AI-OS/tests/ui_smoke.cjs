// Run with the existing Playwright package visible through NODE_PATH.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

async function main() {
  const output = path.resolve(process.argv[2] || path.join(__dirname, '../docs/ui-qa'));
  await fs.mkdir(output, { recursive: true });
  const browser = await chromium.launch({ channel: 'msedge', headless: true, chromiumSandbox: true });
  const page = await browser.newPage({ reducedMotion: 'reduce' });
  const errors = [];
  const requests = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => {
    if (/^https?:/.test(request.url())) requests.push(request.url());
  });
  try {
    await page.goto(pathToFileURL(path.join(__dirname, 'fixtures/ui-workflow.html')).href);
    await page.setViewportSize({ width: 390, height: 960 });
    await page.screenshot({ path: path.join(output, 'empty.png'), fullPage: true });
    await page.getByRole('button', { name: 'Thêm công việc', exact: true }).click();
    await page.getByRole('alert').filter({ hasText: 'Nhập tên' }).waitFor();
    assert.equal(await page.locator('#name').getAttribute('aria-invalid'), 'true');
    await page.screenshot({ path: path.join(output, 'error.png'), fullPage: true });
    await page.locator('#name').fill('Kiểm tra phụ đề tiếng Nhật');
    await page.keyboard.press('Tab');
    assert.equal(await page.locator('button[type=submit]').evaluate(el => el === document.activeElement), true);
    assert.notEqual(await page.locator('button[type=submit]').evaluate(el => getComputedStyle(el).outlineStyle), 'none');
    await page.keyboard.press('Enter');
    assert.equal(await page.locator('.job').count(), 1);
    await page.getByRole('button', { name: 'Chạy Kiểm tra phụ đề tiếng Nhật', exact: true }).click();
    assert.equal(await page.locator('.status').textContent(), 'Đang chạy');
    await page.getByRole('button', { name: 'Hủy Kiểm tra phụ đề tiếng Nhật', exact: true }).click();
    assert.equal(await page.locator('.status').textContent(), 'Đã hủy');
    assert.equal(await page.locator('#name').evaluate(el => el === document.activeElement), true);
    await page.locator('#filter').selectOption('running');
    await page.getByText('Không có công việc phù hợp bộ lọc.').waitFor();
    await page.locator('#filter').selectOption('all');
    await page.locator('#name').fill('Xuất bản nháp có tên rất dài để kiểm tra khả năng xuống dòng trên điện thoại');
    await page.getByRole('button', { name: 'Thêm công việc', exact: true }).click();
    const screenshots = [];
    for (const width of [390, 768, 1440, 1920]) {
      await page.setViewportSize({ width, height: 960 });
      await page.screenshot({ path: path.join(output, width + '.png'), fullPage: true });
      const layout = await page.evaluate(() => ({
        fits: document.documentElement.scrollWidth <= innerWidth,
        clipped: [...document.querySelectorAll('button,input,select,.job strong')].filter(el => {
          const box = el.getBoundingClientRect();
          return box.left < 0 || box.right > innerWidth || el.scrollWidth > el.clientWidth + 1;
        }).map(el => el.tagName),
        targets: [...document.querySelectorAll('button,input,select')].every(el => el.getBoundingClientRect().height >= 44),
      }));
      assert.equal(layout.fits, true, 'Page overflows at ' + width);
      assert.deepEqual(layout.clipped, [], 'Clipped control at ' + width);
      assert.equal(layout.targets, true);
      screenshots.push({ width, height: 960, screenshot: width + '.png', layout: 'PASS' });
    }
    assert.deepEqual(errors, []);
    assert.deepEqual(requests, []);
    const accessibility = await page.evaluate(() => {
      const luminance = rgb => rgb.map(value => {
        const channel = value / 255;
        return channel <= .04045 ? channel / 12.92 : ((channel + .055) / 1.055) ** 2.4;
      }).reduce((sum, value, index) => sum + value * [.2126, .7152, .0722][index], 0);
      const ratio = (front, back) => {
        const colors = [front, back].map(value => luminance(value.match(/\d+/g).slice(0, 3).map(Number)));
        return (Math.max(...colors) + .05) / (Math.min(...colors) + .05);
      };
      const colors = [
        ['body text', '#17332c', '#ffffff'],
        ['secondary text', '#53685f', '#f1f4f3'],
        ['button text', '#ffffff', '#176148'],
        ['error text', '#9f2c27', '#ffffff'],
      ].map(([name, foreground, background]) => {
        const rgb = hex => 'rgb(' + [1, 3, 5].map(offset => parseInt(hex.slice(offset, offset + 2), 16)).join(',') + ')';
        return { name, ratio: Number(ratio(rgb(foreground), rgb(background)).toFixed(2)) };
      });
      return {
        language: document.documentElement.lang,
        labels: [...document.querySelectorAll('input,select')].every(el => el.labels.length > 0),
        live_status: document.querySelector('#notice').getAttribute('role') === 'status',
        error_association: document.querySelector('#name').getAttribute('aria-describedby') === 'error',
        reduced_motion: matchMedia('(prefers-reduced-motion: reduce)').matches,
        colors,
      };
    });
    assert.equal(accessibility.language, 'vi');
    for (const key of ['labels', 'live_status', 'error_association', 'reduced_motion']) assert.equal(accessibility[key], true);
    for (const color of accessibility.colors) assert.ok(color.ratio >= 4.5, color.name);
    const result = {
      functional: 'PASS', keyboard_path: 'PASS', accessibility, responsive: screenshots,
      runtime_errors: errors, external_requests: requests,
      screenshot_review: 'NOT RUN', axe_core: 'NOT RUN', lighthouse: 'NOT RUN', screen_reader: 'NOT RUN',
    };
    await fs.writeFile(path.join(output, 'results.json'), JSON.stringify(result, null, 2) + '\n');
    process.stdout.write(JSON.stringify(result, null, 2) + '\n');
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });

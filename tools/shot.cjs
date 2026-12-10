const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const errs = [];
  for (const [w, h, name] of [[1280, 900, 'desk'], [390, 844, 'phone']]) {
    const p = await b.newPage({ viewport: { width: w, height: h }, colorScheme: process.argv[3] || 'light' });
    p.on('pageerror', e => errs.push(name + ': ' + e.message));
    await p.goto('http://127.0.0.1:8770/index.html'); await p.waitForTimeout(2500);
    console.log(name, await p.textContent('#score'), 'dots', await p.$$eval('#svg circle', e => e.length), 'sw', await p.evaluate(() => document.documentElement.scrollWidth));
    await p.screenshot({ path: `${process.argv[2]}/c-${name}.png`, fullPage: name === 'phone' });
    if (name === 'desk') { await p.click('button[data-k="迫"]'); await p.waitForTimeout(400); await p.screenshot({ path: `${process.argv[2]}/c-desk2.png` }); console.log('迫', await p.textContent('#legend')); }
  }
  console.log('errors', errs); await b.close();
})();

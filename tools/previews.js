// Gera preview.png de cada face (10:08:32), usando o mesmo renderizador das prévias (approval/wff-render.js).
// Uso: node tools/previews.js   (precisa do Playwright)
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const root = path.resolve(__dirname, '..');
  const faces = JSON.parse(fs.readFileSync(path.join(root, 'approval/faces.json'), 'utf8'));
  const browser = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const page = await browser.newPage();
  await page.goto('file://' + path.join(root, 'tools/preview.html'));
  for (const f of faces) {
    const url = await page.evaluate(id => window.renderFace(id, false), f.id);
    const buf = Buffer.from(url.split(',')[1], 'base64');
    fs.mkdirSync(path.join(root, `faces/${f.id}/src/main/res/drawable-nodpi`), { recursive: true });
    for (const out of [`faces/${f.id}/src/main/res/drawable-nodpi/preview.png`, `approval/faces/${f.id}/preview.png`]) {
      fs.writeFileSync(path.join(root, out), buf);
    }
    const amb = await page.evaluate(id => window.renderFace(id, true), f.id);
    fs.writeFileSync(path.join(root, `approval/faces/${f.id}/preview_ambient.png`), Buffer.from(amb.split(',')[1], 'base64'));
    console.log('ok', f.id);
  }
  await browser.close();
})();

// Gera uma prévia animada (GIF) de uma face, com o mesmo renderizador do preview.png.
// Use em toda face que se mexe (segundos, Gyro, animação com pausa).
//
// Uso: node tools/previa_animada.js <id> [segundos=6] [quadros_por_segundo=10]
//      (rode antes python3 tools/build_approval.py; precisa do Playwright e do Pillow)
//
// O relógio começa em 10:08:32 e anda de verdade; o braço "inclina" para os dois lados
// durante o vídeo, para mostrar o Gyro. Saída: approval/faces/<id>/preview.gif
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

(async () => {
  const [id, seg = '6', fps = '10'] = process.argv.slice(2);
  if (!id) { console.error('uso: node tools/previa_animada.js <id> [segundos] [fps]'); process.exit(1); }
  const root = path.resolve(__dirname, '..');
  const total = Math.round(Number(seg) * Number(fps));
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), `previa-${id}-`));
  const browser = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const page = await browser.newPage();
  await page.goto('file://' + path.join(root, 'tools/preview.html'));
  for (let i = 0; i < total; i++) {
    const ms = (i * 1000) / Number(fps);
    // Inclinação de -30° a 30° num ciclo do vídeo inteiro.
    const tilt = { x: 30 * Math.sin((2 * Math.PI * i) / total), y: 15 * Math.sin((4 * Math.PI * i) / total) };
    const url = await page.evaluate(([id, ms, tilt]) => window.renderFrame(id, ms, tilt), [id, ms, tilt]);
    fs.writeFileSync(path.join(tmp, `q${String(i).padStart(4, '0')}.png`), Buffer.from(url.split(',')[1], 'base64'));
  }
  await browser.close();
  const out = path.join(root, `approval/faces/${id}/preview.gif`);
  execFileSync('python3', ['-I', '-c', `
import sys, glob
from PIL import Image
pasta, saida, fps = sys.argv[1], sys.argv[2], float(sys.argv[3])
qs = [Image.open(p).convert('RGB').quantize(colors=255, method=Image.Quantize.MEDIANCUT) for p in sorted(glob.glob(pasta + '/q*.png'))]
qs[0].save(saida, save_all=True, append_images=qs[1:], duration=int(1000 / fps), loop=0)
`, tmp, out, fps]);
  fs.rmSync(tmp, { recursive: true, force: true });
  console.log('ok', path.relative(root, out), `(${total} quadros)`);
})();

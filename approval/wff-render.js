// Renderizador simplificado de Watch Face Format (WFF) para prévia no navegador.
// Lê o mesmo watchface.xml que vai para o relógio e desenha num <canvas>.
// Cobre o subconjunto usado pelas faces deste repositório.
(function (global) {
  const W = 450;
  const WEIGHTS = { THIN: 100, ULTRA_LIGHT: 200, EXTRA_LIGHT: 200, LIGHT: 300, NORMAL: 400, MEDIUM: 500,
    SEMI_BOLD: 600, BOLD: 700, ULTRA_BOLD: 800, EXTRA_BOLD: 800, BLACK: 900, EXTRA_BLACK: 900 };
  const cap = s => s.replace('.', '').replace(/^./, c => c.toUpperCase());

  function color(c) {
    if (!c) return '#fff';
    c = c.replace('#', '');
    if (c.length === 6) return '#' + c;
    const a = parseInt(c.slice(0, 2), 16) / 255;
    const [r, g, b] = [2, 4, 6].map(i => parseInt(c.slice(i, i + 2), 16));
    return `rgba(${r},${g},${b},${a})`;
  }

  function sources(now, data) {
    const h = now.getHours(), m = now.getMinutes(), s = now.getSeconds() + now.getMilliseconds() / 1000;
    return Object.assign({
      HOUR_0_23: h, HOUR_1_12: h % 12 || 12, MINUTE: m, SECOND: Math.floor(s), DAY: now.getDate(), MONTH: now.getMonth() + 1,
      DAY_OF_WEEK_S: cap(now.toLocaleDateString('pt-BR', { weekday: 'short' })),
      MONTH_S: cap(now.toLocaleDateString('pt-BR', { month: 'short' })),
      HOUR_0_11_MINUTE: (h % 12) + m / 60, MINUTE_SECOND: m + s / 60, SECOND_MILLISECOND: s,
      ACCELEROMETER_ANGLE_X: 0, ACCELEROMETER_ANGLE_Y: 0, HEART_RATE: 72,
      STEP_COUNT: 6842, STEP_GOAL: 10000, STEP_PERCENT: 68, BATTERY_PERCENT: 76,
      MOON_PHASE_POSITION: 11 // dias desde a lua nova (0 a 28); exemplo: lua crescente quase cheia
    }, data || {});
  }

  const FN = { sin: Math.sin, cos: Math.cos, tan: Math.tan, abs: Math.abs, round: Math.round, floor: Math.floor,
    ceil: Math.ceil, sqrt: Math.sqrt, pow: Math.pow, min: Math.min, max: Math.max,
    clamp: (v, a, b) => Math.min(b, Math.max(a, v)) };

  function evalExpr(expr, src) {
    let out = expr.replace(/\[([A-Z0-9_.]+)\]/g, (_, k) => {
      const v = src[k];
      return typeof v === 'number' ? String(v) : JSON.stringify(v ?? '');
    });
    const words = out.match(/[a-z]+/g) || [];
    if (/^[\d\s+\-*/().%,a-z=<>!&|?:]+$/.test(out) && words.every(w => w in FN)) {
      try { return Function('F', '"use strict";return (' + out.replace(/[a-z]+/g, w => 'F.' + w) + ')')(FN); } catch (e) { return 0; }
    }
    try { return JSON.parse(out); } catch (e) { return out; }
  }

  // Dados de exemplo para simular widgets (complicações) na prévia.
  const PROVIDERS = {
    STEP_COUNT: { label: 'Passos', type: 'SHORT_TEXT', TEXT: '6842', MONOCHROMATIC_IMAGE: 'steps' },
    WATCH_BATTERY: { label: 'Bateria', type: 'RANGED_VALUE', TEXT: '76%', MONOCHROMATIC_IMAGE: 'battery', RANGED_VALUE_VALUE: 76, RANGED_VALUE_MIN: 0, RANGED_VALUE_MAX: 100 },
    HEART: { label: 'Batimentos (Samsung Health)', type: 'SHORT_TEXT', TEXT: '72', MONOCHROMATIC_IMAGE: 'heart' },
    DAY_OF_WEEK: { label: 'Dia da semana', type: 'SHORT_TEXT', TEXT: 'Sex', MONOCHROMATIC_IMAGE: 'calendar' },
    NEXT_EVENT: { label: 'Próximo evento', type: 'SHORT_TEXT', TEXT: '15:30', MONOCHROMATIC_IMAGE: 'calendar' },
    SUNRISE_SUNSET: { label: 'Pôr do sol', type: 'SHORT_TEXT', TEXT: '18:42', MONOCHROMATIC_IMAGE: 'sun' },
    UNREAD_NOTIFICATION_COUNT: { label: 'Notificações', type: 'SHORT_TEXT', TEXT: '3', MONOCHROMATIC_IMAGE: 'bell' },
    APP_SHORTCUT: { label: 'Atalho de app', type: 'SMALL_IMAGE', SMALL_IMAGE: 'app', MONOCHROMATIC_IMAGE: 'app' },
    EMPTY: { label: 'Vazio', type: 'EMPTY' }
  };
  const ICONS = {};
  function loadIcons(base) {
    return Promise.all(['steps', 'battery', 'heart', 'calendar', 'sun', 'bell', 'app'].map(n => new Promise(res => {
      const img = new Image(); img.onload = img.onerror = () => res(); img.src = base + n + '.png'; ICONS[n] = img;
    })));
  }

  class Face {
    constructor(xmlText, images) {
      this.doc = new DOMParser().parseFromString(xmlText, 'application/xml');
      this.images = images; // { resourceName: HTMLImageElement }
      this.bitmapFonts = {};
      this.tintCache = new Map();
      this.slotChoice = {}; // slotId -> provider (para simular a escolha do usuário)
      this.slots = [...this.doc.querySelectorAll('ComplicationSlot')].map(sl => ({
        id: sl.getAttribute('slotId'), name: sl.getAttribute('displayName'),
        def: sl.querySelector('DefaultProviderPolicy')?.getAttribute('defaultSystemProvider') || 'EMPTY'
      }));
      // Opções de cor (UserConfigurations > ColorConfiguration)
      this.colorConfigs = [...this.doc.querySelectorAll('UserConfigurations > ColorConfiguration')].map(c => ({
        id: c.getAttribute('id'),
        options: [...c.querySelectorAll('ColorOption')].map(o => ({ id: o.getAttribute('id'), name: o.getAttribute('displayName'), colors: o.getAttribute('colors').trim().split(/\s+/) }))
      }));
      this.config = Object.fromEntries([...this.doc.querySelectorAll('UserConfigurations > ColorConfiguration')].map(c => [c.getAttribute('id'), c.getAttribute('defaultValue')]));
      for (const bf of this.doc.querySelectorAll('BitmapFonts > BitmapFont')) {
        const map = {};
        for (const c of bf.children) map[c.getAttribute('name')] = { res: c.getAttribute('resource'), w: +c.getAttribute('width'), h: +c.getAttribute('height') };
        this.bitmapFonts[bf.getAttribute('name')] = map;
      }
    }

    static async load(baseUrl) {
      const xml = await (await fetch(baseUrl + 'watchface.xml')).text();
      // Textos de strings.xml (values/, português): o WFF troca o nome da chave pelo texto.
      let strings = {};
      try {
        const sx = await (await fetch(baseUrl + 'strings.xml')).text();
        const sd = new DOMParser().parseFromString(sx, 'application/xml');
        for (const e of sd.querySelectorAll('string')) strings[e.getAttribute('name')] = e.textContent.replace(/\\'/g, "'");
      } catch (e) { strings = {}; }
      const doc = new DOMParser().parseFromString(xml, 'application/xml');
      const names = new Set([...doc.querySelectorAll('[resource]')].map(e => e.getAttribute('resource')).filter(n => !n.startsWith('[')));
      const images = {};
      await Promise.all([...names].map(n => new Promise(res => {
        const img = new Image();
        img.onload = img.onerror = () => res();
        img.src = baseUrl + n + '.png';
        images[n] = img;
      })));
      const face = new Face(xml, images);
      face.strings = strings;
      return face;
    }

    // Lê um atributo, aplicando Variant (Always On) e Transform.
    attr(el, name, def) {
      let v = el.getAttribute(name);
      for (const c of el.children) {
        if (c.tagName === 'Variant' && this.ambient && c.getAttribute('mode') === 'AMBIENT' && c.getAttribute('target') === name) v = c.getAttribute('value');
        if (c.tagName === 'Transform' && c.getAttribute('target') === name) v = evalExpr(c.getAttribute('value'), this.src);
      }
      if (v === null || v === undefined) return def;
      const n = Number(v);
      return Number.isNaN(n) ? v : n;
    }

    // Troca [CONFIGURATION.id.n] pela cor da opção escolhida.
    col(v) {
      if (!v) return v;
      return v.replace(/\[CONFIGURATION\.([\w]+)\.(\d+)\]/g, (_, id, n) => {
        const cfg = this.colorConfigs.find(c => c.id === id);
        const opt = cfg && (cfg.options.find(o => o.id === String(this.config[id])) || cfg.options[0]);
        return opt ? (opt.colors[+n] || opt.colors[0]) : '#ffffffff';
      });
    }

    // Desenha uma imagem com tintColor (multiplica a cor, mantendo a transparência).
    image(ctx, img, x, y, w, h, tint) {
      if (!img || !img.complete || !img.naturalWidth) return;
      if (!tint) return ctx.drawImage(img, x, y, w, h);
      const c = color(this.col(tint)), key = img.src + '|' + c;
      let t = this.tintCache.get(key);
      if (!t) {
        t = document.createElement('canvas');
        t.width = img.naturalWidth; t.height = img.naturalHeight;
        const g = t.getContext('2d');
        g.drawImage(img, 0, 0);
        g.globalCompositeOperation = 'multiply'; g.fillStyle = c; g.fillRect(0, 0, t.width, t.height);
        g.globalCompositeOperation = 'destination-in'; g.drawImage(img, 0, 0);
        this.tintCache.set(key, t);
      }
      ctx.drawImage(t, x, y, w, h);
    }

    draw(ctx, size, now, opts = {}) {
      if (opts.config) Object.assign(this.config, opts.config);
      this.ambient = !!opts.ambient;
      this.now = now;
      this.src = sources(now, Object.assign({}, opts.data, opts.tilt ? { ACCELEROMETER_ANGLE_X: opts.tilt.x, ACCELEROMETER_ANGLE_Y: opts.tilt.y } : {}));
      const k = size / W;
      ctx.save();
      ctx.clearRect(0, 0, size, size);
      ctx.scale(k, k);
      ctx.beginPath(); ctx.arc(W / 2, W / 2, W / 2, 0, Math.PI * 2); ctx.clip();
      const scene = this.doc.querySelector('Scene');
      ctx.fillStyle = color(scene.getAttribute('backgroundColor') || '#ff000000');
      ctx.fillRect(0, 0, W, W);
      this.children(ctx, scene);
      ctx.restore();
    }

    children(ctx, el) { for (const c of el.children) this.node(ctx, c); }

    node(ctx, el) {
      const t = el.tagName;
      if (['Variant', 'Transform', 'Metadata', 'Gyro'].includes(t)) return;
      const gyroEl = [...el.children].find(c => c.tagName === 'Gyro');
      const gv = n => gyroEl && gyroEl.getAttribute(n) && !this.ambient ? Number(evalExpr(gyroEl.getAttribute(n), this.src)) : null;
      const ga = gv('alpha');
      const alpha = (ga != null ? ga : this.attr(el, 'alpha', 255)) / 255;
      if (alpha <= 0) return;
      ctx.save();
      ctx.globalAlpha *= alpha;
      const x = this.attr(el, 'x', 0) + (t === 'Group' ? 0 : gv('x') || 0), y = this.attr(el, 'y', 0) + (t === 'Group' ? 0 : gv('y') || 0);
      const w = this.attr(el, 'width', W), h = this.attr(el, 'height', W);
      switch (t) {
        case 'Group': case 'DigitalClock': {
          ctx.translate(x, y);
          const gyro = [...el.children].find(c => c.tagName === 'Gyro');
          if (gyro && !this.ambient) {
            const g = n => gyro.getAttribute(n) ? Number(evalExpr(gyro.getAttribute(n), this.src)) || 0 : 0;
            ctx.translate(g('x'), g('y'));
          }
          const sx = this.attr(el, 'scaleX', 1), sy = this.attr(el, 'scaleY', 1);
          if (sx !== 1 || sy !== 1) {
            const px = w * this.attr(el, 'pivotX', 0.5), py = h * this.attr(el, 'pivotY', 0.5);
            ctx.translate(px, py); ctx.scale(sx, sy); ctx.translate(-px, -py);
          }
          this.children(ctx, el); break;
        }
        case 'Condition': {
          // Primeiro Compare verdadeiro; se nenhum, o Default.
          const ex = {};
          for (const e of el.querySelectorAll(':scope > Expressions > Expression')) ex[e.getAttribute('name')] = !!evalExpr(e.textContent.trim(), this.src);
          const hit = [...el.children].find(c => c.tagName === 'Compare' && ex[c.getAttribute('expression')])
            || [...el.children].find(c => c.tagName === 'Default');
          if (hit) this.children(ctx, hit);
          break;
        }
        case 'AnalogClock':
          ctx.translate(x, y); this.children(ctx, el); break;
        case 'ComplicationSlot': {
          const id = el.getAttribute('slotId');
          const pol = el.querySelector('DefaultProviderPolicy');
          const chosen = this.slotChoice[id];
          const prov = PROVIDERS[chosen || pol?.getAttribute('defaultSystemProvider')] || PROVIDERS.EMPTY;
          // Sem escolha do usuário, vale o tipo que a face pede por padrão.
          const type = !chosen && pol ? pol.getAttribute('defaultSystemProviderType') : prov.type;
          const comp = [...el.children].find(c => c.tagName === 'Complication' && c.getAttribute('type') === type);
          if (!comp) break;
          const saved = {};
          for (const [k, v] of Object.entries(prov)) { saved['COMPLICATION.' + k] = this.src['COMPLICATION.' + k]; this.src['COMPLICATION.' + k] = v; }
          ctx.translate(x, y);
          this.children(ctx, comp);
          Object.assign(this.src, saved);
          break;
        }
        case 'PartImage': {
          const res = el.querySelector('Image').getAttribute('resource');
          const img = res.startsWith('[') ? ICONS[evalExpr(res, this.src)] : this.images[res];
          // Giro e escala (atributo, Transform e Gyro somados), em volta do pivô.
          const ang = this.attr(el, 'angle', 0) + (gv('angle') || 0);
          const sx = this.attr(el, 'scaleX', 1) * (gv('scaleX') ?? 1), sy = this.attr(el, 'scaleY', 1) * (gv('scaleY') ?? 1);
          if (ang || sx !== 1 || sy !== 1) {
            const px = x + w * this.attr(el, 'pivotX', 0.5), py = y + h * this.attr(el, 'pivotY', 0.5);
            ctx.translate(px, py); ctx.rotate(ang * Math.PI / 180); ctx.scale(sx, sy); ctx.translate(-px, -py);
          }
          this.image(ctx, img, x, y, w, h, el.getAttribute('tintColor'));
          break;
        }
        case 'HourHand': case 'MinuteHand': case 'SecondHand': {
          const s = this.src, now = this.now;
          const sec = now.getSeconds() + (el.querySelector('Sweep') ? now.getMilliseconds() / 1000 : 0);
          const deg = t === 'HourHand' ? s.HOUR_0_11_MINUTE * 30 : t === 'MinuteHand' ? (s.MINUTE + sec / 60) * 6 : sec * 6;
          const px = x + w * this.attr(el, 'pivotX', 0.5), py = y + h * this.attr(el, 'pivotY', 0.5);
          ctx.translate(px, py); ctx.rotate(deg * Math.PI / 180); ctx.translate(-px, -py);
          this.image(ctx, this.images[el.getAttribute('resource')], x, y, w, h, el.getAttribute('tintColor'));
          break;
        }
        case 'PartDraw':
          ctx.translate(x, y);
          for (const s of el.children) this.shape(ctx, s);
          break;
        case 'PartText': this.text(ctx, el, x, y, w, h); break;
        case 'TimeText': this.time(ctx, el, x, y, w, h); break;
      }
      ctx.restore();
    }

    paint(ctx, el, path) {
      const fill = el.querySelector(':scope > Fill'), stroke = el.querySelector(':scope > Stroke');
      if (fill) { ctx.fillStyle = color(this.col(fill.getAttribute('color'))); path(); ctx.fill(); }
      if (stroke) {
        ctx.strokeStyle = color(this.col(stroke.getAttribute('color')));
        ctx.lineWidth = Number(stroke.getAttribute('thickness'));
        ctx.lineCap = (stroke.getAttribute('cap') || 'BUTT').toLowerCase();
        path(); ctx.stroke();
      }
    }

    shape(ctx, el) {
      const a = n => this.attr(el, n, 0);
      switch (el.tagName) {
        case 'Ellipse':
          this.paint(ctx, el, () => { ctx.beginPath(); ctx.ellipse(a('x') + a('width') / 2, a('y') + a('height') / 2, a('width') / 2, a('height') / 2, 0, 0, Math.PI * 2); });
          break;
        case 'Rectangle':
          this.paint(ctx, el, () => { ctx.beginPath(); ctx.rect(a('x'), a('y'), a('width'), a('height')); });
          break;
        case 'RoundRectangle':
          this.paint(ctx, el, () => { ctx.beginPath(); ctx.roundRect(a('x'), a('y'), a('width'), a('height'), a('cornerRadiusX')); });
          break;
        case 'Line':
          this.paint(ctx, el, () => { ctx.beginPath(); ctx.moveTo(a('startX'), a('startY')); ctx.lineTo(a('endX'), a('endY')); });
          break;
        case 'Arc': {
          const s = a('startAngle'), e = a('endAngle');
          if (Math.abs(e - s) < 0.01) return;
          const ccw = el.getAttribute('direction') === 'COUNTER_CLOCKWISE';
          const rad = d => (d - 90) * Math.PI / 180;
          this.paint(ctx, el, () => { ctx.beginPath(); ctx.ellipse(a('centerX'), a('centerY'), a('width') / 2, a('height') / 2, 0, rad(s), rad(e), ccw); });
          break;
        }
      }
    }

    fontOf(f) {
      const fam = f.getAttribute('family');
      const family = fam === 'SYNC_TO_DEVICE' ? 'Inter, system-ui, sans-serif' : fam;
      return `${WEIGHTS[f.getAttribute('weight') || 'NORMAL']} ${f.getAttribute('size')}px ${family}`;
    }

    write(ctx, str, f, align, x, y, w, h, tint) {
      if (f.tagName === 'BitmapFont') return this.writeBitmap(ctx, str, f, align, x, y, w, h, tint);
      ctx.font = this.fontOf(f);
      ctx.fillStyle = color(this.col(f.getAttribute('color')));
      ctx.textBaseline = 'middle';
      ctx.textAlign = align === 'START' ? 'left' : align === 'END' ? 'right' : 'center';
      const tx = align === 'START' ? x : align === 'END' ? x + w : x + w / 2;
      ctx.fillText(str, tx, y + h / 2);
    }

    writeBitmap(ctx, str, f, align, x, y, w, h, tint) {
      const map = this.bitmapFonts[f.getAttribute('family')] || {};
      const glyphs = [...str].map(c => map[c]).filter(Boolean);
      if (!glyphs.length) return;
      const k = Number(f.getAttribute('size')) / Math.max(...glyphs.map(g => g.h));
      const total = glyphs.reduce((a, g) => a + g.w * k, 0);
      let cx = align === 'START' ? x : align === 'END' ? x + w - total : x + (w - total) / 2;
      for (const g of glyphs) {
        const gh = g.h * k;
        this.image(ctx, this.images[g.res], cx, y + (h - gh) / 2, g.w * k, gh, tint);
        cx += g.w * k;
      }
    }

    text(ctx, el, x, y, w, h) {
      const text = el.querySelector('Text'), f = text.querySelector('Font, BitmapFont'), tpl = f.querySelector('Template');
      let str = tpl ? tpl.firstChild.nodeValue : f.textContent;
      if (tpl) {
        const params = [...tpl.querySelectorAll('Parameter')].map(p => String(evalExpr(p.getAttribute('expression'), this.src)));
        let i = 0;
        str = str.replace(/%%|%s/g, m => m === '%%' ? '%' : (params[i++] ?? ''));
      }
      str = str.trim();
      if (!tpl && this.strings && str in this.strings) str = this.strings[str];
      this.write(ctx, str, f, text.getAttribute('align') || 'CENTER', x, y, w, h);
    }

    time(ctx, el, x, y, w, h) {
      const fmt = el.getAttribute('format'), hf = el.getAttribute('hourFormat') || 'SYNC_TO_DEVICE';
      let hh = this.now.getHours();
      if (hf === '12') hh = hh % 12 || 12;
      const p2 = n => String(n).padStart(2, '0');
      const str = fmt.replace(/h{1,2}/, m => m.length === 2 ? p2(hh) : hh)
        .replace(/m{1,2}/, m => m.length === 2 ? p2(this.now.getMinutes()) : this.now.getMinutes())
        .replace(/s{1,2}/, m => m.length === 2 ? p2(this.now.getSeconds()) : this.now.getSeconds());
      this.write(ctx, str, el.querySelector('Font, BitmapFont'), el.getAttribute('align') || 'CENTER', x, y, w, h, el.getAttribute('tintColor'));
    }
  }

  global.WFF = { Face, PROVIDERS, loadIcons };
})(window);

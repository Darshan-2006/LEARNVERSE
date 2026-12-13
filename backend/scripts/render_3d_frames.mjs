import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'

const args = process.argv.slice(2)
if (args.length < 1) {
  console.error('Usage: node render_3d_frames.mjs <config.json>')
  process.exit(2)
}

const configPath = path.resolve(args[0])
const cfg = JSON.parse(fs.readFileSync(configPath, 'utf-8'))

const repoRoot = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '../..')
const frontendNodeModules = path.join(repoRoot, 'frontend', 'node_modules')
const threeBuildDir = path.join(frontendNodeModules, 'three', 'build')

const require = createRequire(import.meta.url)
const playwrightPath = path.join(frontendNodeModules, 'playwright', 'index.js')
const { chromium } = require(playwrightPath)

const width = Number(cfg.width || 1280)
const height = Number(cfg.height || 720)
const outDir = path.resolve(cfg.out_dir)
fs.mkdirSync(outDir, { recursive: true })

const launchArgs = [
  '--use-gl=angle',
  '--use-angle=swiftshader',
  '--enable-webgl',
  '--ignore-gpu-blocklist',
  '--no-sandbox',
]

let browser
try {
  browser = await chromium.launch({
    channel: 'msedge',
    headless: true,
    args: launchArgs,
  })
} catch {
  browser = await chromium.launch({
    headless: true,
    args: launchArgs,
  })
}

const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 })

await page.route('http://assets.local/**', async (route) => {
  const reqUrl = new URL(route.request().url())
  const fileName = path.basename(reqUrl.pathname)
  const localPath = path.join(threeBuildDir, fileName)
  if (!localPath.startsWith(threeBuildDir) || !fs.existsSync(localPath)) {
    await route.abort()
    return
  }
  await route.fulfill({
    status: 200,
    contentType: 'application/javascript; charset=utf-8',
    body: fs.readFileSync(localPath),
  })
})

const html = `<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  html, body { margin: 0; padding: 0; overflow: hidden; background: #0B1220; width: 100%; height: 100%; font-family: "Segoe UI", system-ui, sans-serif; }
  canvas { display: block; width: 100%; height: 100%; }
  #hud-top {
    position: fixed; top: 24px; left: 28px; padding: 8px 14px; border-radius: 999px;
    background: rgba(11, 18, 32, 0.72); border: 1px solid rgba(148, 163, 184, 0.28);
    color: #E2E8F0; font-size: 13px; letter-spacing: 0.06em; text-transform: uppercase;
    backdrop-filter: blur(8px);
  }
  #hud-bottom {
    position: fixed; left: 0; right: 0; bottom: 0; padding: 20px 36px 24px;
    background: linear-gradient(180deg, rgba(11, 18, 32, 0) 0%, rgba(11, 18, 32, 0.88) 45%, rgba(7, 12, 22, 0.96) 100%);
    color: #F8FAFC;
  }
  #hud-title { font-size: 26px; font-weight: 700; margin: 0 0 4px 0; letter-spacing: -0.01em; }
  #hud-sub { font-size: 15px; color: #BAE6FD; margin: 0; opacity: 0.92; }
  #hud-eq { display: inline-block; margin-top: 8px; padding: 4px 10px; border-radius: 6px;
    background: rgba(56, 189, 248, 0.14); border: 1px solid rgba(56, 189, 248, 0.35);
    color: #7DD3FC; font-family: Consolas, monospace; font-size: 13px;
  }
</style>
</head>
<body>
  <div id="hud-top"></div>
  <div id="hud-bottom">
    <div id="hud-title"></div>
    <div id="hud-sub"></div>
    <div id="hud-eq" style="display:none;"></div>
  </div>
  <script type="module">
    import * as THREE from 'http://assets.local/three.module.js';

    window.__initLearnverseScene = (cfg) => {
      const spec = cfg.scene_spec || {};
      const width = Number(cfg.width || 1280);
      const height = Number(cfg.height || 720);

      document.getElementById('hud-top').textContent = (cfg.badge_text || 'LEARNVERSE 3D VISUALIZATION');
      document.getElementById('hud-title').textContent = cfg.title || spec.visual_archetype || '';
      document.getElementById('hud-sub').textContent = cfg.subtitle || '';
      const eqEl = document.getElementById('hud-eq');
      if (cfg.formula) {
        eqEl.style.display = 'inline-block';
        eqEl.textContent = cfg.formula;
      }

      const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
      const scaleRes = 0.72;
      renderer.setSize(Math.round(width * scaleRes), Math.round(height * scaleRes), false);
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.18;
      document.body.prepend(renderer.domElement);

      const scene = new THREE.Scene();
      scene.background = new THREE.Color(spec.background_hex || '#0B1220');

      const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 120);

      // Studio 3-point + hemisphere light rig (balanced front/fill/rim so cutaway cores gleam)
      scene.add(new THREE.AmbientLight(0xffffff, 0.82));
      const keyLight = new THREE.DirectionalLight(0xffffff, 1.9);
      keyLight.position.set(9, 12, 9);
      scene.add(keyLight);
      const frontFill = new THREE.DirectionalLight(0xe0f2fe, 0.95);
      frontFill.position.set(-5, 5, 10);
      scene.add(frontFill);
      const rimLight = new THREE.DirectionalLight(0x7dd3fc, 0.95);
      rimLight.position.set(-8, 4, -7);
      scene.add(rimLight);
      const warmBounce = new THREE.DirectionalLight(0xfde68a, 0.55);
      warmBounce.position.set(6, -3, -6);
      scene.add(warmBounce);
      scene.add(new THREE.HemisphereLight(0xe2e8f0, 0x0f172a, 0.55));

      const grid = new THREE.GridHelper(20, 20, 0x1e293b, 0x0f172a);
      grid.position.y = -3.3;
      scene.add(grid);

      const num = (obj, k, d) => (obj && typeof obj[k] === 'number' && Number.isFinite(obj[k]) ? obj[k] : d);
      const arr = (obj, k) => (obj && Array.isArray(obj[k]) ? obj[k].filter((r) => Array.isArray(r) && r.length >= 2) : []);

      const rootGroup = new THREE.Group();
      scene.add(rootGroup);

      const parts = [];
      const cutawayInit = Boolean(cfg.cutaway);

      const ACC_VERT = \`varying vec3 vPos; void main() { vPos = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }\`;
      const ACC_FRAG = \`
        uniform float uTime; uniform float uInner; uniform float uOuter; uniform vec3 uBaseColor; varying vec3 vPos;
        void main() {
          float r = length(vPos.xy);
          float nr = clamp((r - uInner) / max(0.01, (uOuter - uInner)), 0.0, 1.0);
          float ang = atan(vPos.y, vPos.x);
          float swirl = sin(ang * 5.0 - nr * 18.0 + uTime * 2.8) * 0.5 + 0.5;
          float doppler = 0.72 + 0.45 * cos(ang + 0.6);
          vec3 col = mix(vec3(1.0, 0.94, 0.78), mix(uBaseColor, vec3(0.98, 0.55, 0.14), 0.6), smoothstep(0.0, 0.42, nr));
          col = mix(col, vec3(0.45, 0.10, 0.05), smoothstep(0.45, 1.0, nr)) * (0.7 + 0.65 * swirl) * doppler;
          float fade = smoothstep(0.0, 0.08, nr) * (1.0 - smoothstep(0.84, 1.0, nr));
          gl_FragColor = vec4(col * 1.35, fade * 0.94);
        }
      \`;

      for (const comp of (spec.components || [])) {
        const gp = comp.geometry_params || {};
        const grp = new THREE.Group();
        const pos = comp.position || [0, 0, 0];
        const rot = comp.rotation || [0, 0, 0];
        const scale = comp.scale || [1, 1, 1];
        grp.rotation.set(rot[0] || 0, rot[1] || 0, rot[2] || 0);
        grp.scale.set(scale[0] || 1, scale[1] || 1, scale[2] || 1);

        const isFocused = cfg.focus_component_id && comp.id === cfg.focus_component_id;
        const ghost = cutawayInit && Boolean(comp.hide_on_cutaway);
        const effOpacity = ghost ? 0.15 : num(comp, 'opacity', 1.0);
        const mat = new THREE.MeshPhysicalMaterial({
          color: comp.color || '#38BDF8',
          emissive: isFocused ? '#FACC15' : (comp.emissive || '#000000'),
          emissiveIntensity: isFocused ? 0.42 : num(comp, 'emissive_intensity', 0.0),
          transparent: effOpacity < 0.99 || ghost,
          opacity: effOpacity,
          metalness: num(comp, 'metalness', 0.3),
          roughness: num(comp, 'roughness', 0.35),
          clearcoat: num(comp, 'clearcoat', 0.2),
          wireframe: Boolean(comp.wireframe) || ghost,
          side: THREE.DoubleSide,
        });

        const shape = comp.shape || 'cylinder';
        let shaderUniforms = null;
        if (shape === 'sphere') {
          grp.add(new THREE.Mesh(new THREE.SphereGeometry(num(gp, 'radius', 0.9), 36, 28), mat));
        } else if (shape === 'box') {
          grp.add(new THREE.Mesh(new THREE.BoxGeometry(num(gp, 'width', 1.2), num(gp, 'height', 1.2), num(gp, 'depth', 1.2)), mat));
        } else if (shape === 'cone' || shape === 'cone_frustum') {
          const rt = shape === 'cone' ? 0.02 : num(gp, 'radius_top', 0.45);
          const rb = num(gp, 'radius', num(gp, 'radius_bottom', 0.9));
          grp.add(new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, num(gp, 'height', 1.6), 36), mat));
        } else if (shape === 'torus' || shape === 'orbital_ring' || shape === 'gravitational_lens') {
          const g = new THREE.TorusGeometry(num(gp, 'radius', 1.8), num(gp, 'tube', 0.12), 20, 72);
          grp.add(new THREE.Mesh(g, mat));
        } else if (shape === 'lathe_profile') {
          const raw = arr(gp, 'profile');
          const pts = raw.length >= 3
            ? raw.map((p) => new THREE.Vector2(Math.max(0.01, Number(p[0]) || 0.2), Number(p[1]) || 0))
            : [new THREE.Vector2(0.05, -1.2), new THREE.Vector2(0.85, -0.7), new THREE.Vector2(1.0, 0.2), new THREE.Vector2(0.55, 1.2)];
          const lg = new THREE.LatheGeometry(pts, 48);
          lg.computeVertexNormals();
          grp.add(new THREE.Mesh(lg, mat));
        } else if (shape === 'cutaway_shell') {
          const rOut = Math.max(0.25, num(gp, 'radius_outer', num(gp, 'radius', 1.45)));
          const rIn = Math.max(0.08, Math.min(rOut * 0.94, num(gp, 'radius_inner', rOut * 0.87)));
          const h = Math.max(0.3, num(gp, 'height', 2.4));
          const arc = cutawayInit ? Math.min(Math.PI * 1.1, num(gp, 'arc_angle', 3.25)) : Math.min(Math.PI * 1.4, num(gp, 'arc_angle', 4.15));
          const startA = 0.28 * Math.PI;
          const endA = startA + arc;
          const sh = new THREE.Shape();
          sh.absarc(0, 0, rOut, startA, endA, false);
          sh.lineTo(rIn * Math.cos(endA), rIn * Math.sin(endA));
          sh.absarc(0, 0, rIn, endA, startA, true);
          sh.closePath();
          const eg = new THREE.ExtrudeGeometry(sh, { depth: h, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.015, curveSegments: 40 });
          eg.translate(0, 0, -h / 2);
          eg.rotateX(Math.PI / 2);
          eg.computeVertexNormals();
          grp.add(new THREE.Mesh(eg, mat));
        } else if (shape === 'radial_blades') {
          const hubR = num(gp, 'hub_radius', 0.38);
          const tipR = num(gp, 'tip_radius', 1.28);
          const chord = num(gp, 'chord', 0.26);
          const pitch = num(gp, 'pitch', 0.45);
          const count = Math.max(6, Math.min(26, Math.round(num(gp, 'blade_count', 16))));
          const hub = new THREE.Mesh(new THREE.CylinderGeometry(hubR, hubR * 0.92, chord * 1.2, 28), mat);
          hub.rotation.z = Math.PI / 2;
          grp.add(hub);
          const span = Math.max(0.15, tipR - hubR);
          const bg = new THREE.BoxGeometry(chord, span, 0.045);
          for (let i = 0; i < count; i++) {
            const ang = (i / count) * Math.PI * 2;
            const bm = new THREE.Mesh(bg, mat);
            const mid = hubR + span / 2;
            bm.position.set(0, mid * Math.cos(ang), mid * Math.sin(ang));
            bm.rotation.set(ang, pitch, 0);
            grp.add(bm);
          }
        } else if (shape === 'bearing_ring') {
          const r = num(gp, 'radius', 0.95);
          grp.add(new THREE.Mesh(new THREE.TorusGeometry(r, 0.11, 16, 42), mat));
          grp.add(new THREE.Mesh(new THREE.TorusGeometry(r * 0.68, 0.09, 16, 42), mat));
          const bc = Math.max(6, Math.round(num(gp, 'ball_count', 12)));
          for (let i = 0; i < bc; i++) {
            const a = (i / bc) * Math.PI * 2;
            const ball = new THREE.Mesh(new THREE.SphereGeometry(r * 0.11, 14, 14), mat);
            ball.position.set(r * 0.84 * Math.cos(a), r * 0.84 * Math.sin(a), 0);
            grp.add(ball);
          }
        } else if (shape === 'curve_tube' || shape === 'swept_tube') {
          const pts = arr(gp, 'points').map((p) => new THREE.Vector3(Number(p[0]) || 0, Number(p[1]) || 0, Number(p[2]) || 0));
          if (pts.length < 2) pts.push(new THREE.Vector3(-1.4, 0, 0), new THREE.Vector3(0, 0.8, 0), new THREE.Vector3(1.4, 0, 0));
          grp.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 44, num(gp, 'tube_radius', 0.1), 12, false), mat));
        } else if (shape === 'organic_chamber') {
          const rx = num(gp, 'radius_x', num(gp, 'radius', 0.85));
          const ry = num(gp, 'radius_y', rx * 1.25);
          const rz = num(gp, 'radius_z', rx * 0.9);
          const og = new THREE.SphereGeometry(1, 30, 24);
          const pa = og.attributes.position;
          for (let i = 0; i < pa.count; i++) {
            let x = pa.getX(i), y = pa.getY(i), z = pa.getZ(i);
            const n = 1 + 0.08 * Math.sin(y * 3.1 + x * 2.2);
            pa.setXYZ(i, x * rx * n, y * ry * n, z * rz * n);
          }
          og.computeVertexNormals();
          grp.add(new THREE.Mesh(og, mat));
        } else if (shape === 'accretion_disk') {
          const inn = num(gp, 'inner_radius', 1.45);
          const out = num(gp, 'outer_radius', 4.4);
          shaderUniforms = { uTime: { value: 0 }, uInner: { value: inn }, uOuter: { value: out }, uBaseColor: { value: new THREE.Color(comp.color || '#F59E0B') } };
          const sm = new THREE.ShaderMaterial({ vertexShader: ACC_VERT, fragmentShader: ACC_FRAG, uniforms: shaderUniforms, transparent: true, depthWrite: false, side: THREE.DoubleSide });
          const ring = new THREE.Mesh(new THREE.RingGeometry(inn, out, 72, 2), sm);
          ring.rotation.x = -Math.PI / 2;
          grp.add(ring);
        } else if (shape === 'polar_jet') {
          const r = num(gp, 'radius', 0.42), h = num(gp, 'height', 3.2);
          const jm = new THREE.MeshBasicMaterial({ color: comp.color || '#60A5FA', transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide });
          const c1 = new THREE.Mesh(new THREE.ConeGeometry(r, h, 24, 1, true), jm);
          c1.position.y = h * 0.5; c1.rotation.x = Math.PI;
          const c2 = new THREE.Mesh(new THREE.ConeGeometry(r, h, 24, 1, true), jm);
          c2.position.y = -h * 0.5;
          grp.add(c1, c2);
        } else if (shape === 'parametric_wave') {
          const pts = [];
          const w = num(gp, 'length', num(gp, 'width', 6.4));
          const amp = num(gp, 'amplitude', 0.72);
          const harmonics = Math.max(1, Math.min(6, Math.round(num(gp, 'harmonics', 3))));
          for (let i = 0; i <= 64; i++) {
            const u = i / 64;
            let yVal = 0;
            for (let k = 0; k < harmonics; k++) {
              const h = 2 * k + 1;
              yVal += (1 / h) * Math.sin(u * Math.PI * 2 * h);
            }
            pts.push(new THREE.Vector3((u - 0.5) * w, amp * yVal, 0));
          }
          grp.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 64, num(gp, 'tube_radius', 0.085), 12, false), mat));
        } else if (shape === 'bar_array') {
          const heights = arr(gp, 'heights').map((v) => Math.max(0.15, Number(v) || 0.25));
          const count = heights.length > 0 ? heights.length : Math.min(10, Math.max(3, Math.round(num(gp, 'bars', 7))));
          const spacing = num(gp, 'spacing', 0.68);
          const barW = num(gp, 'bar_width', 0.38);
          for (let i = 0; i < count; i++) {
            const h = heights.length > 0 ? heights[i] : Math.max(0.25, 1.8 / (i + 1));
            const box = new THREE.Mesh(new THREE.BoxGeometry(barW, h, barW), mat);
            box.position.set((i - (count - 1) / 2) * spacing, h / 2, 0);
            grp.add(box);
          }
        } else {
          grp.add(new THREE.Mesh(new THREE.CylinderGeometry(num(gp, 'radius_top', 0.65), num(gp, 'radius_bottom', 0.65), num(gp, 'height', 1.6), 32), mat));
        }

        const sepDir = comp.separation_direction && comp.separation_direction.length === 3 ? comp.separation_direction : null;
        const sepDist = Number(comp.separation_distance || 0);
        const offset = sepDir && sepDist > 0.001 ? [sepDir[0] * sepDist, sepDir[1] * sepDist, sepDir[2] * sepDist] : (comp.exploded_offset || [0, 0, 0]);
        rootGroup.add(grp);
        parts.push({ comp, grp, basePos: pos, offset, shaderUniforms });
      }

      // Compute scene bounding box center and focus center
      let targetCenter = new THREE.Vector3(0, 0, 0);
      const focusPart = parts.find((p) => p.comp.id === cfg.focus_component_id);
      if (focusPart) {
        targetCenter.set(focusPart.basePos[0] || 0, focusPart.basePos[1] || 0, focusPart.basePos[2] || 0);
      }

      window.__renderFrameAt = (progress, tSec) => {
        const animMode = cfg.animation_mode || 'orbit';
        let expFactor = Number(cfg.exploded_factor || 0);
        if (animMode === 'explode_sweep' || cfg.camera_shot === 'exploded_reveal') {
          expFactor = Math.max(expFactor, Math.sin(Math.min(1, progress * 1.15) * (Math.PI / 2)) * 1.35);
        }

        for (const p of parts) {
          p.grp.position.set(
            (p.basePos[0] || 0) + (p.offset[0] || 0) * expFactor,
            (p.basePos[1] || 0) + (p.offset[1] || 0) * expFactor,
            (p.basePos[2] || 0) + (p.offset[2] || 0) * expFactor,
          );
          const anim = p.comp.animation || {};
          p.grp.rotation.x = (p.comp.rotation?.[0] || 0) + Number(anim.rotate_x || 0) * tSec;
          p.grp.rotation.y = (p.comp.rotation?.[1] || 0) + Number(anim.rotate_y || 0) * tSec;
          p.grp.rotation.z = (p.comp.rotation?.[2] || 0) + Number(anim.rotate_z || 0) * tSec;
          if (p.shaderUniforms) p.shaderUniforms.uTime.value = tSec;
        }

        const baseCam = (spec.camera_position && spec.camera_position.length === 3) ? spec.camera_position : [6.5, 3.8, 7.2];
        const rBase = Math.max(4.5, Math.hypot(baseCam[0], baseCam[2]));
        const shot = cfg.camera_shot || 'orbit_slow';
        let radius = rBase;
        let elev = baseCam[1] || 3.4;
        let theta = 0.65 + progress * 0.65;
        let lookAt = new THREE.Vector3(0, 0, 0);

        if (shot === 'wide_establishing') {
          radius = rBase * (1.28 - 0.18 * progress);
          elev = baseCam[1] * 1.1;
        } else if (shot === 'dolly_in') {
          radius = rBase * (1.05 - 0.35 * progress);
          lookAt.lerpVectors(new THREE.Vector3(0, 0, 0), targetCenter, progress * 0.7);
        } else if (shot === 'macro_closeup') {
          radius = Math.max(3.2, rBase * 0.56);
          elev = targetCenter.y + 1.4;
          theta = 0.5 + progress * 0.5;
          lookAt.copy(targetCenter);
        } else if (shot === 'cutaway_view') {
          radius = rBase * 0.92;
          elev = 2.6;
          theta = 0.35 + progress * 0.55;
        } else if (shot === 'exploded_reveal') {
          radius = rBase * (1.0 + 0.25 * progress);
          elev = baseCam[1] * 1.05;
        }

        camera.position.set(
          lookAt.x + radius * Math.cos(theta),
          elev,
          lookAt.z + radius * Math.sin(theta),
        );
        camera.lookAt(lookAt);
        renderer.render(scene, camera);

        if (!window.__compCanvas) {
          const cc = document.createElement('canvas');
          cc.width = width;
          cc.height = height;
          window.__compCanvas = cc;
          window.__compCtx = cc.getContext('2d');
        }
        const ctx = window.__compCtx;
        ctx.drawImage(renderer.domElement, 0, 0, width, height);

        // Documentary top-left pill badge
        const badgeText = (cfg.badge_text || 'LEARNVERSE 3D VISUALIZATION').toUpperCase();
        ctx.font = '600 13px "Segoe UI", system-ui, sans-serif';
        const bw = Math.min(width - 80, ctx.measureText(badgeText).width + 28);
        ctx.fillStyle = 'rgba(11, 18, 32, 0.78)';
        ctx.strokeStyle = 'rgba(148, 163, 184, 0.35)';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.roundRect(28, 22, bw, 32, 16);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = '#E2E8F0';
        ctx.fillText(badgeText, 42, 43);

        // Lower-third documentary gradient banner
        const barH = cfg.formula ? 126 : 96;
        const grad = ctx.createLinearGradient(0, height - barH - 20, 0, height);
        grad.addColorStop(0, 'rgba(7, 12, 22, 0)');
        grad.addColorStop(0.35, 'rgba(11, 18, 32, 0.86)');
        grad.addColorStop(1, 'rgba(7, 12, 22, 0.96)');
        ctx.fillStyle = grad;
        ctx.fillRect(0, height - barH - 20, width, barH + 20);

        ctx.fillStyle = '#F8FAFC';
        ctx.font = '700 25px "Segoe UI", system-ui, sans-serif';
        ctx.fillText((cfg.title || '').slice(0, 72), 36, height - barH + 34);

        ctx.fillStyle = '#BAE6FD';
        ctx.font = '400 15px "Segoe UI", system-ui, sans-serif';
        ctx.fillText((cfg.subtitle || '').slice(0, 108), 36, height - barH + 60);

        if (cfg.formula) {
          ctx.font = '600 13px Consolas, monospace';
          const fTxt = String(cfg.formula).slice(0, 80);
          const fw = Math.min(width - 72, ctx.measureText(fTxt).width + 20);
          ctx.fillStyle = 'rgba(56, 189, 248, 0.16)';
          ctx.strokeStyle = 'rgba(56, 189, 248, 0.42)';
          ctx.beginPath();
          ctx.roundRect(36, height - 38, fw, 24, 6);
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = '#7DD3FC';
          ctx.fillText(fTxt, 46, height - 21);
        }

        return window.__compCanvas.toDataURL('image/jpeg', 0.93).split(',')[1];
      };
    };
  </script>
</body>
</html>`

try {
  await page.setContent(html, { waitUntil: 'load' })
  await page.evaluate((payload) => {
    window.__initLearnverseScene(payload)
  }, cfg)

  const fps = Math.max(5, Math.min(12, Number(cfg.fps || 6)))
  const duration = Math.max(2.0, Math.min(25.0, Number(cfg.duration_seconds || 5.0)))
  const totalFrames = Math.max(10, Math.min(32, Math.round(fps * duration)))

  for (let i = 0; i < totalFrames; i++) {
    const progress = totalFrames > 1 ? i / (totalFrames - 1) : 0
    const tSec = i / fps
    const b64 = await page.evaluate(({ p, t }) => window.__renderFrameAt(p, t), {
      p: progress,
      t: tSec,
    })
    const framePath = path.join(outDir, `frame_${String(i).padStart(4, '0')}.jpg`)
    fs.writeFileSync(framePath, Buffer.from(b64, 'base64'))
  }

  console.log(JSON.stringify({ rendered_frames: totalFrames, fps, width, height }))
} finally {
  await page.close().catch(() => {})
  await Promise.race([
    browser.close().catch(() => {}),
    new Promise((resolve) => setTimeout(resolve, 2500)),
  ])
  process.exit(0)
}

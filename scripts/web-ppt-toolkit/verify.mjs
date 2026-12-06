import { createRequire } from 'node:module';
import fs from 'node:fs';
const req = createRequire(import.meta.url);
const pkgs = ['pptxgenjs','@slidev/cli','@marp-team/marp-cli','reveal.js','motion','gsap','lenis','animejs','@formkit/auto-animate','lottie-web','three','@react-spring/web','@theatre/core','tsparticles','pixi.js','tailwindcss','lucide','@tabler/icons','echarts','chart.js','mermaid','@iconify/iconify','@radix-ui/react-slot','@playwright/test','@playwright/mcp','lighthouse','web-vitals','sharp','vite','@axe-core/playwright'];
for (const p of pkgs) {
  let ver = '?', how = '';
  try { ver = JSON.parse(fs.readFileSync(new URL(`./node_modules/${p}/package.json`, `file://${process.cwd()}/`))).version; } catch {}
  try { req.resolve(p); how = 'require.resolve OK'; }
  catch { try { import.meta.resolve(p); how = 'import.resolve OK'; } catch(e) { how = 'RESOLVE FAIL: ' + e.code; } }
  console.log(`${p}\t${ver}\t${how}`);
}

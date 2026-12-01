#!/usr/bin/env node
/**
 * Export a registered Hakka-TshetUinh schema for upstream submission to nk2028/tshet-uinh-examples.
 */

import { execFileSync } from 'node:child_process';
import { copyFileSync, existsSync, mkdirSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '..');

function main() {
  const args = process.argv.slice(2);
  let slug = null;
  let outDir = path.join(REPO_ROOT, 'dist', 'upstream');

  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--out-dir') outDir = path.resolve(args[++i]);
    else if (args[i] === '--help' || args[i] === '-h') {
      console.log('Usage: node scripts/export_upstream.mjs <dialect-slug> [--out-dir <path>]');
      process.exit(0);
    } else if (!args[i].startsWith('--') && !slug) {
      slug = args[i];
    } else {
      console.error(`[error] Invalid argument: ${args[i]}`);
      process.exit(2);
    }
  }

  if (!slug) {
    console.error('[error] Missing <dialect-slug>. See dialects.json.');
    process.exit(2);
  }

  const reg = JSON.parse(readFileSync(path.join(REPO_ROOT, 'dialects.json'), 'utf-8'));
  const entry = reg.dialects.find(d => d.slug === slug);
  if (!entry) {
    console.error(`[error] Unknown dialect slug '${slug}'`);
    process.exit(1);
  }
  if (!entry.upstreamId) {
    console.error(`[error] Dialect '${slug}' does not have an upstreamId configured in dialects.json.`);
    process.exit(1);
  }

  const src = path.join(REPO_ROOT, 'schemas', `${slug}.js`);
  if (!existsSync(src)) {
    console.error(`[error] Schema not implemented yet: ${src}`);
    process.exit(1);
  }

  execFileSync('npx', ['eslint', src], { cwd: REPO_ROOT, stdio: 'inherit' });
  mkdirSync(outDir, { recursive: true });
  const dest = path.join(outDir, `${entry.upstreamId}.js`);
  copyFileSync(src, dest);
  console.log(`[ok] Exported ${slug} -> ${dest}`);
}

main();

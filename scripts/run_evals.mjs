#!/usr/bin/env node
/**
 * Evaluate implemented Hakka TshetUinh deriver schemas against Hakka-Char-Tables.
 * Runs full evaluation + heldout fold 0/5 via `eval_deriver.mjs`, stores per-dialect
 * JSON and strict 1-to-1 exception TSVs under `eval/`, and writes `eval/summary.json`.
 */

import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '..');

function parseArgs(argv) {
  const opts = { dialects: [], charTablesDir: null, skillsDir: null };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--dialect') {
      while (i + 1 < argv.length && !argv[i + 1].startsWith('--')) {
        opts.dialects.push(argv[++i]);
      }
    } else if (a === '--char-tables-dir') {
      opts.charTablesDir = argv[++i];
    } else if (a === '--skills-dir') {
      opts.skillsDir = argv[++i];
    } else if (a === '--help' || a === '-h') {
      console.log('Usage: node scripts/run_evals.mjs [--dialect <slug...>] [--char-tables-dir <dir>] [--skills-dir <dir>]');
      process.exit(0);
    } else {
      console.error(`[error] Unknown flag: ${a}`);
      process.exit(2);
    }
  }
  return opts;
}

function resolveDir(cliVal, envName, defaultRel, label) {
  const raw = cliVal || process.env[envName] || path.resolve(REPO_ROOT, defaultRel);
  const abs = path.resolve(raw);
  if (!existsSync(abs)) {
    console.error(`[error] Missing ${label} directory: ${abs} (set ${envName} or pass CLI flag).`);
    process.exit(1);
  }
  return abs;
}

function runEval(evalScript, baseArgs) {
  const stdout = execFileSync(process.execPath, [evalScript, ...baseArgs, '--json'], {
    encoding: 'utf-8',
    maxBuffer: 16 * 1024 * 1024,
  });
  return JSON.parse(stdout);
}

function main() {
  const args = parseArgs(process.argv);
  const reg = JSON.parse(readFileSync(path.join(REPO_ROOT, 'dialects.json'), 'utf-8'));
  const tablesDir = resolveDir(args.charTablesDir, 'HAKKA_CHAR_TABLES_DIR', reg.charTablesDefaultDir, 'Hakka-Char-Tables data');
  const skillsDir = resolveDir(args.skillsDir, 'SINITIC_LEXICON_SKILLS_DIR', reg.skillsDefaultDir, 'sinitic-lexicon-skills');
  const evalScript = path.join(skillsDir, 'skills', 'dialect-tshet-uinh-deriver', 'scripts', 'eval_deriver.mjs');

  if (!existsSync(evalScript)) {
    console.error(`[error] eval_deriver.mjs not found at ${evalScript}`);
    process.exit(1);
  }

  const evalDir = path.join(REPO_ROOT, 'eval');
  mkdirSync(evalDir, { recursive: true });

  const filterSet = args.dialects.length ? new Set(args.dialects) : null;
  const results = [];

  for (const d of reg.dialects) {
    if (filterSet && !filterSet.has(d.slug)) continue;
    const schemaPath = path.join(REPO_ROOT, 'schemas', `${d.slug}.js`);
    if (!existsSync(schemaPath)) continue;

    const charPath = path.join(tablesDir, d.charTable);
    if (!existsSync(charPath)) {
      console.error(`[error] Missing char table for ${d.slug}: ${charPath}`);
      process.exit(1);
    }

    const optJson = JSON.stringify(d.evalOptions || {});
    const excPath = path.join(evalDir, `${d.slug}.exceptions.tsv`);
    const commonArgs = [
      '--deriver', schemaPath,
      '--chars', charPath,
      '--preset', d.preset || 'hakka_taiwan',
      '--options', optJson,
    ];

    const fullData = runEval(evalScript, [...commonArgs, '--out-exceptions', excPath]);
    const heldoutData = runEval(evalScript, [...commonArgs, '--heldout-mod', '5', '--heldout-fold', '0']);

    const merged = {
      slug: d.slug,
      name: d.name,
      subgroup: d.subgroup,
      upstreamId: d.upstreamId,
      options: d.evalOptions || {},
      ...fullData,
      heldoutFold0: heldoutData.eval,
    };

    writeFileSync(path.join(evalDir, `${d.slug}.json`), JSON.stringify(merged, null, 2) + '\n', 'utf-8');
    const a = merged.eval.allChars;
    const s = merged.eval.strict1to1;
    const h = merged.heldoutFold0.allChars;
    console.log(`[ok] ${d.slug}: LOC=${merged.effectiveLines} | All=${a.layer1Pct}%/${a.unionPct}% (Heldout5=${h.unionPct}%) | 1to1 Ini=${s.iniPct}% Fin=${s.finPct}% Tone=${s.tonePct}%`);
    results.push(merged);
  }

  if (!filterSet || existsSync(path.join(evalDir, 'summary.json'))) {
    const allSummaries = [];
    for (const d of reg.dialects) {
      const p = path.join(evalDir, `${d.slug}.json`);
      if (existsSync(p)) allSummaries.push(JSON.parse(readFileSync(p, 'utf-8')));
    }
    writeFileSync(path.join(evalDir, 'summary.json'), JSON.stringify({ generatedAt: new Date().toISOString(), results: allSummaries }, null, 2) + '\n', 'utf-8');
  } else {
    writeFileSync(path.join(evalDir, 'summary.json'), JSON.stringify({ generatedAt: new Date().toISOString(), results }, null, 2) + '\n', 'utf-8');
  }
}

main();

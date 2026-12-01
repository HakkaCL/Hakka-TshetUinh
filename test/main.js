import { existsSync, readdirSync, readFileSync } from 'node:fs';
import util from 'node:util';

import { 資料, 音韻地位 } from 'tshet-uinh';
import * as HakkaTshetUinh from '../dist/index.js';

const registry = JSON.parse(readFileSync('dialects.json', 'utf-8'));
const schemaDirFiles = new Set(readdirSync('./schemas').filter(f => f.endsWith('.js')));

let passed = 0;
let total = 0;

for (const d of registry.dialects) {
  const filename = `${d.slug}.js`;
  const hasFile = existsSync(`./schemas/${filename}`);
  if (d.status === 'implemented' && !hasFile) {
    console.error(`Expected schema file missing for implemented dialect: ${filename}`);
    process.exit(1);
  }
  if (!hasFile) continue;
  schemaDirFiles.delete(filename);

  const scheme = HakkaTshetUinh[d.schemaId];
  if (!scheme) {
    console.error(`Missing export ${d.schemaId} in dist/index.js`);
    process.exit(1);
  }
  if (d.upstreamId && d.upstreamId !== d.schemaId && HakkaTshetUinh[d.upstreamId] !== scheme) {
    console.error(`Upstream alias ${d.upstreamId} does not match ${d.schemaId}`);
    process.exit(1);
  }

  console.log(`Testing: ${d.slug} (${d.name}, export=${d.schemaId})`);
  total++;

  try {
    const deriver = scheme();
    const positions = Array.from(資料.iter音韻地位());
    for (const pos of positions) {
      const res = deriver(pos);
      if (typeof res !== 'string' || !res.trim()) {
        throw new Error(`Empty/non-string result at ${pos.描述}: ${util.inspect(res)}`);
      }
    }

    if (d.testCase) {
      const [posDesc, expected] = d.testCase;
      const samplePos = 音韻地位.from描述(posDesc);
      const actual = deriver(samplePos);
      if (actual !== expected) {
        throw new Error(`At ${posDesc}: expected ${util.inspect(expected)}, got ${util.inspect(actual)}`);
      }
    }

    const cfg = scheme.方案設定();
    const 音標Opt = (cfg.列表 || []).find(item => Array.isArray(item) && item[0] === '音標');
    const 標調Opt = (cfg.列表 || []).find(item => Array.isArray(item) && item[0] === '標調方式');
    if (音標Opt && Array.isArray(音標Opt[1])) {
      const samplePos = 音韻地位.from描述('書開三宵上');
      const toneVariants = (標調Opt && Array.isArray(標調Opt[1])) ? 標調Opt[1].slice(1) : [null];
      for (const variant of 音標Opt[1].slice(1)) {
        for (const toneMode of toneVariants) {
          const opts = toneMode ? { 音標: variant, 標調方式: toneMode } : { 音標: variant };
          const out = scheme(opts)(samplePos);
          if (typeof out !== 'string' || !out.trim()) {
            throw new Error(`Option 音標=${variant}, 標調=${toneMode} returned empty result`);
          }
        }
      }
    }

    passed++;
  } catch (err) {
    console.error(`  FAIL (${d.slug}): ${err.message}`);
  }
}

if (schemaDirFiles.size > 0) {
  console.error('Untested schema files in schemas/:', [...schemaDirFiles]);
  process.exit(1);
}

console.log(`${passed}/${total} implemented Hakka schemata passed (3,804 positions each).`);
if (passed < total) process.exit(1);

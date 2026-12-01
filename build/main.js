import { appendFileSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

mkdirSync('./dist', { recursive: true });

writeFileSync('./dist/index.js', /* js */ `\
import TshetUinh from 'tshet-uinh';
import { 推導方案 } from 'tshet-uinh-deriver-tools';

export function from字頭(schema, 字頭, 選項) {
  return TshetUinh.資料.query字頭(字頭).map(條目 => {
    if (Array.isArray(schema)) {
      條目.推導結果 = schema.map((s, i) => _schemata[s]((Array.isArray(選項) && 選項[i]) || 選項?.[s])(條目.音韻地位, 條目.字頭));
      條目.推導結果.forEach((結果, i) => { 條目.推導結果[schema[i]] = 結果; });
    } else {
      條目.推導結果 = _schemata[schema](選項)(條目.音韻地位, 條目.字頭);
    }
    return 條目;
  });
}
`);

writeFileSync('./dist/index.d.ts', /* ts */ `\
import TshetUinh from 'tshet-uinh';
import { 推導方案 } from 'tshet-uinh-deriver-tools';

type 推導選項 = Readonly<Record<string, unknown>> | undefined;
interface 字頭檢索及推導結果<T extends Schema | readonly Schema[]> extends TshetUinh.資料.檢索結果 {
  推導結果: T extends readonly Schema[] ? { -readonly [K in keyof T]: string } & { -readonly [K in T[number]]: string } : string;
}

export function from字頭<const T extends Schema | readonly Schema[]>(
  schema: T,
  字頭: string,
  選項?: T extends readonly Schema[] ? { readonly [K in keyof T]?: 推導選項 } | { readonly [K in T[number]]?: 推導選項 } : 推導選項,
): 字頭檢索及推導結果<T>[];
`);

const registry = JSON.parse(readFileSync('dialects.json', 'utf-8'));
const schemaDirFiles = new Set(readdirSync('./schemas').filter(f => f.endsWith('.js')));
const exportEntries = [];
const allKeys = [];

for (const d of registry.dialects) {
  const relFile = `${d.slug}.js`;
  const fullPath = path.join('./schemas', relFile);
  if (!existsSync(fullPath)) {
    if (d.status === 'implemented') {
      console.error(`Missing implemented schema file: ${fullPath}`);
      process.exit(1);
    }
    continue;
  }
  schemaDirFiles.delete(relFile);

  const content = readFileSync(fullPath, 'utf-8').replace(/\r\n/g, '\n');
  const match = content.match(/^\/\*(.+?)\*\/(.+)$/s);
  if (!match) {
    console.error(`Schema ${fullPath} must begin with /* ... */ header comment`);
    process.exit(1);
  }
  const [, description, code] = match;

  appendFileSync('./dist/index.js', /* js */ `
export const ${d.schemaId} = new 推導方案(function (選項, 音韻地位, 字頭) {
${code.trim()}
});
`);
  exportEntries.push(d.schemaId);
  allKeys.push(d.schemaId);

  appendFileSync('./dist/index.d.ts', /* ts */ `
/**
 * ${description.trim()}
 */
export const ${d.schemaId}: 推導方案<string>;
`);

  if (d.upstreamId && d.upstreamId !== d.schemaId) {
    appendFileSync('./dist/index.js', `export const ${d.upstreamId} = ${d.schemaId};\n`);
    appendFileSync('./dist/index.d.ts', `export const ${d.upstreamId}: 推導方案<string>;\n`);
    exportEntries.push(d.upstreamId);
    allKeys.push(d.upstreamId);
  }
}

if (schemaDirFiles.size > 0) {
  console.error('Unregistered schema files in schemas/:', [...schemaDirFiles]);
  process.exit(1);
}

appendFileSync('./dist/index.js', `\nconst _schemata = { ${exportEntries.join(', ')} };\n`);
appendFileSync('./dist/index.d.ts', `\ntype Schema = '${allKeys.join("' | '")}';\n`);
console.log(`Built dist/index.{js,d.ts} with ${allKeys.length} exported identifiers.`);

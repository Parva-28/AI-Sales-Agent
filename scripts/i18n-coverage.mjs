// Lists every t('...') key used in src/ that has no translation, so "the interface is
// translated" is something you can check rather than assert.
//   node scripts/i18n-coverage.mjs
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';

const walk = (dir) => readdirSync(dir).flatMap((name) => {
  const path = join(dir, name);
  return statSync(path).isDirectory() ? walk(path) : /\.(tsx?|jsx?)$/.test(name) ? [path] : [];
});

const unescape = (s) => s.replace(/\\(['"\\])/g, '$1');
const known = new Set();
for (const file of ['src/lib/i18n.tsx', 'src/lib/i18n-text.ts', ...walk('src/lib/i18n')]) {
  const src = readFileSync(file, 'utf8');
  for (const m of src.matchAll(/^\s*(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)"|([A-Za-z_][A-Za-z0-9_]*))\s*:\s*\{/gm)) {
    known.add(unescape(m[1] ?? m[2] ?? m[3]));
  }
}

const used = new Map();
for (const file of walk('src').filter((f) => !/i18n(-text)?\.tsx?$|[\\/]i18n[\\/]/.test(f))) {
  const src = readFileSync(file, 'utf8');
  for (const m of src.matchAll(/\bt\(\s*(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")/g)) {
    const key = unescape(m[1] ?? m[2]);
    if (!used.has(key)) used.set(key, file.replace(/\\/g, '/'));
  }
}

const missing = [...used].filter(([key]) => !known.has(key));
for (const [key, file] of missing) console.log(`MISSING  ${file}  ${JSON.stringify(key)}`);
console.log(`\n${used.size} keys used, ${used.size - missing.length} translated, ${missing.length} missing.`);
process.exit(missing.length ? 1 : 0);

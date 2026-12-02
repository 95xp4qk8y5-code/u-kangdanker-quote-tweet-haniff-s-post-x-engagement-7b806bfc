// Deterministic Node 22 entry for the make.fun X engagement race:
// reads POST.json from MAKEFUN_BOT_DIR (default /bot), validates the X status URL,
// and writes canonical JSON to MAKEFUN_OUTPUT_DIR (default /output)/POST.json.

import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const BOT_DIR = process.env.MAKEFUN_BOT_DIR ?? '/bot';
const OUTPUT_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';

const X_STATUS_URL_RE =
  /^https:\/\/(?:(?:www|mobile)\.)?(?:x\.com|twitter\.com)\/(?:i\/web|[A-Za-z0-9_]{1,15})\/status\/([0-9]+)(?:[/?#].*)?$/;

function readAndValidatePost(path: string): { url: string } {
  const raw = readFileSync(path, 'utf8');
  const parsed: unknown = JSON.parse(raw);
  if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) {
    throw new Error('POST.json must contain a JSON object');
  }
  const url = (parsed as Record<string, unknown>).url;
  if (typeof url !== 'string' || !X_STATUS_URL_RE.test(url)) {
    throw new Error(`Invalid X status URL in POST.json: ${String(url)}`);
  }
  return { url };
}

try {
  const post = readAndValidatePost(join(BOT_DIR, 'POST.json'));
  mkdirSync(OUTPUT_DIR, { recursive: true });
  writeFileSync(join(OUTPUT_DIR, 'POST.json'), `${JSON.stringify(post)}\n`, 'utf8');
} catch (err) {
  console.error(`Failed to process POST.json from ${BOT_DIR}: ${(err as Error).message}`);
  process.exit(1);
}

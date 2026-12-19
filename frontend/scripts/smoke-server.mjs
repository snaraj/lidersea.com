// Start the shipped Go binary with temporary UI doubles, never a dev server.
// No real portfolio media is embedded, copied to Git, or needed by CI.
import { spawn } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { imageFixture, videoFixture } from '../tests/browser/media-fixtures.mjs';

const binary = process.env.LIDERSEA_SMOKE_BINARY;
if (!binary) throw new Error('LIDERSEA_SMOKE_BINARY must name the built Go server.');
const catalog = JSON.parse(readFileSync(new URL('../src/portfolio.json', import.meta.url), 'utf8'));
const root = mkdtempSync(join(tmpdir(), 'lidersea-ui-media-'));
const cleanup = () => rmSync(root, { recursive: true, force: true });
process.once('exit', cleanup);
function populate(value) {
  if (typeof value === 'string' && value.startsWith('/media/immutable/')) {
    const match = /^\/media\/immutable\/([a-f0-9]{64})\/([a-zA-Z0-9_.-]+\.(webp|mp4))$/.exec(value);
    if (!match) throw new Error('Unexpected catalog media path in UI fixture setup.');
    mkdirSync(join(root, match[1]), { recursive: true });
    writeFileSync(join(root, match[1], match[2]), match[3] === 'mp4' ? videoFixture : imageFixture);
  } else if (value && typeof value === 'object') Object.values(value).forEach(populate);
}
populate(catalog);
const child = spawn(binary, [], { stdio: 'inherit', env: { ...process.env, MEDIA_ENABLED: 'true', MEDIA_ROOT: root, MEDIA_MAX_CONCURRENT: '16' } });
for (const signal of ['SIGINT', 'SIGTERM']) process.once(signal, () => child.kill(signal));
child.once('error', (error) => { console.error(error.message); process.exitCode = 1; });
child.once('exit', (code) => { process.exitCode = code ?? 1; });

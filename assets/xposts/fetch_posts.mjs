// Pull X posts through X's public embed endpoint (no login needed).
// Usage: node fetch_posts.mjs [id ...]   (no ids = every id in ../posts.json)
// Saves posts/<id>/post.json, avatar.jpg and media_N.jpg next to this tools folder.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const UA = { 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)' };
const token = id => ((Number(id) / 1e15) * Math.PI).toString(36).replace(/(0+|\.)/g, '');

async function get(url, binary = false) {
  for (let i = 0; i < 4; i++) {
    const r = await fetch(url, { headers: UA });
    if (r.ok) return binary ? Buffer.from(await r.arrayBuffer()) : r.json();
    if (r.status !== 429) throw new Error(`${r.status} ${url}`);
    await new Promise(res => setTimeout(res, 3000 * (i + 1)));
  }
  throw new Error(`rate limited: ${url}`);
}

async function pull(id) {
  const dir = path.join(ROOT, 'posts', id);
  fs.mkdirSync(dir, { recursive: true });
  const j = await get(`https://cdn.syndication.twimg.com/tweet-result?id=${id}&lang=en&token=${token(id)}`);
  if (j.__typename !== 'Tweet') throw new Error(`${id}: ${j.__typename || 'no tweet'} (deleted or protected?)`);
  fs.writeFileSync(path.join(dir, 'post.json'), JSON.stringify(j, null, 2));
  const av = j.user.profile_image_url_https.replace('_normal.', '_400x400.');
  fs.writeFileSync(path.join(dir, 'avatar.jpg'), await get(av, true));
  const media = j.mediaDetails || [];
  for (let i = 0; i < media.length; i++) {
    const u = media[i].media_url_https;           // photo, or the poster frame of a video/gif
    fs.writeFileSync(path.join(dir, `media_${i}.jpg`), await get(`${u}?name=large`, true));
  }
  // quoted post, if any (rendered as a nested card)
  if (j.quoted_tweet) fs.writeFileSync(path.join(dir, 'quoted.json'), JSON.stringify(j.quoted_tweet, null, 2));
  return `${id}  @${j.user.screen_name}  ${media.length} media  "${j.text.slice(0, 70).replace(/\n/g, ' ')}"`;
}

const cfg = JSON.parse(fs.readFileSync(path.join(ROOT, 'posts.json'), 'utf8'));
const ids = process.argv.slice(2).length ? process.argv.slice(2) : cfg.map(p => p.id);
for (const id of ids) {
  try { console.log(await pull(id)); } catch (e) { console.log(`FAIL ${id}: ${e.message}`); }
}

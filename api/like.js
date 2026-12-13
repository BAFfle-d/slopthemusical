// Like counter for blog posts (no dislikes).
// GET  /api/like?slug=<slug>                 -> { count }
// POST /api/like?slug=<slug>&action=like      -> { count }
// POST /api/like?slug=<slug>&action=unlike    -> { count }
//
// Storage: Upstash Redis over its REST API, no packages needed. Add the
// "Upstash for Redis" integration to this Vercel project and it sets the
// env vars below (either naming works). Without them this returns 503 and
// the page simply hides the count.
const crypto = require('crypto');
const SLUGS = require('./_slugs.json');

// The integration may add a custom prefix (e.g. STORAGE_KV_REST_API_URL), so
// accept any variable ending in one of the standard names.
function envEnding(suffixes) {
  for (const sfx of suffixes) {
    if (process.env[sfx]) return process.env[sfx];
    const k = Object.keys(process.env).find((n) => n.endsWith('_' + sfx) && process.env[n]);
    if (k) return process.env[k];
  }
  return '';
}
const URL_ = envEnding(['KV_REST_API_URL', 'UPSTASH_REDIS_REST_URL']);
const TOKEN = envEnding(['KV_REST_API_TOKEN', 'UPSTASH_REDIS_REST_TOKEN']);

async function pipeline(cmds) {
  const r = await fetch(URL_.replace(/\/$/, '') + '/pipeline', {
    method: 'POST',
    headers: { Authorization: 'Bearer ' + TOKEN, 'Content-Type': 'application/json' },
    body: JSON.stringify(cmds),
  });
  if (!r.ok) throw new Error('redis ' + r.status);
  return (await r.json()).map((x) => x.result);
}

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  const slug = String((req.query && req.query.slug) || '');
  if (!SLUGS.includes(slug)) return res.status(404).json({ error: 'unknown post' });
  if (!URL_ || !TOKEN) return res.status(503).json({ error: 'likes not configured' });

  const countKey = 'likes:' + slug;
  try {
    if (req.method === 'GET') {
      const [n] = await pipeline([['GET', countKey]]);
      return res.status(200).json({ count: Number(n) || 0 });
    }
    if (req.method !== 'POST') return res.status(405).json({ error: 'method' });

    // One like per visitor per post: remember a hash of the IP, never the IP itself.
    const ip = String(req.headers['x-forwarded-for'] || '').split(',')[0].trim() || 'unknown';
    const who = crypto.createHash('sha256').update(ip + '|' + slug).digest('hex').slice(0, 32);
    const voterKey = 'liked:' + slug + ':' + who;
    const action = req.query.action === 'unlike' ? 'unlike' : 'like';

    if (action === 'like') {
      const [set] = await pipeline([['SET', voterKey, '1', 'NX', 'EX', String(60 * 60 * 24 * 365)]]);
      if (set === 'OK') await pipeline([['INCR', countKey]]);
    } else {
      const [del] = await pipeline([['DEL', voterKey]]);
      if (del === 1) {
        const [n] = await pipeline([['DECR', countKey]]);
        if (Number(n) < 0) await pipeline([['SET', countKey, '0']]);
      }
    }
    const [n] = await pipeline([['GET', countKey]]);
    return res.status(200).json({ count: Math.max(0, Number(n) || 0) });
  } catch (e) {
    return res.status(502).json({ error: 'storage unavailable' });
  }
};

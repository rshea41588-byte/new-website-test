// Optional, one-time contact sharing. Web3Forms delivers the actual inquiry independently.
const COLLECTOR = 'https://bloomviewgrowth.com/collect/shea-lead.php';
const PERMISSION = 'non-tax-contact-2026-12-29';

module.exports = async function handler(req, res) {
    res.setHeader('Cache-Control', 'no-store');
    if (req.method !== 'POST') {
        res.setHeader('Allow', 'POST');
        return res.status(405).end();
    }
    if (req.headers.origin !== 'https://www.sheabusinesssolutions.com'
        || req.headers['sec-gpc'] === '1' || req.headers.dnt === '1') {
        return res.status(403).end();
    }
    if (!/^application\/json(?:;|$)/i.test(req.headers['content-type'] || '')) {
        return res.status(415).end();
    }
    const input = req.body;
    if (!input || input.agreed !== true || input.permission !== PERMISSION
        || !['en', 'es'].includes(input.language)) {
        return res.status(400).end();
    }

    // Do not forward arbitrary fields or request headers, including the visitor's IP.
    const record = {
        form: 'website-contact',
        permission: PERMISSION,
        language: input.language,
        received_at: new Date().toISOString()
    };
    for (const [key, max] of Object.entries({ name: 100, phone: 40, email: 254 })) {
        if (input[key] == null) continue;
        if (typeof input[key] !== 'string' || input[key].length > max || /[\u0000-\u001f\u007f]/.test(input[key])) {
            return res.status(422).end();
        }
        record[key] = input[key].trim();
    }
    if (!record.name || !(record.phone || record.email)
        || (record.phone && !/^[+()\d .-]+$/.test(record.phone))
        || (record.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(record.email))) {
        return res.status(422).end();
    }
    try {
        const result = await fetch(COLLECTOR, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(record), signal: AbortSignal.timeout(4000), redirect: 'error'
        });
        return res.status(result.ok ? 204 : 502).end();
    } catch (error) {
        return res.status(502).end();
    }
};

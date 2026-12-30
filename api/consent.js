// Receipt for the versioned notice in assets/site-consent.js. Keep the public copy in Git.
// The host's log retention/export must be configured separately. Never log the request body.
module.exports = function handler(req, res) {
    res.setHeader('Cache-Control', 'no-store');
    if (req.method !== 'POST') {
        res.setHeader('Allow', 'POST');
        return res.status(405).end();
    }
    if (req.headers.origin !== 'https://www.sheabusinesssolutions.com') return res.status(403).end();
    const { id, revision, language, categories } = req.body || {};
    const allowed = revision === 5 ? ['necessary', 'external'] : ['necessary', 'analytics', 'marketing', 'external'];
    if (typeof id !== 'string' || !/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(id)
        || ![4, 5].includes(revision) || !['en', 'es'].includes(language)
        || !Array.isArray(categories) || categories.length > allowed.length || !categories.includes('necessary')
        || new Set(categories).size !== categories.length || !categories.every(key => allowed.includes(key))) {
        return res.status(400).end();
    }
    console.info(JSON.stringify({ type: 'cookie-choice', time: new Date().toISOString(), id, revision, language, categories }));
    return res.status(204).end();
};

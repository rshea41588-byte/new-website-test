// Offline contract tests for the two local Vercel handlers. No outgoing traffic.
const assert = require('node:assert/strict');
const { test } = require('node:test');
const lead = require('../api/lead-log');
const receipt = require('../api/consent');

const headers = { origin: 'https://www.sheabusinesssolutions.com', 'content-type': 'application/json' };
const consent = { agreed: true, permission: 'non-tax-contact-2026-12-29', language: 'en' };
const contact = { name: 'Example Person', phone: '2025550123' };

async function request(handler, body, extra = {}, method = 'POST') {
    const response = {
        headers: {},
        setHeader(key, value) { this.headers[key] = value; },
        status(value) { this.code = value; return this; },
        end() { return this.code; }
    };
    const result = await handler({ headers: { ...headers, ...extra }, method, body }, response);
    assert.equal(response.headers['Cache-Control'], 'no-store');
    return result;
}

test('agency copy requires explicit current permission and is limited to the listed fields', async t => {
    const outgoing = [];
    t.mock.method(global, 'fetch', async (url, init) => {
        outgoing.push({ url, ...init });
        return { ok: true };
    });
    const permitted = { ...consent, ...contact };
    assert.equal(await request(lead, permitted, {}, 'GET'), 405);
    assert.equal(await request(lead, permitted, { origin: 'https://example.invalid' }), 403);
    for (const flag of ['sec-gpc', 'dnt']) {
        assert.equal(await request(lead, permitted, { [flag]: '1' }), 403);
    }
    assert.equal(await request(lead, permitted, { 'content-type': 'text/plain' }), 415);
    for (const data of [contact, { ...permitted, agreed: 'true' }, { ...permitted, agreed: false },
        { ...permitted, permission: 'obsolete' }, { ...permitted, language: 'unknown' }]) {
        assert.equal(await request(lead, data), 400);
    }
    for (const data of [consent, { ...permitted, email: 'bad' }, { ...permitted, phone: 'message' }]) {
        assert.equal(await request(lead, data), 422);
    }
    assert.equal(outgoing.length, 0);
    assert.equal(await request(lead, { ...permitted, service: 'test', message: 'private', url: '/form',
        ip: '192.0.2.1', ad_id: 'dummy' }, { 'x-forwarded-for': '192.0.2.1' }), 204);
    assert.equal(outgoing.length, 1);
    const record = JSON.parse(outgoing[0].body);
    assert.deepEqual(outgoing[0].headers, { 'Content-Type': 'application/json' });
    assert.equal(outgoing[0].url, 'https://bloomviewgrowth.com/collect/shea-lead.php');
    assert.equal(outgoing[0].redirect, 'error');
    assert.ok(Number.isFinite(Date.parse(record.received_at)));
    assert.deepEqual(record, { ...contact, form: 'website-contact', permission: consent.permission,
        language: 'en', received_at: record.received_at });
    assert.equal(await request(lead, { ...permitted, language: 'es', email: 'test@example.invalid' }), 204);
    assert.equal(JSON.parse(outgoing[1].body).email, 'test@example.invalid');
    global.fetch.mock.mockImplementation(async () => { throw Error('offline'); });
    assert.equal(await request(lead, permitted), 502);
});

test('cookie receipt omits personal details and rejects invalid categories and versions', async t => {
    const logged = [];
    t.mock.method(console, 'info', value => logged.push(JSON.parse(value)));
    const valid = { id: '4586fc83-506a-4561-bf73-73708d7524ab', revision: 2, language: 'es',
        categories: ['necessary','analytics'] };
    assert.equal(await request(receipt, valid, { origin: '' }), 403);
    assert.equal(await request(receipt, valid, {}, 'GET'), 405);
    for (const invalid of [{ id: 'test' }, { revision: 3 }, { revision: 9 },
        { categories: ['necessary','necessary'] }, { categories: ['marketing'] }]) {
        assert.equal(await request(receipt, { ...valid, ...invalid }), 400);
    }
    assert.equal(logged.length, 0);
    assert.equal(await request(receipt, { ...contact, ...valid }), 204);
    assert.deepEqual(logged[0], { ...valid, type: 'cookie-choice', time: logged[0].time });
    assert.equal(await request(receipt, { ...valid, revision: 3, categories: ['necessary','external'] }), 204);
});

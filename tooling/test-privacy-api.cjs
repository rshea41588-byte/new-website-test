// Offline contract tests for cookie receipts and contact-form routing.
const assert = require('node:assert/strict');
const { test } = require('node:test');
const { existsSync, readFileSync } = require('node:fs');
const { join } = require('node:path');
const receipt = require('../api/consent');

const headers = { origin: 'https://www.sheabusinesssolutions.com', 'content-type': 'application/json' };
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

test('form delivery has no secondary forwarding endpoint or contact permissions', () => {
    assert.equal(existsSync(join(__dirname, '../api/lead-log.js')), false);
    const forms = readFileSync(join(__dirname, '../assets/site-forms.js'), 'utf8');
    assert.doesNotMatch(forms, /agency_permission|shareContact|sbs-share|lead-log|sendBeacon/);
    assert.equal(forms.match(/\bfetch\(/g).length, 1);
    assert.match(forms, /fetch\(form\.action,/);
});

test('cookie receipt omits personal details and rejects invalid categories and versions', async t => {
    const logged = [];
    t.mock.method(console, 'info', value => logged.push(JSON.parse(value)));
    const valid = { id: '4586fc83-506a-4561-bf73-73708d7524ab', revision: 4, language: 'es',
        categories: ['necessary','analytics'] };
    assert.equal(await request(receipt, valid, { origin: '' }), 403);
    assert.equal(await request(receipt, valid, {}, 'GET'), 405);
    for (const invalid of [{ id: 'test' }, { revision: 2 }, { revision: 3 }, { revision: 5 }, { revision: 9 },
        { categories: ['necessary','necessary'] }, { categories: ['marketing'] }]) {
        assert.equal(await request(receipt, { ...valid, ...invalid }), 400);
    }
    assert.equal(logged.length, 0);
    assert.equal(await request(receipt, { ...contact, ...valid }), 204);
    assert.deepEqual(logged[0], { ...valid, type: 'cookie-choice', time: logged[0].time });
    assert.equal(await request(receipt, { ...valid, revision: 5, categories: ['necessary','external'] }), 204);
});

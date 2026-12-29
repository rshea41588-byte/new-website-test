// Web3Forms delivers inquiries. Optional measurement and sharing must never block delivery.
(function () {
    'use strict';
    const spanish = document.documentElement.lang.startsWith('es');
    const live = location.origin === 'https://www.sheabusinesssolutions.com';
    const restricted = navigator.globalPrivacyControl === true || navigator.doNotTrack === '1';
    const permission = 'non-tax-contact-2026-12-29';
    const taxTerms = /\b(?:tax(?:es|ation|payer|payers)?|irs|itin|ssn|1040|1120s?|1065|w[- ]?2|1099|filing|efile|e-file|returns?|refund|impuestos?|declaraci[oó]n(?:es)?|tributari[oa]s?|fiscales?|fiscal)\b/i;

    function eligible(form) {
        const service = form.elements.namedItem('service');
        const message = form.elements.namedItem('message');
        return !restricted && !form.hasAttribute('data-tax-inquiry')
            && !(service && /tax|multiple|not sure/i.test(service.value))
            && !(message && taxTerms.test(message.value));
    }

    function shareContact(data) {
        // Deliberate allowlist. Never copy the message, service, referring URL or identifiers.
        const record = { permission, agreed: true, language: spanish ? 'es' : 'en' };
        for (const field of ['name', 'phone', 'email']) {
            if (data.get(field)) record[field] = data.get(field);
        }
        fetch('/api/lead-log', {
            method: 'POST', credentials: 'omit', referrerPolicy: 'origin',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(record), keepalive: true
        }).catch(function () { /* The original email request already succeeded. */ });
    }

    document.querySelectorAll('form[action="https://api.web3forms.com/submit"]').forEach(function (form) {
        const option = form.querySelector('.sbs-share');
        const check = option && option.querySelector('input');
        const submit = form.querySelector('button[type="submit"]');
        const original = submit.textContent;
        const status = document.createElement('p');
        status.setAttribute('role', 'status');
        status.className = 'sbs-form-status';
        form.appendChild(status);

        function sync() {
            if (!check) return;
            option.hidden = !eligible(form);
            check.disabled = option.hidden;
            if (check.disabled) check.checked = false;
        }
        form.addEventListener('input', sync);
        form.addEventListener('change', sync);
        window.addEventListener('pageshow', function (event) {
            if (event.persisted) {
                submit.disabled = false;
                submit.textContent = original;
            }
            if (check) check.checked = false;
            sync();
        });
        sync();

        form.addEventListener('submit', async function (event) {
            event.preventDefault();
            if (submit.disabled) return;
            sync();
            const data = new FormData(form);
            const canMeasure = eligible(form);
            const agreed = Boolean(canMeasure && check && check.checked && !check.disabled && !data.get('botcheck'));
            if (agreed) {
                // The firm's copy contains the exact choice for this inquiry.
                data.set('agency_permission', permission + ' | ' + new Date().toISOString() + ' | ' + option.textContent.trim());
            }
            status.textContent = '';
            submit.disabled = true;
            submit.textContent = spanish ? 'Enviando…' : 'Sending…';
            try {
                const response = await fetch(form.action, { method: 'POST', body: data, referrerPolicy: 'origin' });
                if (!response.ok || !(await response.json()).success) throw new Error('Delivery failed');
            } catch (error) {
                status.textContent = spanish
                    ? 'No se pudo confirmar el envío. Vuelva a intentarlo o llame al (603) 759-8547.'
                    : 'We couldn’t confirm delivery. Try again or call (603) 759-8547.';
                submit.textContent = original;
                submit.disabled = false;
                return;
            }
            try {
                if (live && agreed && check.checked && eligible(form)) shareContact(data);
                if (canMeasure && eligible(form) && !data.get('botcheck')) window.sbsMeasurement?.lead();
            } catch (error) { /* Optional services must not affect confirmation. */ }
            form.reset();
            location.assign('/thank-you/');
        });
    });
})();

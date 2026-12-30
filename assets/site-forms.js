// Web3Forms is the only recipient of the form contents. Measurement is optional.
(function () {
    'use strict';
    const spanish = document.documentElement.lang.startsWith('es');
    const restricted = navigator.globalPrivacyControl === true || navigator.doNotTrack === '1';
    const taxTerms = /\b(?:tax(?:es|ation|payer|payers)?|irs|itin|ssn|1040|1120s?|1065|w[- ]?2|1099|filing|efile|e-file|returns?|refund|impuestos?|declaraci[oó]n(?:es)?|tributari[oa]s?|fiscales?|fiscal)\b/i;

    function eligible(form) {
        const service = form.elements.namedItem('service');
        const message = form.elements.namedItem('message');
        return !restricted && !form.hasAttribute('data-tax-inquiry')
            && !(service && /tax|multiple|not sure/i.test(service.value))
            && !(message && taxTerms.test(message.value));
    }

    document.querySelectorAll('form[action="https://api.web3forms.com/submit"]').forEach(function (form) {
        const submit = form.querySelector('button[type="submit"]');
        const original = submit.textContent;
        const status = document.createElement('p');
        status.setAttribute('role', 'status');
        status.className = 'sbs-form-status';
        form.appendChild(status);

        window.addEventListener('pageshow', function (event) {
            if (event.persisted) {
                submit.disabled = false;
                submit.textContent = original;
            }
        });

        form.addEventListener('submit', async function (event) {
            event.preventDefault();
            if (submit.disabled) return;
            const data = new FormData(form);
            const canMeasure = eligible(form);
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
                if (canMeasure && eligible(form) && !data.get('botcheck')) window.sbsMeasurement?.lead();
            } catch (error) { /* Optional services must not affect confirmation. */ }
            form.reset();
            location.assign('/thank-you/');
        });
    });
})();

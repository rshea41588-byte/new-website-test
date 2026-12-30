(function () {
    'use strict';
    const cc = window.CookieConsent;
    const es = document.documentElement.lang.startsWith('es');
    const restricted = navigator.globalPrivacyControl === true || navigator.doNotTrack === '1';
    const revision = restricted ? 5 : 4;
    const maps = document.querySelectorAll('iframe[data-sbs-map-src]');
    const categories = { necessary: { enabled: true, readOnly: true } };
    const analyticsKeys = /^(_ga(?:_|$)|_gid$|_gat|_gac_)/;
    const adKeys = /^(_gcl|_fbp|_fbc|_oai|oaiq|__oppref$|__obref$|calltrk|callrail)/i;
    let previous = { analytics: false, marketing: false, external: false };

    function erase(pattern) {
        try {
            document.cookie.split(';').forEach(function (pair) {
                const name = pair.split('=')[0].trim();
                if (!pattern.test(name)) return;
                const expiry = name + '=; Max-Age=0; Path=/; SameSite=Lax';
                document.cookie = expiry;
                if (location.hostname === 'www.sheabusinesssolutions.com') {
                    document.cookie = expiry + '; Domain=sheabusinesssolutions.com';
                }
            });
        } catch (error) { /* Storage may be blocked. */ }
    }
    // Delete abandoned attribution data, including pending submissions. Never read or send it.
    for (const store of ['localStorage', 'sessionStorage']) {
        try {
            for (const key of ['bv_ft', 'bvg_lead_pending', 'bvg_ft']) window[store].removeItem(key);
        } catch (error) { /* Storage may be blocked. */ }
    }
    try {
        for (const key of ['oaiq_call_fired', 'oaiq_appt_fired', 'oaiq_lead_fired_call',
            'oaiq_lead_fired_book', 'oaiq_lead_fired_form']) sessionStorage.removeItem(key);
    } catch (error) { /* Storage may be blocked. */ }
    erase(/^(calltrk|callrail|bv_ft$|bvg_ft$|bvg_lead_pending$)/i);
    function clearAds() {
        erase(adKeys);
        try { localStorage.removeItem('_gcl_ls'); } catch (error) {}
    }
    if (!cc) {
        erase(analyticsKeys);
        clearAds();
        return;
    }

    if (!restricted) {
        categories.analytics = {};
        categories.marketing = {};
    }
    categories.external = {};
    function accepted(key) { return Boolean(categories[key] && cc.acceptedCategory(key)); }

    function sync() {
        const choices = {
            analytics: accepted('analytics'),
            marketing: accepted('marketing'),
            external: accepted('external')
        };
        const unload = (previous.analytics && !choices.analytics) || (previous.marketing && !choices.marketing);
        previous = choices;
        if (!choices.analytics) erase(analyticsKeys);
        if (!choices.marketing) clearAds();
        maps.forEach(function (frame) {
            frame.hidden = !choices.external;
            frame.previousElementSibling.hidden = choices.external;
            if (!choices.external) frame.removeAttribute('src');
            else if (!frame.hasAttribute('src')) frame.src = frame.dataset.sbsMapSrc;
        });
        try { window.sbsMeasurement?.update(choices); }
        finally { if (unload) location.reload(); } // Unload SDKs already running.
    }

    maps.forEach(function (frame) {
        const placeholder = document.createElement('div');
        placeholder.className = 'sbs-map-placeholder';
        const description = document.createElement('p');
        description.textContent = es
            ? 'Al activar los mapas, Google recibirá su dirección IP y podrá usar cookies. Su elección se guardará para este sitio.'
            : 'Enabling maps shares your IP address with Google and may allow cookies. This choice applies across the site.';
        const load = document.createElement('button');
        load.type = 'button';
        load.textContent = es ? 'Permitir Google Maps' : 'Allow Google Maps';
        load.addEventListener('click', function () {
            cc.acceptCategory(['external', ...['analytics', 'marketing'].filter(accepted)]);
            cc.hide();
        });
        placeholder.append(description, load);
        frame.before(placeholder);
    });

    const settings = document.createElement('button');
    settings.type = 'button';
    settings.className = 'sbs-cookie-settings';
    settings.textContent = es ? 'Preferencias de cookies' : 'Cookie settings';
    settings.addEventListener('click', function () { cc.showPreferences(); });
    (document.querySelector('.footer-legal') || document.querySelector('footer'))?.appendChild(settings);
    document.querySelectorAll('[data-sbs-preferences]').forEach(function (button) {
        button.hidden = false;
        button.addEventListener('click', function () { cc.showPreferences(); });
    });

    const links = es
        ? '<a href="/privacy-policy" hreflang="en">Privacidad</a> · <a href="/cookie-policy" hreflang="en">Cookies</a> (en inglés)'
        : '<a href="/privacy-policy">Privacy</a> · <a href="/cookie-policy">Cookies</a>';
    const google = '<a href="https://policies.google.com/technologies/partner-sites" target="_blank" rel="noopener noreferrer">'
        + (es ? 'Uso de datos de Google' : 'How Google uses data') + '</a>';
    const message = restricted
        ? (es ? 'Su señal de privacidad bloquea el análisis y los anuncios. Google Maps es opcional.'
            : 'Your browser’s privacy signal blocks analytics and ads. Google Maps is optional.')
        : (es ? 'Cookies opcionales para análisis, mapas y anuncios. Si permite medir anuncios, OpenAI puede recibir datos de contacto en forma de hash.'
            : 'Optional cookies help with analytics, maps and ads. If you allow ad measurement, OpenAI may receive hashed contact details to match ad results.');
    const sections = [
        { title: es ? 'Sus opciones' : 'Your choices', description: message + ' ' + links + '. ' + google },
        { title: es ? 'Necesarias' : 'Necessary', linkedCategory: 'necessary',
            description: es ? 'Guardamos su elección durante 182 días. Puede cambiarla al pie de la página. No necesita cookies opcionales para contactarnos.'
                : 'We remember your choice for 182 days. Change it in the footer. You can contact us without optional cookies.' }
    ];
    if (!restricted) {
        sections.push(
            { title: es ? 'Análisis' : 'Analytics', linkedCategory: 'analytics',
                description: es ? 'Google Analytics utiliza identificadores del navegador para medir las visitas y las acciones en nuestro sitio.'
                    : 'Google Analytics uses browser identifiers to measure visits and actions on our site.' },
            { title: es ? 'Medición de anuncios' : 'Ad measurement', linkedCategory: 'marketing',
                description: es ? 'Google Ads y OpenAI usan identificadores y eventos para medir anuncios. Con la coincidencia avanzada automática, el píxel de OpenAI puede detectar datos de contacto en los formularios, convertirlos en códigos (hashes) en su navegador y enviar esos códigos a OpenAI para asociar acciones con anuncios. Puede usar los formularios sin activar esta opción.'
                    : 'Google Ads and OpenAI use identifiers and events to measure ads. With automatic advanced matching, the OpenAI pixel can detect contact details in forms, convert them to codes (hashes) in your browser and send the codes to OpenAI to match actions to ads. You can use the forms with ad measurement off.' }
        );
    }
    sections.push({ title: 'Google Maps', linkedCategory: 'external',
        description: es ? 'Permite mapas de Google en este sitio. Google recibe su dirección IP y puede usar cookies.'
            : 'Show embedded maps on this site. Google receives your IP address and may use cookies.' });
    const accept = restricted ? (es ? 'Permitir mapas' : 'Allow maps') : (es ? 'Aceptar todo' : 'Accept all');
    const decline = es ? 'Solo necesarias' : 'Necessary only';
    const language = es ? 'es' : 'en';
    const translation = {
        consentModal: {
            title: es ? 'Sus opciones de privacidad' : 'Your privacy choices',
            description: message + ' ' + links,
            acceptAllBtn: accept, acceptNecessaryBtn: decline, showPreferencesBtn: es ? 'Preferencias' : 'Preferences'
        },
        preferencesModal: {
            title: es ? 'Preferencias de cookies' : 'Cookie preferences',
            acceptAllBtn: accept, acceptNecessaryBtn: decline,
            savePreferencesBtn: es ? 'Guardar preferencias' : 'Save preferences',
            closeIconLabel: es ? 'Cerrar preferencias' : 'Close preferences', sections
        }
    };

    // Only send versioned choices, not the page URL, form fields or advertising identifiers.
    function receipt(event) {
        if (location.origin !== 'https://www.sheabusinesssolutions.com') return;
        const cookie = event.cookie;
        if (!event.changedCategories && cookie.categories.length === 1) return;
        fetch('/api/consent', {
            method: 'POST', credentials: 'omit', referrerPolicy: 'origin', keepalive: true,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id: cookie.consentId, revision, language, categories: cookie.categories })
        }).catch(function () { /* Storage or network errors never override the visitor's choice. */ });
    }

    let changes;
    try { changes = new BroadcastChannel('sbs-cookie-changes'); } catch (error) {}
    if (changes) changes.onmessage = function (event) {
        // Only unload an active integration when its permission was withdrawn elsewhere.
        if (Array.isArray(event.data) && Object.keys(previous).some(function (key) {
            return previous[key] && !event.data.includes(key);
        })) location.reload();
    };
    function changed(event) {
        receipt(event);
        changes?.postMessage(event.cookie.categories);
    }
    window.addEventListener('pageshow', function (event) {
        if (event.persisted && (previous.analytics || previous.marketing || previous.external)) location.reload();
    });
    cc.run({
        mode: 'opt-in', revision, hideFromBots: false, manageScriptTags: false,
        disablePageInteraction: false,
        cookie: { name: 'sbs_cookie_consent', domain: '', expiresAfterDays: 182, sameSite: 'Lax' },
        guiOptions: {
            consentModal: { layout: 'bar inline', position: 'bottom', equalWeightButtons: true },
            preferencesModal: { layout: 'box', equalWeightButtons: true }
        },
        categories, language: { default: language, translations: { [language]: translation } },
        onFirstConsent: changed,
        onConsent: sync,
        onChange: function (event) { changed(event); sync(); }
    }).then(function () {
        if (!cc.validConsent()) { erase(analyticsKeys); clearAds(); }
    });
})();

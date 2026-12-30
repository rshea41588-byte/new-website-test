// This first-party module is inert until the consent controller calls update().
(function () {
    'use strict';
    if (location.origin !== 'https://www.sheabusinesssolutions.com') return;
    const ga = 'G-CFY1VTMLRK';
    const ads = 'AW-18342907244';
    const home = location.pathname === '/';
    const page = location.origin + location.pathname;
    let referrer = '';
    try { referrer = new URL(document.referrer).origin; } catch (error) { /* Direct visit. */ }
    // SDKs can read the browser URL. Skip measurement on unexpected parameters or fragments.
    const params = new URLSearchParams(location.search);
    for (const [key, value] of params) {
        if (!/^(utm_(source|medium|campaign|term|content|id)|gclid|gbraid|wbraid|gad_source|gad_campaignid|msclkid|fbclid|oppref|googsrc)$/i.test(key)
            || !/^[a-z0-9 ._~-]{1,256}$/i.test(value)) return;
    }
    if (location.hash && !/^#[a-z][a-z0-9_-]{0,60}$/i.test(location.hash)) return;

    let analytics = false;
    let marketing = false;
    let googleLoaded = false;
    const fired = new Set();

    function load(src) {
        const script = document.createElement('script');
        script.src = src;
        script.async = true;
        script.referrerPolicy = 'origin';
        document.head.appendChild(script);
    }
    window.dataLayer = window.dataLayer || [];
    function gtag() { window.dataLayer.push(arguments); }
    window.gtag = gtag;
    gtag('consent', 'default', {
        analytics_storage: 'denied', ad_storage: 'denied',
        ad_user_data: 'denied', ad_personalization: 'denied'
    });
    gtag('set', 'ads_data_redaction', true);
    gtag('set', { page_location: page, page_referrer: referrer, allow_ad_personalization_signals: false });

    function update(choices) {
        const newAnalytics = choices.analytics && !analytics;
        const newMarketing = choices.marketing && !marketing;
        const stopMarketing = marketing && !choices.marketing;
        analytics = choices.analytics;
        marketing = choices.marketing;
        window['ga-disable-' + ga] = !analytics;
        gtag('consent', 'update', {
            analytics_storage: analytics ? 'granted' : 'denied',
            ad_storage: marketing ? 'granted' : 'denied',
            ad_user_data: marketing ? 'granted' : 'denied',
            ad_personalization: 'denied'
        });
        if (stopMarketing && window.oaiq) window.oaiq('consent', false);

        if (!googleLoaded && (analytics || (marketing && home))) {
            googleLoaded = true;
            gtag('js', new Date());
            load('https://www.googletagmanager.com/gtag/js?id=' + (analytics ? ga : ads));
        }
        if (newAnalytics) {
            gtag('config', ga, { allow_google_signals: false, allow_ad_personalization_signals: false });
        }
        if (newMarketing) {
            if (home) gtag('config', ads, { allow_ad_personalization_signals: false });
            window.oaiq = window.oaiq || function () { (window.oaiq.q = window.oaiq.q || []).push(arguments); };
            window.oaiq('consent', true);
            window.oaiq('init', { pixelId: '1F5g6WgWCyxiUeo7YqJkgL' });
            load('https://bzrcdn.openai.com/sdk/oaiq.min.js');
        }
    }

    // Report only the action. A link click is not a completed call or a booked meeting.
    function measure(action) {
        if (fired.has(action) || !(analytics || marketing)) return;
        fired.add(action);
        if (analytics) gtag('event', action, { send_to: ga, page_location: page });
        if (marketing) {
            const lead = action === 'generate_lead';
            const options = { event_id: crypto.randomUUID(), opt_out: true };
            if (!lead) options.custom_event_name = action;
            window.oaiq('measure', lead ? 'lead_created' : 'custom',
                { type: lead ? 'customer_action' : 'custom' }, options);
        }
    }
    document.addEventListener('click', function (event) {
        const link = event.target.closest('a[href]');
        if (!link) return;
        if (link.protocol === 'tel:') measure('phone_call');
        if (link.hostname === 'calendly.com') measure('scheduling_click');
    }, true);
    window.sbsMeasurement = { update, lead: function () { measure('generate_lead'); } };
})();

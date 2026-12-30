(() => {
    'use strict';

    const ring = document.querySelector('.hero-badge-ring');
    const toggle = document.querySelector('.hero-orbit-toggle');
    if (ring && toggle) {
        function syncMotionButton() {
            const paused = getComputedStyle(ring).animationPlayState === 'paused';
            toggle.classList.toggle('is-paused', paused);
            toggle.title = paused ? 'Play portrait animation' : 'Pause portrait animation';
            toggle.setAttribute('aria-label', toggle.title);
        }
        toggle.addEventListener('click', () => {
            ring.style.animationPlayState = toggle.classList.contains('is-paused') ? 'running' : 'paused';
            syncMotionButton();
        });
        window.matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', () => {
            ring.style.removeProperty('animation-play-state');
            syncMotionButton();
        });
        syncMotionButton();
        toggle.hidden = false;
    }

    // Each shortcut and tab is also a working link when scripts are unavailable.
    const services = document.getElementById('services');
    const choices = services?.querySelector('.service-choices');
    if (!choices) return;

    const tabs = [...choices.querySelectorAll('a')];
    const panels = tabs.map(tab => document.getElementById(tab.hash.slice(1)));
    if (!tabs.length || panels.some(panel => !panel)) return;

    const horizontal = window.matchMedia('(max-width: 1040px)');
    const twoColumns = window.matchMedia('(max-width: 768px)');
    const orient = () => choices.setAttribute('aria-orientation', horizontal.matches ? 'horizontal' : 'vertical');
    choices.setAttribute('role', 'tablist');
    choices.setAttribute('aria-labelledby', 'services-title');
    orient();
    horizontal.addEventListener('change', orient);
    services.querySelector('.service-answers').setAttribute('data-tabs', '');

    function select(index) {
        tabs.forEach((tab, i) => {
            tab.setAttribute('aria-selected', String(i === index));
            tab.tabIndex = i === index ? 0 : -1;
            panels[i].hidden = i !== index;
        });
    }

    function activate(index, fromPrice = false) {
        select(index);
        const hash = tabs[index].hash;
        if (location.hash !== hash) {
            if (fromPrice) history.pushState(null, '', hash);
            else history.replaceState(history.state, '', hash);
        }
        tabs[index].focus({ preventScroll: true });
        if (fromPrice) services.scrollIntoView({ block: 'start' });
    }

    function plainClick(event) {
        return !event.defaultPrevented && event.button === 0 &&
            !event.metaKey && !event.ctrlKey && !event.altKey && !event.shiftKey;
    }

    tabs.forEach((tab, index) => {
        tab.setAttribute('role', 'tab');
        tab.setAttribute('aria-controls', panels[index].id);
        panels[index].setAttribute('role', 'tabpanel');
        panels[index].setAttribute('aria-labelledby', tab.id);
        panels[index].tabIndex = 0;

        tab.addEventListener('click', event => {
            if (!plainClick(event)) return;
            event.preventDefault();
            activate(index);
        });
        tab.addEventListener('keydown', event => {
            if (event.ctrlKey || event.altKey || event.metaKey || event.shiftKey) return;
            const row = twoColumns.matches ? 2 : 1;
            let next = index;
            switch (event.key) {
                case 'Home': next = 0; break;
                case 'End': next = tabs.length - 1; break;
                case 'ArrowLeft': next--; break;
                case 'ArrowRight': next++; break;
                case 'ArrowUp':
                case 'ArrowDown':
                    if (horizontal.matches && !twoColumns.matches) return;
                    next += event.key === 'ArrowUp' ? -row : row;
                    break;
                case ' ': break;
                default: return;
            }
            event.preventDefault();
            activate((next + tabs.length) % tabs.length);
        });
    });

    document.querySelectorAll('.hero-price-bar a').forEach(link => {
        const index = tabs.findIndex(tab => tab.hash === link.hash);
        if (index < 0) return;
        link.addEventListener('click', event => {
            if (!plainClick(event)) return;
            event.preventDefault();
            activate(index, true);
        });
    });

    function selectFromURL() {
        const index = tabs.findIndex(tab => tab.hash === location.hash);
        if (index >= 0) select(index);
    }
    select(0);
    selectFromURL();
    window.addEventListener('hashchange', selectFromURL);
})();

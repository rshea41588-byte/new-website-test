(function () {
    'use strict';
    var menu = document.getElementById('mobileMenu');
    var hamburger = document.querySelector('.hamburger');

    function setMenu(open, restoreFocus) {
        if (!menu || !hamburger) return;
        menu.classList.toggle('open', open);
        menu.hidden = !open;
        hamburger.setAttribute('aria-expanded', String(open));
        if (!open && restoreFocus) hamburger.focus();
    }

    window.toggleMenu = function () {
        setMenu(!menu.classList.contains('open'), false);
    };
    window.closeMenu = function () { setMenu(false, false); };
    window.toggleMM = function (button) {
        var section = button.closest('.mm-section');
        if (!section) return;
        var open = !section.classList.contains('open');
        section.classList.toggle('open', open);
        button.setAttribute('aria-expanded', String(open));
        document.getElementById(button.getAttribute('aria-controls')).hidden = !open;
    };
    window.toggleFAQ = function (button) {
        var item = button.closest('.faq-item');
        var open = !item.classList.contains('open');
        document.querySelectorAll('.faq-item').forEach(function (other) {
            var expanded = other === item && open;
            other.classList.toggle('open', expanded);
            var toggle = other.querySelector('.faq-question');
            var answer = other.querySelector('.faq-answer');
            if (toggle) toggle.setAttribute('aria-expanded', String(expanded));
            if (answer) answer.hidden = !expanded;
        });
    };

    if (menu && hamburger) {
        setMenu(false, false);
        document.querySelectorAll('.mm-toggle').forEach(function (button) {
            var section = button.closest('.mm-section');
            var panel = document.getElementById(button.getAttribute('aria-controls'));
            if (panel) panel.hidden = !section.classList.contains('open');
        });
        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' && menu.classList.contains('open')) {
                event.preventDefault();
                setMenu(false, true);
            }
        });
        menu.addEventListener('click', function (event) {
            if (event.target.closest('a[href]')) setMenu(false, false);
        });
        window.matchMedia('(min-width: 1280px)').addEventListener('change', function (event) {
            if (event.matches) setMenu(false, false);
        });
    }
    document.querySelectorAll('.faq-item').forEach(function (item) {
        var answer = item.querySelector('.faq-answer');
        if (answer) answer.hidden = !item.classList.contains('open');
    });

    document.querySelectorAll('[data-service]').forEach(function (link) {
        link.addEventListener('click', function () {
            var select = document.querySelector('#contactForm select[name="service"]');
            if (select) {
                select.value = link.dataset.service;
                select.dispatchEvent(new Event('change', { bubbles: true }));
            }
        });
    });
})();

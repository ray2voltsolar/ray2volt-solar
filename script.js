/* ==========================================================================
   Ray2Volt Solar - JavaScript (Enhanced)
   ========================================================================== */

// ──────────────────────────────────────────────────────────
// 0. Campaign Parameter Capture & Forwarding
//    Paid C&I traffic lands on commercial.html, but the qualification
//    form lives on commercial-solar-estimate.html. Hold the ad parameters
//    for the session and re-attach them to every link into that form so
//    lead source survives the hop. Runs before DOMContentLoaded so pages
//    reading window.ray2voltCampaign inline always see it.
// ──────────────────────────────────────────────────────────
(function () {
    const CAMPAIGN_KEYS = [
        'utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term',
        'gclid', 'gbraid', 'wbraid'
    ];
    const PARAMS_KEY = 'r2vCampaignParams';
    const LANDING_KEY = 'r2vLandingPage';
    const FORM_PATH = 'commercial-solar-estimate.html';

    const readStore = function (key) {
        try {
            return sessionStorage.getItem(key);
        } catch (error) {
            return null; // Private browsing or storage disabled.
        }
    };

    const writeStore = function (key, value) {
        try {
            sessionStorage.setItem(key, value);
        } catch (error) {
            // Tracking is best-effort; the pages stay fully usable without it.
        }
    };

    const urlParams = new URLSearchParams(window.location.search);
    const arriving = {};
    CAMPAIGN_KEYS.forEach(key => {
        const value = urlParams.get(key);
        if (value) arriving[key] = value;
    });

    // A fresh ad click always wins; otherwise reuse what this session arrived with.
    const held = readStore(PARAMS_KEY);
    let campaign = {};
    if (Object.keys(arriving).length > 0) {
        campaign = arriving;
        const incoming = JSON.stringify(campaign);
        // An identical set means this is our own rewrite carrying the parameters
        // across the commercial.html -> form hop, not a new click, so the landing
        // page on record must stay the page the ad click actually hit.
        if (incoming !== held) {
            writeStore(PARAMS_KEY, incoming);
            writeStore(LANDING_KEY, window.location.href);
        }
    } else {
        try {
            campaign = JSON.parse(held || '{}');
        } catch (error) {
            campaign = {};
        }
    }
    if (!readStore(LANDING_KEY)) writeStore(LANDING_KEY, window.location.href);

    window.ray2voltCampaign = {
        params: campaign,
        landingPage: readStore(LANDING_KEY) || window.location.href
    };

    if (Object.keys(campaign).length === 0) return;

    document.addEventListener('DOMContentLoaded', function () {
        document.querySelectorAll(`a[href*="${FORM_PATH}"]`).forEach(link => {
            const target = new URL(link.getAttribute('href'), window.location.href);
            if (target.origin !== window.location.origin) return;
            Object.entries(campaign).forEach(([key, value]) => {
                if (!target.searchParams.has(key)) target.searchParams.set(key, value);
            });
            link.href = target.href;
        });
    });
})();

// ──────────────────────────────────────────────────────────
// 0b. Tracking config and events (C1)
//     Every ID and label that the site's own scripts send is in CONFIG.
//     Each page loads GTM-5BX8QZ4R and retains the gtag event queue.
//     Configure the intended Ads and GA4 destinations inside that container.
//
//     - The Google Ads lead conversion fires only on the two campaign
//       thank-you pages, and only for a form submitted in this session
//       within the last 30 minutes, once per lead (transaction_id = lead ID).
//       Direct visits and refreshes count nothing.
//     - Secondary GA4 events: click_to_call, whatsapp_click, form_start
//       (first interaction with each form) and generate_lead (with form_id).
//     - A tel: click also sends the "Website call click" Ads conversion.
//     - Newer forms never redirect to the campaign thank-you pages. They send
//       an Ads conversion only once their label below is filled in.
// ──────────────────────────────────────────────────────────
(function () {
    const CONFIG = {
        adsId: 'AW-18014889887',
        // Existing "Website Lead" conversion. Keep exactly as it is.
        leadConversion: 'AW-18014889887/9NtXCImroaYcEJ_PlY5D',
        // The WhatsApp pop-up has always reported to the same label.
        whatsappLeadConversion: 'AW-18014889887/9NtXCImroaYcEJ_PlY5D',
        // "Website call click" (Contact goal): a tap on any tel: link.
        // Google forwarding numbers don't exist in India, so "Calls from ads"
        // can never count; this is the only call signal Google Ads gets.
        callClickConversion: 'AW-18014889887/IMRuCMvvjrEdEJ_PlY5D',
        // GA4 property installed on every page (T1). '' switches the GA4 events off.
        ga4Id: 'G-WZJ1CXHSG9',
        // Google Ads labels for the newer forms. Empty on purpose: nothing goes to
        // Google Ads for a form until its label is filled in, in the form
        // 'AW-18014889887/AbCdEfGhIjKlMnOp'.
        formConversions: {
            // C&I customer leads: counted as "Website Lead", like the C&I estimate form.
            'business-proposal': 'AW-18014889887/9NtXCImroaYcEJ_PlY5D',
            'bill-upload': 'AW-18014889887/9NtXCImroaYcEJ_PlY5D',
            'power-audit': 'AW-18014889887/9NtXCImroaYcEJ_PlY5D',
            'tender-rfq': '',
            'quote-check': '',
            // RayCare service requests and Health Check bookings: counted as "Website Lead".
            'service-request': 'AW-18014889887/9NtXCImroaYcEJ_PlY5D',
            // The quote form that opens over any page: the same lead as get-quote.html.
            'quick-quote': 'AW-18014889887/9NtXCImroaYcEJ_PlY5D',
            // A partner sign-up, not a customer lead: keep it out of Google Ads.
            'channel-partner': ''
        },
        // Forms whose success page is a campaign thank-you page.
        confirmationForms: {
            'thank-you': ['quote-form', 'contact-form'],
            'commercial-solar-thank-you': ['ci-estimate-form']
        },
        leadTokenMaxAgeMs: 30 * 60 * 1000
    };

    const TOKEN_KEY = 'r2vLeadToken';
    const FIRED_KEY = 'r2vFiredLeadIds';

    function hasGtag() {
        return typeof window.gtag === 'function';
    }

    function newId(prefix) {
        if (window.crypto && window.crypto.randomUUID) return window.crypto.randomUUID();
        return `${prefix || 'lead'}-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
    }

    // Test hook: with sessionStorage r2vDryRun = '1', tracking calls are
    // recorded in window.r2vDryRunLog instead of being sent to Google.
    function dryRunLogged(kind, detail) {
        let dryRun = false;
        try {
            dryRun = sessionStorage.getItem('r2vDryRun') === '1';
        } catch (error) {
            dryRun = false;
        }
        if (!dryRun) return false;
        (window.r2vDryRunLog = window.r2vDryRunLog || []).push([kind, detail]);
        console.info('[r2v dry run] ' + kind, detail);
        return true;
    }

    // GA4 only: secondary events must never reach Google Ads as conversions.
    function sendEvent(name, params) {
        if (!CONFIG.ga4Id) return;
        if (dryRunLogged('event', Object.assign({ name: name }, params || {}))) return;
        if (!hasGtag()) return;
        try {
            window.gtag('event', name, Object.assign({ send_to: CONFIG.ga4Id }, params || {}));
        } catch (error) {
            // Tracking must never break the page.
        }
    }

    function sendConversion(sendTo, transactionId) {
        if (!sendTo) return;
        if (dryRunLogged('conversion', { send_to: sendTo, transaction_id: transactionId })) return;
        if (!hasGtag()) return;
        try {
            window.gtag('event', 'conversion', { send_to: sendTo, transaction_id: transactionId });
        } catch (error) {
            // Tracking must never break the page.
        }
    }

    function formIdOf(form) {
        return form.getAttribute('data-form-id') || form.getAttribute('data-r2v-form') || form.id || form.getAttribute('name') || 'form';
    }

    // Called just before a form hands over to a campaign thank-you page.
    function markLeadSubmitted(formId, leadId) {
        const token = { id: leadId || newId(formId), form: formId, time: Date.now() };
        try {
            sessionStorage.setItem(TOKEN_KEY, JSON.stringify(token));
        } catch (error) {
            // Without storage the thank-you page simply counts nothing.
        }
        return token.id;
    }

    function readFired() {
        try {
            const list = JSON.parse(localStorage.getItem(FIRED_KEY) || '[]');
            return Array.isArray(list) ? list : [];
        } catch (error) {
            return [];
        }
    }

    // Returns the token once if it is recent, unused and from an allowed form.
    function consumeLeadToken(allowedForms) {
        let token = null;
        try {
            token = JSON.parse(sessionStorage.getItem(TOKEN_KEY) || 'null');
        } catch (error) {
            return null;
        }
        if (!token || !token.id || !token.form || typeof token.time !== 'number') return null;
        const age = Date.now() - token.time;
        if (age < 0 || age > CONFIG.leadTokenMaxAgeMs) return null;
        if (allowedForms.indexOf(token.form) === -1) return null;
        const fired = readFired();
        if (fired.indexOf(token.id) !== -1) return null;
        try {
            fired.push(token.id);
            localStorage.setItem(FIRED_KEY, JSON.stringify(fired.slice(-50)));
            sessionStorage.removeItem(TOKEN_KEY);
        } catch (error) {
            // If the fired list cannot be saved, do not risk counting twice.
            return null;
        }
        return token;
    }

    function fireLeadConversion(allowedForms) {
        const token = consumeLeadToken(allowedForms);
        if (!token) return false;
        sendConversion(CONFIG.leadConversion, token.id);
        sendEvent('generate_lead', { form_id: token.form, transaction_id: token.id });
        return true;
    }

    // A newer form succeeded on its own page (no redirect).
    function reportLead(formId) {
        const leadId = newId(formId);
        sendEvent('generate_lead', { form_id: formId, transaction_id: leadId });
        sendConversion(CONFIG.formConversions[formId] || '', leadId);
        return leadId;
    }

    window.ray2voltTracking = {
        config: CONFIG,
        sendEvent: sendEvent,
        sendConversion: sendConversion,
        markLeadSubmitted: markLeadSubmitted,
        fireLeadConversion: fireLeadConversion,
        reportLead: reportLead,
        formIdOf: formIdOf,
        newId: newId
    };

    document.addEventListener('DOMContentLoaded', function () {
        // Campaign thank-you pages declare themselves on <body>.
        const confirmation = document.body.getAttribute('data-lead-confirmation');
        if (confirmation && CONFIG.confirmationForms[confirmation]) {
            fireLeadConversion(CONFIG.confirmationForms[confirmation]);
        }

        // click_to_call and whatsapp_click. Links that open the WhatsApp pop-up
        // are counted when the pop-up hands over to WhatsApp, not on this click.
        document.addEventListener('click', function (e) {
            const link = e.target.closest && e.target.closest('a[href]');
            if (!link) return;
            const href = link.getAttribute('href') || '';
            if (/^tel:/i.test(href)) {
                sendEvent('click_to_call', { link_url: href, link_text: (link.textContent || '').trim().slice(0, 100) });
                sendConversion(CONFIG.callClickConversion, newId('call'));
            } else if (/wa\.me\/|api\.whatsapp\.com/i.test(href) && link.hasAttribute('data-wa-direct')) {
                sendEvent('whatsapp_click', { method: 'direct_link', link_id: link.getAttribute('data-wa-direct') || '' });
            }
        }, true);

        // form_start: the first interaction with each form on this page view.
        const started = new Set();
        const onFirstInteraction = function (e) {
            const field = e.target;
            if (!field || !field.form || field.name === 'botcheck') return;
            const formId = formIdOf(field.form);
            if (started.has(field.form)) return;
            started.add(field.form);
            sendEvent('form_start', { form_id: formId });
        };
        ['focusin', 'input', 'change'].forEach(type => document.addEventListener(type, onFirstInteraction, true));
    });
})();

document.addEventListener('DOMContentLoaded', function () {
    // Dynamically set the _next form redirect URL to the thank-you page
    // (Removed as per request to stop redirecting to thank-you.html)
    // const nextUrlInputs = document.querySelectorAll('.next-url-input');
    // if (nextUrlInputs.length > 0) {
    //     const basePath = window.location.href.substring(0, window.location.href.lastIndexOf('/'));
    //     const thankYouUrl = basePath + '/thank-you.html';
    //     nextUrlInputs.forEach(input => {
    //         input.value = thankYouUrl;
    //     });
    // }

    // ──────────────────────────────────────────────────────────
    // 1. Mobile Menu Toggle
    // ──────────────────────────────────────────────────────────
    const menuToggle = document.querySelector('.menu-toggle');
    const navMenu = document.querySelector('.nav-menu');

    if (menuToggle && navMenu) {
        const setMenuState = function (isOpen) {
            menuToggle.classList.toggle('active', isOpen);
            navMenu.classList.toggle('active', isOpen);
            menuToggle.setAttribute('aria-expanded', String(isOpen));
        };

        setMenuState(false);
        menuToggle.addEventListener('click', function () {
            setMenuState(!navMenu.classList.contains('active'));
        });

        // Close menu when clicking a link (except dropdown toggle)
        const navLinks = navMenu.querySelectorAll('.nav-link');
        navLinks.forEach(link => {
            link.addEventListener('click', (e) => {
                if (link.parentElement.classList.contains('dropdown') && window.innerWidth <= 768) {
                    return; // Handled by dropdown logic
                }
                setMenuState(false);
            });
        });

        // Dropdown toggle on mobile
        const dropdowns = document.querySelectorAll('.dropdown');
        dropdowns.forEach(dropdown => {
            const toggle = dropdown.querySelector('a');
            toggle.addEventListener('click', (e) => {
                if (window.innerWidth <= 768) {
                    e.preventDefault();
                    const isOpen = dropdown.classList.toggle('active');
                    toggle.setAttribute('aria-expanded', String(isOpen));
                }
            });
        });
    }

    // ──────────────────────────────────────────────────────────
    // 1b. Light / dark theme toggle
    //     The page head sets html[data-theme] before paint: the visitor's
    //     saved choice, else light. This adds
    //     the round button in the header, swaps the theme and
    //     remembers an explicit choice. Blog pages are fixed to light
    //     (html[data-theme-fixed]) and get no toggle.
    // ──────────────────────────────────────────────────────────
    if (document.documentElement.hasAttribute('data-theme') &&
        !document.documentElement.hasAttribute('data-theme-fixed') &&
        !document.querySelector('[data-theme-toggle]')) {
        const themeButton = document.createElement('button');
        themeButton.type = 'button';
        themeButton.className = 'theme-toggle';
        themeButton.setAttribute('data-theme-toggle', '');
        themeButton.innerHTML =
            '<svg class="theme-toggle__sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>' +
            '<svg class="theme-toggle__moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';
        // Beside Contact on a wide screen, beside the menu button on a phone
        const bar = document.querySelector('.header .nav');
        const menuButton = bar && bar.querySelector('.menu-toggle');
        if (menuButton) menuButton.before(themeButton);
        else if (bar) bar.append(themeButton);
    }

    const themeToggles = document.querySelectorAll('[data-theme-toggle]');
    if (themeToggles.length > 0) {
        const root = document.documentElement;
        const syncThemeLabels = function () {
            const next = root.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
            themeToggles.forEach(button => {
                button.setAttribute('aria-label', `Switch to ${next} theme`);
                button.setAttribute('title', `Switch to ${next} theme`);
            });
        };

        themeToggles.forEach(button => {
            button.addEventListener('click', function () {
                const next = root.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
                root.setAttribute('data-theme', next);
                try {
                    localStorage.setItem('r2v-theme', next);
                } catch (e) {
                    // The theme still switches for this page view.
                }
                syncThemeLabels();
            });
        });

        syncThemeLabels();
    }

    // ──────────────────────────────────────────────────────────
    // 1c. Phone action bar: WhatsApp or ask for a quote with a thumb.
    //     It shows once the first screen has gone by, and steps aside for
    //     forms and the footer. It replaces a page's floating button on phones.
    // ──────────────────────────────────────────────────────────
    if ('IntersectionObserver' in window &&
        document.querySelector('.footer') &&
        document.documentElement.lang === 'en') {
        const bar = document.createElement('nav');
        const here = location.pathname.split('/').pop();
        const inBlog = /\/blog\//.test(location.pathname);
        const quote = document.querySelector('#business-proposal') ? '#business-proposal' : (inBlog ? '../' : '') + 'get-quote.html';
        bar.className = 'phone-bar';
        bar.setAttribute('aria-label', 'Contact');
        bar.innerHTML =
            '<a href="https://wa.me/919666068140" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 11.5a8.38 8.38 0 0 1-12.2 7.45L3 21l2.05-5.8A8.5 8.5 0 1 1 21 11.5z"/></svg>WhatsApp</a>' +
            '<a class="phone-bar__main" href="' + quote + '">Get a quote</a>';

        if (here !== 'get-quote.html') {
            document.body.append(bar);
            const near = new Set();
            const place = function () {
                const show = window.scrollY > window.innerHeight * 0.7 && near.size === 0;
                bar.classList.toggle('is-shown', show);
                bar.inert = !show;
            };
            const watch = new IntersectionObserver(entries => {
                entries.forEach(entry => near[entry.isIntersecting ? 'add' : 'delete'](entry.target));
                place();
            });
            document.querySelectorAll('.footer, form').forEach(el => watch.observe(el));
            window.addEventListener('scroll', place, { passive: true });
            place();
        }
    }

    // ──────────────────────────────────────────────────────────
    // 1d. Quote form over any page. Every "Get a quote" link opens it in
    //     place: three answers, no page change. The link still works as a
    //     link without JavaScript, or in a new tab.
    // ──────────────────────────────────────────────────────────
    (function () {
        const links = 'a[href$="get-quote.html"], a[href$="#business-proposal"], a[data-quote]';
        if (!window.HTMLDialogElement || document.documentElement.lang !== 'en' ||
            !document.querySelector(links) || document.getElementById('quote-form')) return;

        const sheet = document.createElement('dialog');
        const base = /\/blog\//.test(location.pathname) ? '../' : '';
        const choice = (value, label) => '<label><input type="radio" name="Solar For" value="' + value + '" required data-error="Please choose where you need solar."><span>' + label + '</span></label>';
        sheet.className = 'quote-sheet';
        sheet.setAttribute('aria-labelledby', 'qs-title');
        sheet.innerHTML =
            '<div class="quote-sheet__head"><h2 id="qs-title" tabindex="-1" autofocus>Get a free quote</h2>' +
            '<button type="button" class="quote-sheet__close" aria-label="Close"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div>' +
            '<form class="form-stack" data-r2v-form="quick-quote" novalidate>' +
            '<input type="hidden" name="access_key" value="b3d2b2c1-4237-4de1-8879-9048dfa1beb8">' +
            '<input type="hidden" name="subject" value="New Quote Request - Ray2Volt Solar">' +
            '<input type="hidden" name="from_name" value="Ray2Volt Solar Website">' +
            '<input type="hidden" name="Source Page" value="Quick quote">' +
            '<input type="checkbox" name="botcheck" class="hidden" tabindex="-1" autocomplete="off" hidden>' +
            '<fieldset class="form-group pick"><legend>Solar for *</legend><div class="pick__row">' +
            choice('Business or institution', 'Business') + choice('Factory or industrial unit', 'Factory') + choice('Home', 'Home') + '</div></fieldset>' +
            '<div class="form-group"><label for="qs-name">Your name *</label><input type="text" id="qs-name" name="Name" class="form-control" autocomplete="name" enterkeyhint="next" required data-error="Please enter your name."></div>' +
            '<div class="form-group"><label for="qs-phone">Phone number *</label><input type="tel" id="qs-phone" name="Phone Number" class="form-control" autocomplete="tel" inputmode="tel" enterkeyhint="send" required data-error="Please enter a 10-digit mobile number."></div>' +
            '<button type="submit" class="btn btn-primary btn-lg btn-block">Get my free quote</button>' +
            '<p class="form-note mb-0">We use these details only to reply to you. <a class="text-link" href="' + base + 'privacy-policy.html">Privacy policy</a></p></form>' +
            '<div class="form-success" data-success-for="quick-quote" tabindex="-1" hidden><h3>Thank you. We have your details.</h3><p>We\'ll call you on the number you gave. Send your electricity bill on WhatsApp and we can size your plant faster.</p>' +
            '<a class="btn btn-wa" data-wa-direct href="https://wa.me/919666068140?text=Hi%20Ray2Volt%20Solar%2C%20here%20is%20my%20electricity%20bill." target="_blank" rel="noopener">Send the bill on WhatsApp</a></div>';
        document.body.append(sheet);

        document.addEventListener('click', function (e) {
            const link = e.target.closest && e.target.closest(links);
            if (!link || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
            e.preventDefault();
            e.stopPropagation();
            sheet.querySelector('[name="Source Page"]').value = 'Quick quote - ' + (location.pathname.split('/').pop() || 'index.html');
            const pick = /^residential/.test(location.pathname.split('/').pop()) && sheet.querySelector('[value="Home"]');
            if (pick && !sheet.querySelector(':checked')) pick.checked = true;
            sheet.showModal();
        }, true);
        sheet.querySelector('.quote-sheet__close').addEventListener('click', () => sheet.close());
        sheet.addEventListener('click', e => { if (e.target === sheet) sheet.close(); });

        // Phones: keep the sheet above the on-screen keyboard
        const view = window.visualViewport;
        if (view) {
            const lift = () => sheet.style.setProperty('--keyboard', Math.max(0, Math.round(window.innerHeight - view.height - view.offsetTop)) + 'px');
            view.addEventListener('resize', lift);
            view.addEventListener('scroll', lift);
        }
    })();

    // ──────────────────────────────────────────────────────────
    // 2. Header reference (fixed bar, no scroll effects)
    // ──────────────────────────────────────────────────────────
    const header = document.querySelector('.header');

    // ──────────────────────────────────────────────────────────
    // 3. Smooth Scroll for Anchor Links
    // ──────────────────────────────────────────────────────────
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            const targetId = this.getAttribute('href');
            if (targetId === '#') return;

            const target = document.querySelector(targetId);
            if (target) {
                e.preventDefault();
                const headerHeight = header ? header.offsetHeight : 0;
                const targetPosition = target.getBoundingClientRect().top + window.pageYOffset - headerHeight;

                window.scrollTo({
                    top: targetPosition,
                    behavior: 'smooth'
                });
            }
        });
    });

    // ──────────────────────────────────────────────────────────
    // 4. Active Navigation Link
    // ──────────────────────────────────────────────────────────
    const currentPage = window.location.pathname.split('/').pop() || 'index.html';
    const allNavLinks = document.querySelectorAll('.nav-link');

    allNavLinks.forEach(link => {
        const href = link.getAttribute('href');
        if (href === currentPage || (currentPage === '' && href === 'index.html')) {
            link.classList.add('active');
        }
    });

    // ──────────────────────────────────────────────────────────
    // 5. Form Validation
    // ──────────────────────────────────────────────────────────
    const contactForm = document.getElementById('contact-form');
    const quoteForm = document.getElementById('quote-form');

    function validateForm(formElements, e) {
        let isValid = true;

        formElements.forEach(({ element, validate, errorMessage }) => {
            if (element) {
                if (!validate(element.value)) {
                    isValid = false;
                    showError(element, errorMessage);
                } else {
                    clearError(element);
                }
            }
        });

        if (!isValid && e) {
            e.preventDefault();
        }

        return isValid;
    }

    if (contactForm) {
        contactForm.addEventListener('submit', function (e) {
            const isValid = validateForm([
                { element: document.getElementById('name'), validate: val => val.trim() !== '', errorMessage: 'Please enter your name' },
                { element: document.getElementById('phone'), validate: val => isValidPhone(val), errorMessage: 'Please enter a valid phone number' },
                { element: document.getElementById('message'), validate: val => val.trim() !== '', errorMessage: 'Please enter your message' }
            ], e);

            if (isValid) {
                submitLeadForm(e, contactForm);
            }
        });
    }

    if (quoteForm) {
        quoteForm.addEventListener('submit', function (e) {
            const isValid = validateForm([
                { element: document.getElementById('name'), validate: val => val.trim() !== '', errorMessage: 'Please enter your name' },
                { element: document.getElementById('phone'), validate: val => isValidPhone(val), errorMessage: 'Please enter a valid phone number' }
            ], e);

            if (isValid) {
                submitLeadForm(e, quoteForm);
            }
        });
    }

    function showError(input, message) {
        const formGroup = input.closest('.form-group');
        let error = formGroup.querySelector('.error-message');

        if (!error) {
            error = document.createElement('span');
            error.className = 'error-message';
            error.style.color = '#F44336';
            error.style.fontSize = '0.875rem';
            error.style.marginTop = '0.25rem';
            formGroup.appendChild(error);
        }

        error.textContent = message;
        input.style.borderColor = '#F44336';
    }

    function clearError(input) {
        const formGroup = input.closest('.form-group');
        const error = formGroup.querySelector('.error-message');

        if (error) {
            error.remove();
        }

        input.style.borderColor = '';
    }

    function isValidPhone(phone) {
        const phoneRegex = /^[\d\s\-\+\(\)]{10,}$/;
        return phoneRegex.test(phone);
    }

    // Guards shared by every Web3Forms form: the botcheck honeypot, a minimum
    // time on the page before submitting, and one submission in flight at a time.
    const FORM_MIN_MS = 4000;
    const pageStartedAt = Date.now();

    function passesSubmitGuards(form) {
        const honeypot = form.querySelector('input[name="botcheck"]');
        if (honeypot && honeypot.checked) {
            setFormStatus(form, 'We could not submit this form. Please message us on WhatsApp, or email sales@ray2voltsolar.com.', 'error');
            return false;
        }
        if (Date.now() - pageStartedAt < FORM_MIN_MS) {
            setFormStatus(form, 'Please review your details, then submit again.', 'error');
            return false;
        }
        if (form.dataset.r2vSubmitting === 'true') return false;
        return true;
    }

    // Campaign fields captured on arrival (section 0), added to the lead
    // payload unless the form already carries them as hidden inputs.
    function addCampaignFields(payload) {
        const campaign = window.ray2voltCampaign || { params: {}, landingPage: window.location.href };
        ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term', 'gclid', 'gbraid', 'wbraid'].forEach(key => {
            if (!payload[key] && campaign.params && campaign.params[key]) payload[key] = campaign.params[key];
        });
        if (!payload['Landing Page URL']) payload['Landing Page URL'] = campaign.landingPage || window.location.href;
        payload['Page URL'] = window.location.href;
        return payload;
    }

    // Test hook: sessionStorage.setItem('r2vDryRun', '1') logs the payload
    // and reports success without sending anything to Web3Forms.
    function postToWeb3Forms(payload) {
        let dryRun = false;
        try {
            dryRun = sessionStorage.getItem('r2vDryRun') === '1';
        } catch (error) {
            dryRun = false;
        }
        if (dryRun) {
            console.info('[r2v dry run] Web3Forms payload', payload);
            return Promise.resolve({ success: true, dryRun: true });
        }
        return fetch('https://api.web3forms.com/submit', {
            method: 'POST',
            body: JSON.stringify(payload),
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            }
        })
            .then(response => response.json()
                .catch(() => ({ success: response.ok, message: response.statusText })));
    }

    function submitLeadForm(e, form) {
        if (!form || !form.action.includes('web3forms.com')) return;

        e.preventDefault();
        if (!passesSubmitGuards(form)) return;
        form.dataset.r2vSubmitting = 'true';

        const submitButton = form.querySelector('[type="submit"]');
        const originalButtonHtml = submitButton ? submitButton.innerHTML : '';

        setFormStatus(form, 'Submitting your details...', 'info');
        setSubmitting(submitButton, true, 'Submitting...');

        const formData = new FormData(form);
        const payload = addCampaignFields(Object.fromEntries(formData.entries()));

        postToWeb3Forms(payload)
            .then(data => {
                if (!data.success) {
                    throw new Error(data.message || 'Form submission was not accepted.');
                }

                // C1: the thank-you page counts this lead once, and only now.
                if (window.ray2voltTracking) {
                    window.ray2voltTracking.markLeadSubmitted(window.ray2voltTracking.formIdOf(form));
                }
                const redirectInput = form.querySelector('input[name="redirect"]');
                window.location.href = localRedirect(redirectInput ? redirectInput.value : getThankYouUrl());
            })
            .catch(() => {
                form.dataset.r2vSubmitting = 'false';
                setSubmitting(submitButton, false, originalButtonHtml);
                setFormStatus(
                    form,
                    'We could not submit this form right now. Please message us on WhatsApp, or email sales@ray2voltsolar.com directly.',
                    'error'
                );
            });
    }

    // The live redirect URLs are absolute. On a local preview, stay on the
    // preview's origin so the session's lead token is still readable.
    function localRedirect(url) {
        try {
            const target = new URL(url, window.location.href);
            if (target.hostname === 'ray2voltsolar.com' && window.location.hostname !== 'ray2voltsolar.com') {
                return window.location.origin + target.pathname + target.search + target.hash;
            }
            return target.href;
        } catch (error) {
            return url;
        }
    }

    function getThankYouUrl() {
        const basePath = window.location.href.substring(0, window.location.href.lastIndexOf('/'));
        return basePath + '/thank-you.html';
    }

    function setSubmitting(button, isSubmitting, label) {
        if (!button) return;
        button.disabled = isSubmitting;
        button.setAttribute('aria-busy', isSubmitting ? 'true' : 'false');
        button.innerHTML = label;
    }

    function setFormStatus(form, message, type) {
        let status = form.querySelector('.form-submit-status');

        if (!status) {
            status = document.createElement('p');
            status.className = 'form-submit-status';
            status.setAttribute('role', 'status');
            status.style.marginTop = '1rem';
            status.style.fontSize = '0.9rem';
            status.style.textAlign = 'center';
            form.appendChild(status);
        }

        status.textContent = message;
        status.style.color = type === 'error' ? '#F44336' : '#10B981';
    }

    // ──────────────────────────────────────────────────────────
    // 5b. Newer lead forms (homepage proposal, bill upload, power audit,
    //     tender/RFQ, quote check, service request)
    //     <form data-r2v-form="<form id>"> posts to Web3Forms with the same
    //     access key and guards, adds the campaign fields and form_id, shows
    //     its success panel on the page (never a campaign thank-you page)
    //     and reports generate_lead.
    // ──────────────────────────────────────────────────────────
    function fieldIsValid(field) {
        const value = (field.value || '').trim();
        if (field.type === 'checkbox') return !field.required || field.checked;
        if (field.type === 'radio') {
            return !field.required || !!(field.form && Array.from(field.form.elements)
                .some(other => other.type === 'radio' && other.name === field.name && other.checked));
        }
        if (field.required && !value) return false;
        if (!value) return true;
        if (field.type === 'tel') return isValidPhone(value);
        if (field.type === 'email') return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value);
        if (field.type === 'date' && field.min && value < field.min) return false;
        return true;
    }

    function setFieldError(field, message) {
        const group = field.closest('.form-group');
        if (!group) return;
        let error = group.querySelector('.error-message');
        if (message) {
            if (!error) {
                error = document.createElement('span');
                error.className = 'error-message';
                error.id = `${field.id || field.name.replace(/\W+/g, '-')}-error`;
                group.appendChild(error);
            }
            error.textContent = message;
            field.setAttribute('aria-invalid', 'true');
            field.setAttribute('aria-describedby', [field.getAttribute('data-hint-id'), error.id].filter(Boolean).join(' '));
        } else {
            if (error) error.remove();
            field.removeAttribute('aria-invalid');
            if (field.getAttribute('data-hint-id')) field.setAttribute('aria-describedby', field.getAttribute('data-hint-id'));
            else field.removeAttribute('aria-describedby');
        }
    }

    document.querySelectorAll('form[data-r2v-form]').forEach(function (form) {
        const formId = form.getAttribute('data-r2v-form');
        const fields = Array.from(form.querySelectorAll('input, select, textarea'))
            .filter(field => field.type !== 'hidden' && field.name !== 'botcheck');

        // A date field that asks for a preferred day cannot be set in the past.
        form.querySelectorAll('input[type="date"][data-min-today]').forEach(field => {
            const today = new Date();
            today.setMinutes(today.getMinutes() - today.getTimezoneOffset());
            field.min = today.toISOString().slice(0, 10);
        });

        fields.forEach(field => {
            const hint = field.getAttribute('aria-describedby');
            if (hint) field.setAttribute('data-hint-id', hint);
            field.addEventListener(field.tagName === 'SELECT' || field.type === 'checkbox' || field.type === 'date' ? 'change' : 'input', function () {
                if (field.getAttribute('aria-invalid') !== 'true' || !fieldIsValid(field)) return;
                fields.forEach(other => { if (other === field || (field.type === 'radio' && other.name === field.name)) setFieldError(other, ''); });
            });
        });

        form.addEventListener('submit', function (e) {
            e.preventDefault();

            let firstInvalid = null;
            fields.forEach(field => {
                if (fieldIsValid(field)) {
                    setFieldError(field, '');
                } else {
                    setFieldError(field, field.getAttribute('data-error') || 'Please check this field.');
                    if (!firstInvalid) firstInvalid = field;
                }
            });
            if (firstInvalid) {
                const fold = firstInvalid.closest('details');
                if (fold) fold.open = true;
                firstInvalid.focus();
                return;
            }
            if (!passesSubmitGuards(form)) return;
            form.dataset.r2vSubmitting = 'true';

            const submitButton = form.querySelector('[type="submit"]');
            const originalButtonHtml = submitButton ? submitButton.innerHTML : '';
            setSubmitting(submitButton, true, 'Sending...');
            setFormStatus(form, 'Sending your details...', 'info');

            const payload = addCampaignFields(Object.fromEntries(new FormData(form).entries()));
            payload.form_id = formId;

            postToWeb3Forms(payload)
                .then(data => {
                    if (!data.success) throw new Error(data.message || 'Form submission was not accepted.');
                    if (window.ray2voltTracking) window.ray2voltTracking.reportLead(formId);
                    const success = document.querySelector(`[data-success-for="${formId}"]`);
                    if (success) {
                        form.hidden = true;
                        success.hidden = false;
                        success.focus();
                    } else {
                        setSubmitting(submitButton, true, 'Sent');
                        setFormStatus(form, 'Thank you. We have your details and will call you on the number you gave.', 'success');
                    }
                })
                .catch(() => {
                    form.dataset.r2vSubmitting = 'false';
                    setSubmitting(submitButton, false, originalButtonHtml);
                    setFormStatus(
                        form,
                        'We could not send this form right now. Please message us on WhatsApp, or email sales@ray2voltsolar.com.',
                        'error'
                    );
                });
        });
    });

    // ──────────────────────────────────────────────────────────
    // 6. Scroll Reveal Animations
    // ──────────────────────────────────────────────────────────
    const revealElements = document.querySelectorAll('.reveal');

    if (revealElements.length > 0 && 'IntersectionObserver' in window) {
        const revealObserver = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('revealed');
                    revealObserver.unobserve(entry.target);
                }
            });
        }, {
            threshold: 0.1,
            rootMargin: '0px 0px -60px 0px'
        });

        revealElements.forEach(el => revealObserver.observe(el));
    }

    // ──────────────────────────────────────────────────────────
    // 6b. Infographics (visual.css): bars grow and lines draw once, when
    //     they scroll into view. Without this class they are simply there.
    // ──────────────────────────────────────────────────────────
    const infographics = document.querySelectorAll('.ig');
    if (infographics.length > 0 && 'IntersectionObserver' in window) {
        document.documentElement.classList.add('ig-anim');
        const igObserver = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('is-in');
                    igObserver.unobserve(entry.target);
                }
            });
        }, { rootMargin: '0px 0px -12% 0px' });
        infographics.forEach(el => igObserver.observe(el));
        // Printing must never catch a chart before it has drawn
        window.addEventListener('beforeprint', () => infographics.forEach(el => el.classList.add('is-in')));
    }

    // ──────────────────────────────────────────────────────────
    // 7. Animated Counter for Hero Stats
    // ──────────────────────────────────────────────────────────
    // The counter always ends on the exact published text, so approved wording
    // such as "1,000+" keeps its comma (D3). Intermediate frames use the same
    // Indian digit grouping when the original number was grouped.
    function animateCounter(el, target, suffix = '', grouped = false, finalText = '') {
        const duration = 2000;
        const startTime = performance.now();

        function update(currentTime) {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);

            // Ease out cubic
            const eased = 1 - Math.pow(1 - progress, 3);
            const current = Math.round(eased * target);

            el.textContent = (grouped ? current.toLocaleString('en-IN') : String(current)) + suffix;

            if (progress < 1) {
                requestAnimationFrame(update);
            } else if (finalText) {
                el.textContent = finalText;
            }
        }

        requestAnimationFrame(update);
    }

    const heroStats = document.querySelectorAll('.hero-stat h3, [data-count]');
    const reduceCounterMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (heroStats.length > 0 && 'IntersectionObserver' in window && !reduceCounterMotion) {
        const statsObserver = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const el = entry.target;
                    const text = el.textContent.trim();

                    // Parse the number and suffix from text like "1,000+", "5 MW+", "100%".
                    // The separator between them is kept, so "5 MW+" stays "5 MW+".
                    const match = text.match(/^([\d,]+)(\s*)(.*)$/);
                    if (match) {
                        const num = parseInt(match[1].replace(/,/g, ''), 10);
                        const suffix = match[2] + (match[3] || '');
                        animateCounter(el, num, suffix, match[1].indexOf(',') !== -1, text);
                    }

                    statsObserver.unobserve(el);
                }
            });
        }, {
            threshold: 0.5
        });

        heroStats.forEach(stat => statsObserver.observe(stat));
    }

    // ──────────────────────────────────────────────────────────
    // 7b. Scheme end-date line (B19): days-left counter, removed
    //     once the date has passed (end of that day, IST)
    // ──────────────────────────────────────────────────────────
    document.querySelectorAll('[data-deadline]').forEach(line => {
        const end = new Date(line.getAttribute('data-deadline') + 'T23:59:59+05:30');
        if (isNaN(end)) return;
        const daysLeft = Math.ceil((end - Date.now()) / 86400000);
        if (daysLeft <= 0) {
            line.remove();
            return;
        }
        const counter = line.querySelector('[data-days-left]');
        if (counter) {
            counter.innerHTML = `<strong>${daysLeft}</strong> ${daysLeft === 1 ? 'day' : 'days'} left`;
            counter.hidden = false;
        }
    });

    // ──────────────────────────────────────────────────────────
    // 8. Scroll to Top Button
    // ──────────────────────────────────────────────────────────
    const scrollToTopBtn = document.querySelector('.scroll-to-top');

    if (scrollToTopBtn) {
        let isScrollBtnVisible = window.scrollY > 400;
        if (isScrollBtnVisible) scrollToTopBtn.classList.add('visible');

        window.addEventListener('scroll', function () {
            const shouldShow = window.scrollY > 400;
            if (shouldShow !== isScrollBtnVisible) {
                isScrollBtnVisible = shouldShow;
                scrollToTopBtn.classList.toggle('visible', shouldShow);
            }
        }, { passive: true });

        scrollToTopBtn.addEventListener('click', function () {
            window.scrollTo({
                top: 0,
                behavior: 'smooth'
            });
        });
    }

    // ──────────────────────────────────────────────────────────
    // 9. Subtle Parallax on Hero Decorations
    // ──────────────────────────────────────────────────────────
    const hero = document.querySelector('.hero');
    const heroImage = hero ? hero.querySelector('.hero-image') : null;
    if (heroImage && !reduceCounterMotion) {
        let parallaxTicking = false;
        window.addEventListener('scroll', function () {
            if (!parallaxTicking) {
                parallaxTicking = true;
                window.requestAnimationFrame(function () {
                    const scrolled = window.scrollY;
                    if (scrolled < window.innerHeight) {
                        heroImage.style.transform = `translate3d(0, ${scrolled * 0.06}px, 0)`;
                    }
                    parallaxTicking = false;
                });
            }
        }, { passive: true });
    }

    // ──────────────────────────────────────────────────────────
    // 10. Card Tilt Micro-interaction (Desktop only, lazy-bound)
    // ──────────────────────────────────────────────────────────
    if (!reduceCounterMotion && window.matchMedia && window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
        const initializedCards = typeof WeakSet === 'function' ? new WeakSet() : null;
        document.addEventListener('pointerover', function (e) {
            const card = e.target && e.target.closest ? e.target.closest('.card') : null;
            if (!card) return;
            if (initializedCards) {
                if (initializedCards.has(card)) return;
                initializedCards.add(card);
            } else if (card.dataset.r2vTiltInit) {
                return;
            } else {
                card.dataset.r2vTiltInit = '1';
            }

            // Cards that hold a form stay perfectly still - a shell that lifts and
            // tilts under the pointer makes the fields inside it hard to aim at.
            if (card.querySelector('form') || card.closest('form')) return;

            let rect = card.getBoundingClientRect();
            let tiltRaf = 0;

            card.addEventListener('mouseenter', function () {
                rect = card.getBoundingClientRect();
            }, { passive: true });

            card.addEventListener('mousemove', function (ev) {
                if (!rect) rect = card.getBoundingClientRect();
                const clientX = ev.clientX;
                const clientY = ev.clientY;
                if (tiltRaf) return;
                tiltRaf = window.requestAnimationFrame(function () {
                    tiltRaf = 0;
                    if (!rect) return;
                    const x = clientX - rect.left;
                    const y = clientY - rect.top;
                    const centerX = rect.width / 2;
                    const centerY = rect.height / 2;
                    const rotateX = ((y - centerY) / centerY) * -3;
                    const rotateY = ((x - centerX) / centerX) * 3;

                    card.style.transform = `translateY(-6px) perspective(1000px) rotateX(${rotateX}deg) rotateY(${rotateY}deg)`;
                });
            }, { passive: true });

            const resetTilt = function () {
                if (tiltRaf) {
                    window.cancelAnimationFrame(tiltRaf);
                    tiltRaf = 0;
                }
                rect = null;
                card.style.transform = '';
            };

            card.addEventListener('mouseleave', resetTilt, { passive: true });
            // A right-click opens the context menu without firing mouseleave,
            // which would otherwise leave the card frozen mid-tilt.
            card.addEventListener('contextmenu', resetTilt, { passive: true });
        }, { passive: true });
    }

    // ──────────────────────────────────────────────────────────
    // 11. WhatsApp Lead-Capture Modal (Lazy-mounted on first interaction)
    // ──────────────────────────────────────────────────────────
    (function initWhatsAppModal() {
        const WA_PHONE = '919666068140';
        const tracking = window.ray2voltTracking;
        const WA_CONVERSION_SEND_TO = tracking ? tracking.config.whatsappLeadConversion : '';
        let modalController = null;

        function ensureModal() {
            if (modalController) return modalController;

            // ── Inject CSS ──
            const style = document.createElement('style');
            style.textContent = `
                /* Overlay */
                .wa-modal-overlay {
                    position: fixed;
                    inset: 0;
                    background: rgba(0, 0, 0, 0.6);
                    backdrop-filter: blur(6px);
                    -webkit-backdrop-filter: blur(6px);
                    z-index: 10000;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    padding: 1rem;
                    opacity: 0;
                    visibility: hidden;
                    transition: opacity 0.3s ease, visibility 0.3s ease;
                }
                .wa-modal-overlay.active {
                    opacity: 1;
                    visibility: visible;
                }

                /* Card */
                .wa-modal {
                    background: rgba(15, 23, 42, 0.92);
                    border: 1px solid rgba(56, 189, 248, 0.2);
                    border-radius: 24px;
                    padding: 2.5rem 2rem 2rem;
                    width: 100%;
                    max-width: 440px;
                    position: relative;
                    box-shadow: 0 25px 60px rgba(0, 0, 0, 0.5),
                                inset 0 1px 0 rgba(255, 255, 255, 0.08);
                    backdrop-filter: blur(24px);
                    -webkit-backdrop-filter: blur(24px);
                    transform: translateY(30px) scale(0.95);
                    transition: transform 0.35s cubic-bezier(0.16, 1, 0.3, 1);
                }
                .wa-modal-overlay.active .wa-modal {
                    transform: translateY(0) scale(1);
                }

                /* Close button */
                .wa-modal-close {
                    position: absolute;
                    top: 1rem;
                    right: 1rem;
                    width: 36px;
                    height: 36px;
                    border-radius: 50%;
                    background: rgba(255, 255, 255, 0.06);
                    border: 1px solid rgba(255, 255, 255, 0.1);
                    color: rgba(255, 255, 255, 0.6);
                    font-size: 1.25rem;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    cursor: pointer;
                    transition: all 0.2s ease;
                    line-height: 1;
                }
                .wa-modal-close:hover {
                    background: rgba(255, 255, 255, 0.12);
                    color: #fff;
                }

                /* Header */
                .wa-modal-header {
                    text-align: center;
                    margin-bottom: 1.75rem;
                }
                .wa-modal-header .wa-icon {
                    width: 56px;
                    height: 56px;
                    border-radius: 16px;
                    background: linear-gradient(135deg, #25D366 0%, #128C7E 100%);
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    margin: 0 auto 1rem;
                    box-shadow: 0 8px 24px rgba(37, 211, 102, 0.3);
                }
                .wa-modal-header .wa-icon svg {
                    width: 28px;
                    height: 28px;
                    fill: #fff;
                }
                .wa-modal-header h3 {
                    font-family: 'Google Sans Flex', sans-serif;
                    font-size: 1.35rem;
                    font-weight: 700;
                    color: #fff;
                    margin-bottom: 0.35rem;
                    text-shadow: none;
                }
                .wa-modal-header p {
                    font-size: 0.875rem;
                    color: rgba(255, 255, 255, 0.55);
                    margin: 0;
                }

                /* Form fields */
                .wa-modal-form {
                    display: flex;
                    flex-direction: column;
                    gap: 1rem;
                }
                .wa-modal-field label {
                    display: block;
                    font-size: 0.8rem;
                    font-weight: 600;
                    color: rgba(255, 255, 255, 0.7);
                    margin-bottom: 0.4rem;
                    letter-spacing: 0.02em;
                }
                .wa-modal-field input,
                .wa-modal-field select {
                    width: 100%;
                    padding: 0.8rem 1rem;
                    background: rgba(255, 255, 255, 0.05);
                    border: 1px solid rgba(255, 255, 255, 0.12);
                    border-radius: 12px;
                    color: #fff;
                    font-family: 'Assistant', sans-serif;
                    font-size: 0.95rem;
                    transition: all 0.25s ease;
                    outline: none;
                }
                .wa-modal-field input::placeholder {
                    color: rgba(255, 255, 255, 0.3);
                }
                .wa-modal-field input:focus,
                .wa-modal-field select:focus {
                    border-color: #25D366;
                    background: rgba(255, 255, 255, 0.08);
                    box-shadow: 0 0 0 3px rgba(37, 211, 102, 0.15);
                }
                .wa-modal-field select option {
                    background: #0f172a;
                    color: #fff;
                }
                .wa-modal-field.wa-error input,
                .wa-modal-field.wa-error select {
                    border-color: #F44336;
                    box-shadow: 0 0 0 3px rgba(244, 67, 54, 0.12);
                }
                .wa-modal-field .wa-error-msg {
                    font-size: 0.75rem;
                    color: #F44336;
                    margin-top: 0.3rem;
                    display: none;
                }
                .wa-modal-field.wa-error .wa-error-msg {
                    display: block;
                }

                /* Property type selector */
                .wa-type-row {
                    display: flex;
                    gap: 0.5rem;
                }
                .wa-type-option {
                    flex: 1;
                    position: relative;
                    cursor: pointer;
                }
                .wa-modal-field .wa-type-option {
                    margin-bottom: 0;
                }
                .wa-type-option input {
                    position: absolute;
                    opacity: 0;
                    height: 0;
                    width: 0;
                }
                .wa-type-label {
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    padding: 0.7rem 0.5rem;
                    font-weight: 600;
                    font-size: 0.875rem;
                    color: rgba(255, 255, 255, 0.55);
                    background: rgba(255, 255, 255, 0.04);
                    border: 1px solid rgba(255, 255, 255, 0.1);
                    border-radius: 10px;
                    transition: all 0.25s ease;
                    user-select: none;
                    gap: 0.4rem;
                }
                .wa-type-option input:checked + .wa-type-label {
                    background: linear-gradient(135deg, #25D366 0%, #128C7E 100%);
                    color: #fff;
                    border-color: transparent;
                    box-shadow: 0 4px 12px rgba(37, 211, 102, 0.3);
                }

                /* Submit */
                .wa-modal-submit {
                    width: 100%;
                    padding: 0.9rem;
                    font-family: 'Google Sans Flex', sans-serif;
                    font-size: 1rem;
                    font-weight: 700;
                    color: #fff;
                    background: linear-gradient(135deg, #25D366 0%, #128C7E 100%);
                    border: none;
                    border-radius: 12px;
                    cursor: pointer;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    gap: 0.6rem;
                    transition: all 0.25s ease;
                    box-shadow: 0 4px 20px rgba(37, 211, 102, 0.3);
                    margin-top: 0.25rem;
                }
                .wa-modal-submit:hover {
                    box-shadow: 0 8px 30px rgba(37, 211, 102, 0.45);
                }
                .wa-modal-submit svg {
                    width: 20px;
                    height: 20px;
                    fill: #fff;
                }

                /* Step machinery */
                .wa-step {
                    display: flex;
                    flex-direction: column;
                    gap: 1rem;
                }
                .wa-step[hidden] {
                    display: none;
                }
                .wa-progress {
                    display: grid;
                    grid-template-columns: repeat(2, 1fr);
                    gap: 0.5rem;
                    margin-bottom: 1.25rem;
                    padding-bottom: 1.1rem;
                    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
                    counter-reset: wa-step;
                    list-style: none;
                    padding-left: 0;
                }
                .wa-progress li {
                    position: relative;
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    gap: 0.4rem;
                    counter-increment: wa-step;
                    font-size: 0.7rem;
                    font-weight: 600;
                    letter-spacing: 0.02em;
                    text-align: center;
                    color: rgba(255, 255, 255, 0.45);
                    transition: color 0.25s ease;
                }
                .wa-progress li::before {
                    content: counter(wa-step);
                    position: relative;
                    z-index: 1;
                    display: inline-flex;
                    align-items: center;
                    justify-content: center;
                    width: 1.75rem;
                    height: 1.75rem;
                    border: 1px solid rgba(255, 255, 255, 0.2);
                    border-radius: 50%;
                    background: #0f172a;
                    font-size: 0.78rem;
                    font-weight: 700;
                    transition: all 0.25s ease;
                }
                .wa-progress li::after {
                    content: '';
                    position: absolute;
                    top: 0.8125rem;
                    right: 50%;
                    width: 100%;
                    height: 2px;
                    background: rgba(255, 255, 255, 0.12);
                }
                .wa-progress li:first-child::after {
                    display: none;
                }
                .wa-progress li.is-active,
                .wa-progress li.is-complete {
                    color: #fff;
                }
                .wa-progress li.is-active::before,
                .wa-progress li.is-complete::before {
                    color: #06301c;
                    background: #25D366;
                    border-color: #25D366;
                    box-shadow: 0 0 0 4px rgba(37, 211, 102, 0.16);
                }
                .wa-progress li.is-complete::before {
                    content: "✓";
                }
                .wa-progress li.is-complete::after {
                    background: #25D366;
                }

                /* Step navigation */
                .wa-modal-nav {
                    display: flex;
                    gap: 0.6rem;
                    margin-top: 0.25rem;
                }
                .wa-modal-back {
                    flex: 0 0 auto;
                    padding: 0.9rem 1.1rem;
                    font-family: 'Google Sans Flex', sans-serif;
                    font-size: 0.95rem;
                    font-weight: 600;
                    color: rgba(255, 255, 255, 0.7);
                    background: rgba(255, 255, 255, 0.06);
                    border: 1px solid rgba(255, 255, 255, 0.12);
                    border-radius: 12px;
                    cursor: pointer;
                    transition: all 0.25s ease;
                }
                .wa-modal-back:hover {
                    color: #fff;
                    background: rgba(255, 255, 255, 0.1);
                }
                .wa-modal-nav .wa-modal-submit {
                    margin-top: 0;
                }

                /* Responsive */
                @media (max-width: 480px) {
                    .wa-modal {
                        padding: 2rem 1.25rem 1.5rem;
                        border-radius: 20px;
                    }
                    .wa-modal-header h3 { font-size: 1.15rem; }
                }
            `;
            document.head.appendChild(style);

            // ── Inject Modal HTML ──
            const overlay = document.createElement('div');
            overlay.className = 'wa-modal-overlay';
            overlay.id = 'wa-modal-overlay';
            overlay.innerHTML = `
                <div class="wa-modal">
                    <button class="wa-modal-close" id="wa-modal-close" aria-label="Close">&times;</button>

                    <div class="wa-modal-header">
                        <div class="wa-icon">
                            <svg viewBox="0 0 24 24"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/></svg>
                        </div>
                        <h3>Chat with us on WhatsApp</h3>
                        <p>Fill in your details so we can help you better</p>
                    </div>

                    <ol class="wa-progress" id="wa-progress">
                        <li class="is-active">Your property</li>
                        <li>Your details</li>
                    </ol>

                    <form class="wa-modal-form" id="wa-modal-form" novalidate>
                        <!-- ── Step 1: property ── -->
                        <div class="wa-step" id="wa-step-1">
                            <div class="wa-modal-field" id="wa-field-type">
                                <label>Building Type *</label>
                                <div class="wa-type-row">
                                    <label class="wa-type-option">
                                        <input type="radio" name="wa-property" value="Residential" checked />
                                        <span class="wa-type-label">🏠 Residential</span>
                                    </label>
                                    <label class="wa-type-option">
                                        <input type="radio" name="wa-property" value="Commercial" />
                                        <span class="wa-type-label">🏢 Commercial</span>
                                    </label>
                                </div>
                            </div>

                            <div class="wa-modal-field" id="wa-field-bill">
                                <label for="wa-bill">Approx. Monthly Electricity Bill *</label>
                                <select id="wa-bill">
                                    <option value="" disabled selected>Select bill range</option>
                                    <option value="Less than ₹500">Less than ₹500</option>
                                    <option value="₹500 - ₹1,000">₹500 - ₹1,000</option>
                                    <option value="₹1,000 - ₹2,000">₹1,000 - ₹2,000</option>
                                    <option value="₹2,000 - ₹4,000">₹2,000 - ₹4,000</option>
                                    <option value="₹4,000+">₹4,000+</option>
                                </select>
                                <div class="wa-error-msg">Please select your bill range</div>
                            </div>

                            <div class="wa-modal-field" id="wa-field-roof">
                                <label for="wa-roof">Available Roof Area (sq ft) *</label>
                                <input type="text" id="wa-roof" placeholder="e.g. 800" inputmode="numeric" />
                                <div class="wa-error-msg">Please enter your approximate roof area</div>
                            </div>

                            <button type="button" class="wa-modal-submit" id="wa-next">
                                Continue
                                <svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>
                            </button>
                        </div>

                        <!-- ── Step 2: contact ── -->
                        <div class="wa-step" id="wa-step-2" hidden>
                            <div class="wa-modal-field" id="wa-field-name">
                                <label for="wa-name">Full Name *</label>
                                <input type="text" id="wa-name" placeholder="Enter your full name" autocomplete="name" />
                                <div class="wa-error-msg">Please enter your name</div>
                            </div>

                            <div class="wa-modal-field" id="wa-field-phone">
                                <label for="wa-phone">Phone Number *</label>
                                <input type="tel" id="wa-phone" placeholder="+91 90000 00000" autocomplete="tel" inputmode="tel" />
                                <div class="wa-error-msg">Please enter a valid phone number</div>
                            </div>

                            <div class="wa-modal-field" id="wa-field-location">
                                <label for="wa-location">Location / City *</label>
                                <input type="text" id="wa-location" placeholder="e.g. Tirupati" autocomplete="address-level2" />
                                <div class="wa-error-msg">Please enter your location</div>
                            </div>

                            <div class="wa-modal-field" id="wa-field-email">
                                <label for="wa-email">Email ID *</label>
                                <input type="email" id="wa-email" placeholder="you@example.com" autocomplete="email" inputmode="email" />
                                <div class="wa-error-msg">Please enter a valid email address</div>
                            </div>

                            <div class="wa-modal-nav">
                                <button type="button" class="wa-modal-back" id="wa-back">Back</button>
                                <button type="submit" class="wa-modal-submit">
                                    <svg viewBox="0 0 24 24"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/></svg>
                                    Send via WhatsApp
                                </button>
                            </div>
                        </div>
                    </form>
                </div>
            `;
            document.body.appendChild(overlay);

            // ── Helpers ──
            const modalOverlay = document.getElementById('wa-modal-overlay');
            const modalClose   = document.getElementById('wa-modal-close');
            const modalForm    = document.getElementById('wa-modal-form');

            function openModal() {
                window.requestAnimationFrame(() => {
                    modalOverlay.classList.add('active');
                });
                document.body.style.overflow = 'hidden';
                // Focus the first field of the visible step after animation
                setTimeout(() => {
                    const panel = modalOverlay.querySelector('.wa-step:not([hidden])');
                    const field = panel && panel.querySelector('input:not([type="radio"]), select');
                    if (field) field.focus();
                }, 350);
            }

            function closeModal() {
                modalOverlay.classList.remove('active');
                document.body.style.overflow = '';
            }

            function resetForm() {
                modalForm.reset();
                modalForm.querySelectorAll('.wa-modal-field').forEach(f => f.classList.remove('wa-error'));
                showStep(0);
            }

            // ── Close triggers ──
            modalClose.addEventListener('click', () => { closeModal(); resetForm(); });
            modalOverlay.addEventListener('click', (e) => {
                if (e.target === modalOverlay) { closeModal(); resetForm(); }
            });
            document.addEventListener('keydown', (e) => {
                if (e.key === 'Escape' && modalOverlay.classList.contains('active')) {
                    closeModal(); resetForm();
                }
            });

            // ── Step navigation ──
            const stepPanels  = [document.getElementById('wa-step-1'), document.getElementById('wa-step-2')];
            const progressLis = Array.from(document.getElementById('wa-progress').children);
            let currentStep = 0;

            function showStep(index) {
                currentStep = Math.max(0, Math.min(index, stepPanels.length - 1));
                stepPanels.forEach((panel, i) => { panel.hidden = i !== currentStep; });
                progressLis.forEach((li, i) => {
                    li.classList.toggle('is-active', i === currentStep);
                    li.classList.toggle('is-complete', i < currentStep);
                });
                const firstField = stepPanels[currentStep].querySelector('input:not([type="radio"]), select');
                if (firstField) setTimeout(() => firstField.focus(), 120);
            }

            function markError(fieldId, hasError) {
                document.getElementById(fieldId).classList.toggle('wa-error', hasError);
                return !hasError;
            }

            function validateStep1() {
                const bill = document.getElementById('wa-bill').value;
                const roof = document.getElementById('wa-roof').value.trim();
                let ok = markError('wa-field-bill', !bill);
                ok = markError('wa-field-roof', !roof) && ok;
                return ok;
            }

            function validateStep2() {
                const name     = document.getElementById('wa-name').value.trim();
                const phone    = document.getElementById('wa-phone').value.trim();
                const location = document.getElementById('wa-location').value.trim();
                const email    = document.getElementById('wa-email').value.trim();
                let ok = markError('wa-field-name', !name);
                ok = markError('wa-field-phone', !/^[\d\s\-\+\(\)]{10,}$/.test(phone)) && ok;
                ok = markError('wa-field-location', !location) && ok;
                ok = markError('wa-field-email', !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) && ok;
                return ok;
            }

            document.getElementById('wa-next').addEventListener('click', function () {
                if (validateStep1()) showStep(1);
            });

            document.getElementById('wa-back').addEventListener('click', function () {
                showStep(0);
            });

            // ── Form submit → report conversion, then build WhatsApp message ──
            modalForm.addEventListener('submit', function (e) {
                e.preventDefault();

                if (!validateStep1()) { showStep(0); return; }
                if (!validateStep2()) return;

                const typeEl   = document.querySelector('input[name="wa-property"]:checked');
                const type     = typeEl ? typeEl.value : 'Residential';
                const bill     = document.getElementById('wa-bill').value;
                const roof     = document.getElementById('wa-roof').value.trim();
                const name     = document.getElementById('wa-name').value.trim();
                const phone    = document.getElementById('wa-phone').value.trim();
                const location = document.getElementById('wa-location').value.trim();
                const email    = document.getElementById('wa-email').value.trim();

                try {
                    if (tracking) {
                        const transactionId = tracking.newId('wa');
                        tracking.sendConversion(WA_CONVERSION_SEND_TO, transactionId);
                        tracking.sendEvent('whatsapp_click', { method: 'lead_popup' });
                    }
                } catch (error) {
                    // Never let a tracking failure block the WhatsApp handoff.
                }

                const message = `Hi Ray2Volt,

I'd like to know more about going solar. Here are my details:

*MY PROPERTY*
🏠 *Building Type:* ${type}
💡 *Approx. Monthly Bill:* ${bill}
📐 *Available Roof Area:* ${roof} sq ft

*MY CONTACT DETAILS*
👤 *Name:* ${name}
📞 *Phone:* ${phone}
📍 *Location:* ${location}
✉️ *Email:* ${email}

Please share a system recommendation, the subsidy I qualify for, and an approximate cost and payback for my property.

Thank you!`;

                const waUrl = `https://wa.me/${WA_PHONE}?text=${encodeURIComponent(message)}`;

                closeModal();
                resetForm();

                window.open(waUrl, '_blank');
            });

            // Live clear errors on input
            [
                ['wa-bill',     'wa-field-bill',     'change'],
                ['wa-roof',     'wa-field-roof',     'input'],
                ['wa-name',     'wa-field-name',     'input'],
                ['wa-phone',    'wa-field-phone',    'input'],
                ['wa-location', 'wa-field-location', 'input'],
                ['wa-email',    'wa-field-email',    'input']
            ].forEach(([inputId, fieldId, evt]) => {
                document.getElementById(inputId).addEventListener(evt, function () {
                    if (this.value.trim()) document.getElementById(fieldId).classList.remove('wa-error');
                });
            });

            showStep(0);
            modalController = { openModal, resetForm };
            return modalController;
        }

        // ── Intercept wa.me links ──
        // Links marked data-wa-direct open WhatsApp with their own pre-filled
        // text (bill, quote and tender uploads), so the pop-up leaves them alone.
        document.addEventListener('click', function (e) {
            const link = e.target.closest && e.target.closest('a[href*="wa.me"]');
            if (!link || link.hasAttribute('data-wa-direct')) return;
            e.preventDefault();
            const ctrl = ensureModal();
            ctrl.resetForm();
            ctrl.openModal();
        });
    })();

    // ──────────────────────────────────────────────────────────
    // 12. Instant Same-Origin Link Prefetching & Speculation Rules
    // ──────────────────────────────────────────────────────────
    (function initLinkPrefetch() {
        if (navigator.connection && (navigator.connection.saveData || /2g/.test(navigator.connection.effectiveType || ''))) {
            return;
        }
        if (typeof HTMLScriptElement !== 'undefined' &&
            typeof HTMLScriptElement.supports === 'function' &&
            HTMLScriptElement.supports('speculationrules')) {
            try {
                const specScript = document.createElement('script');
                specScript.type = 'speculationrules';
                specScript.textContent = JSON.stringify({
                    prefetch: [{
                        source: 'document',
                        where: {
                            and: [
                                { href_matches: '/*' },
                                { not: { selector_matches: '[target="_blank"], [download], [data-no-prefetch]' } }
                            ]
                        },
                        eagerness: 'moderate'
                    }],
                    prerender: [{
                        source: 'document',
                        where: {
                            and: [
                                { href_matches: '/*' },
                                { not: { selector_matches: '[target="_blank"], [download], [data-no-prefetch]' } }
                            ]
                        },
                        eagerness: 'conservative'
                    }]
                });
                document.head.appendChild(specScript);
                return;
            } catch (err) {
                // Fall back to link rel="prefetch" below.
            }
        }
        const prefetched = new Set();
        function maybePrefetch(e) {
            const link = e.target.closest && e.target.closest('a[href]');
            if (!link) return;
            const rawHref = link.getAttribute('href');
            if (!rawHref || rawHref.startsWith('#') || /^(?:mailto|tel|javascript):/i.test(rawHref)) return;
            if (link.target === '_blank' || link.hasAttribute('download')) return;
            let url;
            try {
                url = new URL(link.href, window.location.href);
            } catch (err) {
                return;
            }
            if (url.origin !== window.location.origin) return;
            if (url.pathname === window.location.pathname && url.search === window.location.search) return;
            const key = url.pathname + url.search;
            if (prefetched.has(key)) return;
            prefetched.add(key);

            const hint = document.createElement('link');
            hint.rel = 'prefetch';
            hint.href = key;
            hint.as = 'document';
            document.head.appendChild(hint);
        }
        document.addEventListener('pointerover', maybePrefetch, { passive: true });
        document.addEventListener('touchstart', maybePrefetch, { passive: true });
    })();

});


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
        document.documentElement.lang === 'en' && document.querySelector('.footer') &&
        !document.querySelector('.simple-quote-section, .claim-section')) {
        const bar = document.createElement('nav');
        const inBlog = /\/blog\//.test(location.pathname);
        const quote = document.querySelector('#business-proposal') ? '#business-proposal' : (inBlog ? '../' : '') + 'get-quote.html';
        bar.className = 'phone-bar';
        bar.setAttribute('aria-label', 'Contact');
        bar.innerHTML =
            '<a href="https://wa.me/919666068140" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 11.5a8.38 8.38 0 0 1-12.2 7.45L3 21l2.05-5.8A8.5 8.5 0 1 1 21 11.5z"/></svg>WhatsApp</a>' +
            '<a class="phone-bar__main" href="' + quote + '">Get a free quote</a>';

        document.body.append(bar);
        const near = new Set();
        const place = function () {
            const show = window.scrollY > window.innerHeight * 0.7 && near.size === 0;
            if (bar.inert === !show) return;
            bar.classList.toggle('is-shown', show);
            bar.inert = !show;
        };
        const watch = new IntersectionObserver(entries => {
            entries.forEach(entry => near[entry.isIntersecting ? 'add' : 'delete'](entry.target));
            place();
        });
        document.querySelectorAll('.footer, form').forEach(el => watch.observe(el));
        window.addEventListener('scroll', place, { passive: true });
        bar.inert = true;
    }

    // ──────────────────────────────────────────────────────────
    // 1d. Quote form over any page. Every "Get a quote" link opens it in
    //     place: three answers, no page change. The link still works as a
    //     link without JavaScript, or in a new tab.
    // ──────────────────────────────────────────────────────────
    const quoteLinks = 'a[href$="get-quote.html"], a[href$="#business-proposal"], a[data-quote]';
    const inlineQuote = window.HTMLDialogElement && document.documentElement.lang === 'en' &&
        !document.getElementById('quote-form') && document.querySelector(quoteLinks);
    if (inlineQuote) {
        let sheet;
        function buildQuote() {
            sheet = document.createElement('dialog');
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
                '<p class="form-note mb-0">We use these details to reply to you. Our <a class="text-link" href="' + base + 'privacy-policy.html">privacy policy</a> explains the rest.</p></form>' +
                '<div class="form-success" data-success-for="quick-quote" tabindex="-1" hidden><h3>Thank you, we have your details</h3><p>We\'ll call you on the number you gave. Send your electricity bill on WhatsApp and we can size your plant faster.</p>' +
                '<a class="btn btn-wa" data-wa-direct href="https://wa.me/919666068140?text=Hi%20Ray2Volt%20Solar%2C%20here%20is%20my%20electricity%20bill." target="_blank" rel="noopener">Send the bill on WhatsApp</a></div>';
            document.body.append(sheet);
            setupForm(sheet.querySelector('form'));
            sheet.querySelector('.quote-sheet__close').addEventListener('click', () => sheet.close());
            sheet.addEventListener('click', e => { if (e.target === sheet) sheet.close(); });

            // Phones: keep the sheet above the on-screen keyboard
            const view = window.visualViewport;
            if (view) {
                const lift = () => sheet.style.setProperty('--keyboard', Math.max(0, Math.round(window.innerHeight - view.height - view.offsetTop)) + 'px');
                view.addEventListener('resize', lift);
                view.addEventListener('scroll', lift);
            }
        }

        document.addEventListener('click', function (e) {
            const link = e.target.closest && e.target.closest(quoteLinks);
            if (!link || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
            e.preventDefault();
            e.stopPropagation();
            if (!sheet) buildQuote();
            sheet.querySelector('[name="Source Page"]').value = 'Quick quote - ' + (location.pathname.split('/').pop() || 'index.html');
            const pick = /^residential/.test(location.pathname.split('/').pop()) && sheet.querySelector('[value="Home"]');
            if (pick && !sheet.querySelector(':checked')) pick.checked = true;
            sheet.showModal();
        }, true);
    }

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
                // Lay out the sections in between first, so the jump lands true
                document.documentElement.classList.add('all-laid-out');
                // Stop clear of the fixed bar, or at the gap the section asks for if that is larger
                const bar = header ? header.getBoundingClientRect().bottom + 16 : 0;
                const gap = Math.max(bar, parseFloat(getComputedStyle(target).scrollMarginTop) || 0);
                const targetPosition = target.getBoundingClientRect().top + window.pageYOffset - gap;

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
        let firstWrong = null;

        formElements.forEach(({ element, validate, errorMessage }) => {
            if (element) {
                if (!validate(element.value)) {
                    isValid = false;
                    firstWrong = firstWrong || element;
                    showError(element, errorMessage);
                } else {
                    clearError(element);
                }
            }
        });

        if (!isValid && e) {
            e.preventDefault();
            firstWrong.focus();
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
        const forWhat = Array.from(quoteForm.elements['Property Type'] || []);
        forWhat.forEach(el => el.addEventListener('change', () => clearError(el)));
        quoteForm.addEventListener('submit', function (e) {
            const isValid = validateForm([
                { element: forWhat[0], validate: () => forWhat.some(el => el.checked), errorMessage: 'Please choose business or home' },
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
            error.style.color = 'var(--h-error, #C62828)';
            error.style.fontSize = '0.875rem';
            error.style.marginTop = '0.25rem';
            formGroup.appendChild(error);
        }

        error.textContent = message;
        input.style.borderColor = 'var(--h-error, #C62828)';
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
        status.style.color = type === 'error' ? 'var(--h-error, #C62828)' : 'var(--ig-green-ink, #1F6B49)';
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

    function setupForm(form) {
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
                        setFormStatus(form, 'Thank you, we have your details. We will call you on the number you gave.', 'success');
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
    }
    document.querySelectorAll('form[data-r2v-form]').forEach(setupForm);

    // ──────────────────────────────────────────────────────────
    // Fetch the two interactive illustrations only near their first use.
    // Each script handles all instances, including a direct jump to a later one.
    document.querySelectorAll('template[data-widget]').forEach(template => {
        const load = () => template.replaceWith(template.content.cloneNode(true));
        if (!('IntersectionObserver' in window)) return load();
        const near = new IntersectionObserver(entries => {
            if (!entries.some(entry => entry.isIntersecting)) return;
            near.disconnect();
            load();
        }, { rootMargin: '900px 0px' });
        document.querySelectorAll('[data-' + template.dataset.widget + ']').forEach(el => near.observe(el));
    });

    // 6. Infographics (visual.css): bars grow and lines draw once, when
    //     they scroll into view. Without this class they are simply there.
    // ──────────────────────────────────────────────────────────
    const infographics = document.querySelectorAll('.ig');
    if (infographics.length > 0 && 'IntersectionObserver' in window) {
        const igObserver = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                const el = entry.target;
                if (entry.isIntersecting) {
                    // Already on screen when the page opened: leave it as it is
                    if (el.classList.contains('ig-wait')) el.classList.add('is-in');
                    igObserver.unobserve(el);
                } else {
                    el.classList.add('ig-wait');
                }
            });
        }, { rootMargin: '0px 0px -4% 0px' });
        infographics.forEach(el => igObserver.observe(el));
        // Printing must never catch a chart before it has drawn
        window.addEventListener('beforeprint', () => infographics.forEach(el => el.classList.add('is-in')));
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
        // On a phone it would sit on top of figures while someone reads down the
        // page, so there it waits until they start back up
        const phone = window.matchMedia('(max-width: 860px)');
        let isScrollBtnVisible = false;
        // Avoid forcing layout after the header and form controls were added.
        let lastY = 0;
        let goingUp = false;

        window.addEventListener('scroll', function () {
            const y = window.scrollY;
            if (Math.abs(y - lastY) > 12) {
                goingUp = y < lastY;
                lastY = y;
            }
            const shouldShow = y > 400 && (!phone.matches || goingUp);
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
    const reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const hero = document.querySelector('.hero');
    const heroImage = hero ? hero.querySelector('.hero-image') : null;
    if (heroImage && !reduceMotion) {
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
    if (!reduceMotion && window.matchMedia && window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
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
    // 11. WhatsApp sheet: same look as the quote sheet, built on first use.
    //     Four answers, then WhatsApp opens with the message written.
    //     Links marked data-wa-direct carry their own text and skip it.
    // ──────────────────────────────────────────────────────────
    (function () {
        if (!window.HTMLDialogElement) return;
        const WA_PHONE = '919666068140';
        const tracking = window.ray2voltTracking;
        const WA_CONVERSION_SEND_TO = tracking ? tracking.config.whatsappLeadConversion : '';
        const bills = ['Under ₹2,000', '₹2,000 to ₹5,000', '₹5,000 to ₹10,000', '₹10,000 to ₹50,000', '₹50,000 to ₹2,00,000', 'Over ₹2,00,000'];
        let sheet = null;

        function build() {
            const choice = (value, label) => '<label><input type="radio" name="for" value="' + value + '" required data-error="Please choose where you need solar."><span>' + label + '</span></label>';
            sheet = document.createElement('dialog');
            sheet.className = 'quote-sheet';
            sheet.setAttribute('aria-labelledby', 'was-title');
            sheet.innerHTML =
                '<div class="quote-sheet__head"><h2 id="was-title" tabindex="-1" autofocus>Chat on WhatsApp</h2>' +
                '<button type="button" class="quote-sheet__close" aria-label="Close"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div>' +
                '<form class="form-stack" novalidate>' +
                '<fieldset class="form-group pick"><legend>Solar for *</legend><div class="pick__row">' +
                choice('Business or institution', 'Business') + choice('Factory or industrial unit', 'Factory') + choice('Home', 'Home') + '</div></fieldset>' +
                '<div class="form-group"><label for="was-bill">Monthly electricity bill *</label><select id="was-bill" name="bill" class="form-control" required data-error="Please choose your bill range."><option value="">Choose a range</option>' +
                bills.map(b => '<option>' + b + '</option>').join('') + '</select></div>' +
                '<div class="form-group"><label for="was-name">Your name *</label><input type="text" id="was-name" name="name" class="form-control" autocomplete="name" enterkeyhint="next" required data-error="Please enter your name."></div>' +
                '<div class="form-group"><label for="was-town">Town *</label><input type="text" id="was-town" name="town" class="form-control" autocomplete="address-level2" enterkeyhint="go" required data-error="Please enter your town."></div>' +
                '<button type="submit" class="btn btn-wa btn-lg btn-block">Open WhatsApp</button>' +
                '<p class="form-note mb-0">These details go into your WhatsApp message. <a class="text-link" href="/privacy-policy.html">Privacy policy</a></p></form>';
            document.body.append(sheet);

            const form = sheet.querySelector('form');
            const fields = Array.from(form.querySelectorAll('input, select'));
            const isValid = field => field.type === 'radio' ? Boolean(form.querySelector('[name="for"]:checked')) : field.value.trim() !== '';
            fields.forEach(field => field.addEventListener(field.type === 'text' ? 'input' : 'change', function () {
                if (field.getAttribute('aria-invalid') !== 'true' && field.type !== 'radio') return;
                if (isValid(field)) fields.filter(other => other.name === field.name).forEach(other => setFieldError(other, ''));
            }));
            sheet.querySelector('.quote-sheet__close').addEventListener('click', () => sheet.close());
            sheet.addEventListener('click', e => { if (e.target === sheet) sheet.close(); });

            form.addEventListener('submit', function (e) {
                e.preventDefault();
                const invalid = fields.filter(field => {
                    const ok = isValid(field);
                    setFieldError(field, ok ? '' : field.getAttribute('data-error'));
                    return !ok;
                });
                if (invalid.length) { invalid[0].focus(); return; }

                try {
                    if (tracking) {
                        tracking.sendConversion(WA_CONVERSION_SEND_TO, tracking.newId('wa'));
                        tracking.sendEvent('whatsapp_click', { method: 'lead_popup' });
                    }
                } catch (error) {
                    // Never let a tracking failure block the WhatsApp handoff.
                }

                const answer = Object.fromEntries(new FormData(form).entries());
                const message = "Hi Ray2Volt Solar, I'd like a solar proposal.\n\n" +
                    '*Solar for:* ' + answer.for + '\n*Monthly bill:* ' + answer.bill +
                    '\n*Name:* ' + answer.name.trim() + '\n*Town:* ' + answer.town.trim();
                sheet.close();
                form.reset();
                window.open('https://wa.me/' + WA_PHONE + '?text=' + encodeURIComponent(message), '_blank');
            });
        }

        document.addEventListener('click', function (e) {
            const link = e.target.closest && e.target.closest('a[href*="wa.me"]');
            if (!link || link.hasAttribute('data-wa-direct')) return;
            e.preventDefault();
            if (!sheet) build();
            sheet.showModal();
        });
    })();

    // ──────────────────────────────────────────────────────────
    // 12. The next page, ready before it is asked for
    //     Chrome draws a page in the background as soon as a finger or a
    //     pointer settles on its link. Every browser also keeps copies of the
    //     pages people go to most (sw.js), so they open without a wait, even
    //     on a second visit days later. Neither happens in data-saver mode.
    // ──────────────────────────────────────────────────────────
    (function initNextPage() {
        const link = navigator.connection || {};
        if (link.saveData || /2g/.test(link.effectiveType || '')) return;

        // A thank-you page counts an enquiry when it opens, so it never opens early
        const LEAVE = /thank-you|ray2volt-3d/;
        // A quote link that opens here won't need a separate page.
        const skip = '[target="_blank"], [download], [data-no-prefetch]' + (inlineQuote ? ', ' + quoteLinks : '');
        const pages = {
            source: 'document',
            where: {
                and: [
                    { href_matches: '/*' },
                    { not: { href_matches: ['/*thank-you*', '/*ray2volt-3d*', '/*.pdf'] } },
                    { not: { selector_matches: skip } }
                ]
            }
        };
        const prerender = HTMLScriptElement.supports && HTMLScriptElement.supports('speculationrules');
        if (prerender) {
            const rules = document.createElement('script');
            rules.type = 'speculationrules';
            rules.textContent = JSON.stringify({ prerender: [{ ...pages, eagerness: 'moderate' }] });
            document.head.append(rules);
        }

        // The worker runs on the live site only, so a local copy always shows the
        // latest edit. Set localStorage r2vWorker = '1' to try it elsewhere.
        let wanted = location.hostname === 'ray2voltsolar.com';
        try { wanted = wanted || localStorage.getItem('r2vWorker') === '1'; } catch (error) { /* private browsing */ }
        if (!wanted || !('serviceWorker' in navigator)) return;

        const page = a => {
            if (a.matches(skip)) return null;
            const url = new URL(a.href, location.href);
            return url.origin === location.origin && url.pathname !== location.pathname && !LEAVE.test(url.pathname) &&
                /(\/|\.html)$/.test(url.pathname) ? url.pathname : null;
        };
        const keep = (paths, files = []) => navigator.serviceWorker.ready
            .then(worker => worker.active.postMessage({ keep: paths, files }))
            .catch(() => { /* storage or registration unavailable */ });

        let touched = false;
        ['pointerdown', 'keydown', 'scroll'].forEach(type =>
            window.addEventListener(type, () => { touched = true; }, { once: true, passive: true }));

        const begin = () => {
            navigator.serviceWorker.register('/sw.js', { updateViaCache: 'none' }).then(() => {
                const paths = LEAVE.test(location.pathname) ? [] : [location.pathname];
                // Leave a constrained connection free for the page being read.
                if (link.effectiveType !== '3g' && !(link.downlink < 2)) {
                    const links = document.querySelectorAll('.nav-menu > li > a[href], .hero a[href], .home-hero a[href], .page-header a[href]');
                    paths.push(...[...links].map(page).filter(Boolean));
                }
                const parts = performance.getEntriesByType('resource').map(entry => entry.name)
                    .filter(name => name.startsWith(location.origin + '/'));
                keep([...new Set(paths)].slice(0, 12), parts.slice(0, 40));
            }).catch(() => { /* the site works the same without it */ });
        };
        const later = () => {
            if (window.requestIdleCallback) window.requestIdleCallback(begin, { timeout: 4000 });
            else setTimeout(begin, 0);
        };
        // A speculative page must not start another round of prefetches.
        if (document.prerendering) document.addEventListener('prerenderingchange', later, { once: true });
        else if (document.readyState === 'complete') later();
        else window.addEventListener('load', later, { once: true });

        const anticipate = event => {
            const a = event.target.closest && event.target.closest('a[href]');
            const path = a && page(a);
            if (path) keep([path]);
        };
        document.addEventListener('touchstart', anticipate, { passive: true });
        document.addEventListener('focusin', anticipate);
        // On browsers without native prerender, wait for the pointer to settle.
        if (!prerender) {
            let timer;
            document.addEventListener('pointerover', event => {
                if (event.pointerType !== 'mouse') return;
                const a = event.target.closest('a[href]');
                if (!a) return;
                clearTimeout(timer);
                timer = setTimeout(() => { if (a.matches(':hover')) anticipate(event); }, 90);
            });
        }

        // The page on screen came from the visitor's own copy and a newer one has
        // just arrived: show it, unless they have already begun to read or type
        navigator.serviceWorker.addEventListener('message', event => {
            if (event.data.updated === location.pathname && !touched && window.scrollY < 5 && performance.now() < 5000 && !window.google_tag_manager) location.reload();
        });
    })();

});


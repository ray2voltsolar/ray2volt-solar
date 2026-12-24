// The privacy policy covers everything the site asks for, saves and sends:
// node --test tests/privacy.test.cjs
//
// When a test here fails, the site has changed and privacy-policy.html has not:
//   1. Say it in the policy, in plain words.
//   2. Add it to the lists below, with words the policy now uses for it.
//   3. Change "Last updated" on the page, <lastmod> in sitemap.xml and REVIEWED below.
//
// It cannot see three things, so look at them by hand whenever the policy is reviewed:
//   - tags added or switched on inside Google Tag Manager, Google Ads or Google Analytics;
//   - the two separate sites, 3d.ray2voltsolar.com and solarsavingscalculator.ray2voltsolar.com;
//   - what the team collects away from the website, and who it is passed to.
const test = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { source } = require('../_build/page.cjs');

const root = path.join(__dirname, '..');
const read = file => fs.readFileSync(path.join(root, file), 'utf8');
const pages = ['', 'blog/', 'te/', 'share/'].flatMap(folder => fs.readdirSync(path.join(root, folder))
    .filter(name => name.endsWith('.html') && !name.startsWith('_')).map(name => folder + name));
const scripts = fs.readdirSync(root).filter(name => name.endsWith('.js'));
// What people edit: pages without the built CSS, and the scripts themselves
const code = new Map([...pages.map(name => [name, source(read(name))]), ...scripts.map(name => [name, read(name)])]);
const styles = new Map(fs.readdirSync(root).filter(name => name.endsWith('.css')).map(name => [name, read(name)]));

const main = source(read('privacy-policy.html')).match(/<main[\s\S]*<\/main>/)[0];
const policy = main.replace(/<[^>]+>/g, ' ').replace(/&#8217;/g, '’').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();

// The date and fingerprint of the text last checked against the site and the law
const REVIEWED = { date: '24 December 2026', text: '0ef83747ee76' };

// Field on a form -> words in the policy that cover it
const FIELDS = {
    'Name': 'Name and phone number', 'Phone Number': 'Name and phone number', 'Email': 'your email',
    'Solar For': 'what you need solar for', 'Property Type': 'what you need solar for', 'Interested In': 'what you need solar for',
    'Building Type': 'type of building', 'Roof Area (sq ft)': 'roof area', 'Location': 'town', 'Town': 'town', 'Company': 'company',
    'Monthly Bill': 'monthly bill range', 'Monthly Electricity Bill': 'monthly bill range', 'Message': 'a message',
    // Business solar estimate
    'Business Name': 'Business name and type', 'Business Type': 'Business name and type', 'Contact Name': 'Your name, role and mobile number',
    'Business Role': 'Your name, role and mobile number', 'Mobile Number': 'Your name, role and mobile number', 'District': 'District, town and PIN code',
    'Town or Locality': 'District, town and PIN code', 'PIN Code': 'District, town and PIN code', 'Monthly Bill Band': 'Bill range',
    'Daytime Electricity Use': 'daytime power use', 'Roof Type': 'roof details', 'Roof Availability': 'roof details', 'Available Roof Space': 'roof details',
    'Requirement[]': 'what you need, when', 'Readiness Timeline': 'what you need, when', 'Funding Direction': 'how you plan to pay',
    // Bill, quote check, power audit, service, tenders
    'Sending Bill By': 'How you will send the bill or quote', 'Sending Quote By': 'How you will send the bill or quote', 'Quote For': 'what the quote is for',
    'System Size Quoted': 'the size you were quoted', 'Preferred Date': 'the date and branch you prefer', 'Nearest Branch': 'the date and branch you prefer',
    'Issue Type': 'The problem', 'System Size': 'your system size', 'RayCare Plan': 'your RayCare plan',
    'Organisation': 'Your organisation or business and its type', 'Organisation Type': 'Your organisation or business and its type',
    'Tender Reference': 'the tender reference and what it needs', 'Tender Requirements': 'the tender reference and what it needs',
    // Careers
    'Full name': 'The careers form asks for your name', 'Mobile number': 'mobile number, town, qualification', 'Is this number available on WhatsApp?': 'not on WhatsApp',
    'Alternate WhatsApp number': 'asks for one that is', 'Email address': 'date of birth, email and earlier responsibilities', 'Date of birth': 'date of birth',
    'Current town and locality': 'town, qualification', 'Highest educational qualification': 'qualification', 'Languages you can comfortably speak': 'languages',
    'Current employment status': 'work status and experience', 'Total work experience': 'work status and experience',
    'Experience in sales, customer calling or customer service': 'work status and experience', 'Previous work responsibilities': 'earlier responsibilities',
    'Preferred role': 'the role and place you prefer', 'Preferred work location': 'the role and place you prefer', 'When can you start?': 'when you can start',
    'Recruitment contact consent': 'when you agreed to be contacted',
    // Sent with a form without being typed
    'Source Page': 'the page you were on', 'Landing Page URL': 'the first page you opened',
    'gclid': 'the click reference from Google or Facebook', 'gbraid': 'the click reference from Google or Facebook', 'wbraid': 'the click reference from Google or Facebook',
    'utm_source': 'the campaign name', 'utm_medium': 'the campaign name', 'utm_campaign': 'the campaign name', 'utm_term': 'the campaign name', 'utm_content': 'the campaign name',
    // The RayCare price estimate, carried to the request form in the page address
    'capacity': 'your plant size goes with you in the page address',
    // The WhatsApp sheet
    'for': 'go to WhatsApp as a ready-written message', 'bill': 'go to WhatsApp as a ready-written message', 'name': 'go to WhatsApp as a ready-written message', 'town': 'go to WhatsApp as a ready-written message'
};
// The keys that run a form, and the factory/home picture switch, which is not sent
const NOT_PERSONAL = new Set(['access_key', 'subject', 'from_name', 'redirect', 'botcheck', 'hero-view']);

// Saved in the browser -> words in the policy that cover it
const SAVED = {
    'r2v-theme': 'Light or dark theme', 'r2v-read': 'quick or full reading view', 'r2vFiredLeadIds': 'Random numbers for enquiries',
    'r2vLeadToken': 'Random numbers for enquiries', 'r2vCampaignParams': 'campaign name and ad click reference', 'r2vLandingPage': 'First page opened',
    'ciLeadReadiness': 'A few answers from the business estimate', 'ciLeadRequirements': 'A few answers from the business estimate',
    'ciLeadTransactionId': 'Random numbers for enquiries', 'ciLeadSubmissionPending': 'A few answers from the business estimate',
    'r2v-pages-1': 'Copies of pages', 'r2v-files-1': 'Copies of pages', 'r2v-pictures-1': 'Copies of pages, pictures'
};
const TEST_ONLY = new Set(['r2vDryRun', 'r2vWorker']);

// Other companies a page loads from or sends to -> their name in the policy
const SERVICES = { 'www.googletagmanager.com': 'Google Tag Manager', 'api.web3forms.com': 'Web3Forms' };

function covered(list, name, where) {
    assert.ok(Object.hasOwn(list, name), `${where} has "${name}", which the privacy policy does not cover yet`);
    assert.ok(policy.includes(list[name]), `the policy no longer says "${list[name]}", which covers "${name}" (${where})`);
}

const FORM = /<form\b([^>]*)>([\s\S]*?)<\/form>/g;
const FIELD = /<(?:input|select|textarea)\b[^>]*>/g;
const formsIn = text => [...text.matchAll(FORM)].map(([, tag, body]) => ({ tag, body }));
const isCalculator = form => /data-calc=/.test(form.tag); // Calculators send nothing
const sends = form => /web3forms|data-r2v-form/.test(form.tag);

test('every detail a form asks for or sends is in the policy', () => {
    let forms = 0;
    for (const [file, text] of code) {
        for (const form of formsIn(text)) {
            if (isCalculator(form)) continue;
            forms++;
            for (const [field] of form.body.matchAll(FIELD)) {
                assert.match(field, /\bname=/, `${file}: a form field without a name: ${field.slice(0, 120)}`);
            }
        }
        // Named fields anywhere, since one outside its <form> can still be sent with it
        const rest = text.replace(FORM, (whole, tag, body) => isCalculator({ tag }) ? '' : whole);
        for (const [field] of rest.matchAll(FIELD)) {
            const [, , name] = field.match(/\bname=(["'])(.*?)\1/) || [];
            if (name && !name.includes('${') && !NOT_PERSONAL.has(name)) covered(FIELDS, name, file);
        }
        assert.doesNotMatch(text, /type\s*=\s*["']?file\b/, `${file} takes files; the policy says no form does`);
    }
    assert.ok(forms >= 16, `only ${forms} forms found`);
});

test('what scripts add to a form is in the policy', () => {
    const added = new Set();
    for (const file of ['script.js', 'careers.js']) {
        const text = code.get(file);
        for (const [, name] of text.matchAll(/payload(?:\.|\[["'])([\w ]+?)(?:["']\])?\s*=(?!=)/g)) added.add(name);
        for (const [, name] of text.matchAll(/payload\[(\w+(?:\[0\]\.name)?)\]\s*=(?!=)/g)) assert.match(name, /^(key|boxes\[0\]\.name)$/, `${file} adds a value this test cannot name: ${name}`);
        const [, tags] = text.match(/\[([^\]]*'utm_source'[^\]]*)\]/); // The list of ad and campaign tags
        for (const [, name] of tags.matchAll(/["'](\w+)["']/g)) added.add(name);
        assert.doesNotMatch(text, /Object\.assign\(\s*payload|formData\.(?:append|set)\(|addEventListener\(\s*["']formdata/, `${file} adds to a form in a way this test cannot read`);
    }
    const LIST = { ...FIELDS, 'Page URL': 'the page you were on', 'form_id': 'the page you were on', 'Consent recorded at': 'records when you agreed', 'fbclid': 'the click reference from Google or Facebook' };
    for (const name of added) if (!NOT_PERSONAL.has(name)) covered(LIST, name, 'a script');
    assert.ok(added.has('Page URL') && added.has('gclid') && added.has('Consent recorded at'));
});

test('everything saved in the browser is in the policy, and our code sets no cookies', () => {
    const found = new Set();
    for (const [file, text] of code) {
        assert.doesNotMatch(text, /document\.cookie|cookieStore|indexedDB/, `${file}; the policy says our own code sets no cookies`);
        for (const [, name] of text.matchAll(/(?:local|session)Storage\.setItem\(\s*'([^']+)'/g)) found.add(name);
        for (const [, name] of text.matchAll(/\b[A-Z]+_KEY\s*=\s*'([^']+)'/g)) found.add(name);
        for (const [, name] of text.matchAll(/'(r2v-\w+-\d+)'/g)) found.add(name);
        // Read by the page, or through script.js's own helper: every name must be a quoted one or a *_KEY
        for (const [, arg] of text.matchAll(/\bwriteStore\(\s*([^,]+),/g)) assert.match(arg, /_KEY$|^key$/, `${file} saves under a name this test cannot read: ${arg}`);
        assert.doesNotMatch(text, /(?:local|session)Storage(?:\[|\.(?!getItem|setItem|removeItem)\w)|=\s*(?:window\.)?(?:local|session)Storage\b(?!\.)/, `${file} uses browser storage in a way this test cannot read`);
        if (file !== 'sw.js') assert.doesNotMatch(text, /\bcaches\./, `${file}; only sw.js keeps copies`);
        for (const [, arg] of text.matchAll(/(?:local|session)Storage\.setItem\(\s*([^',\s]+)/g)) assert.match(arg, /_KEY$|^key$/, `${file} saves under a name this test cannot read: ${arg}`);
    }
    for (const name of found) if (!TEST_ONLY.has(name)) covered(SAVED, name, 'the site');
    for (const name of Object.keys(SAVED)) assert.ok(found.has(name), `the site no longer saves ${name}: take it out of the policy and this list`);
});

test('pages load from, and send to, only the companies the policy names', () => {
    for (const [file, text] of code) {
        const hosts = [
            ...[...text.matchAll(/<(?:script|img|iframe|source|video|audio|embed|object)\b[^>]*\b(?:src|data|srcset)="https?:\/\/([^/"]+)/g)],
            ...[...text.matchAll(/<link\b[^>]*rel="(?:stylesheet|preload|modulepreload|preconnect)"[^>]*href="https?:\/\/([^/"]+)/g)],
            ...[...text.matchAll(/\b(?:fetch|sendBeacon|importScripts|open)\(\s*(?:'(?:GET|POST)',\s*)?'https?:\/\/([^/']+)/g)],
            ...[...text.matchAll(/\baction="https?:\/\/([^/"]+)/g)],
            ...[...text.matchAll(/\.src\s*=\s*'https?:\/\/([^/']+)/g)],
            ...[...text.matchAll(/url\(["']?https?:\/\/([^/"')]+)/g)]
        ].map(match => match[1]).filter(host => host !== 'ray2voltsolar.com');
        for (const host of hosts) if (host !== 'wa.me') covered(SERVICES, host, file);
        // In a script, any other address at all: wa.me opens a chat, w3.org is the name of the SVG format
        if (file.endsWith('.js')) for (const [, host] of text.matchAll(/["'`(](?:https?|wss?)?:?\/\/([\w.-]+\.[a-z]{2,})/g)) {
            if (!['wa.me', 'www.w3.org', 'ray2voltsolar.com'].includes(host)) covered(SERVICES, host, file);
        }
        assert.doesNotMatch(text, /<(?:script|img|iframe|video|audio|embed|object)\b[^>]*\b(?:src|data)=(?:'|"\/\/|[^"'\s>])/, `${file}: write src="…" in full, so this test can read it`);
    }
    for (const [file, text] of styles) assert.doesNotMatch(text, /(?:url\(\s*["']?|@import\s*["'])(?:https?:)?\/\//, `${file} loads something from another company`);
    for (const word of ['Google Analytics', 'Google Ads', 'GitHub', 'WhatsApp', '3d.ray2voltsolar.com', 'solarsavingscalculator.ray2voltsolar.com']) assert.ok(policy.includes(word), word);
    // The tag can pass scrambled contact details to Google: the policy says so, with Google's own page
    assert.match(policy, /scrambled code \(a SHA-256 hash\)/);
    assert.match(main, /policies\.google\.com\/technologies\/partner-sites/);
});

test('every form that sends details links to the policy and promises no more than it does', () => {
    for (const [file, text] of code) {
        for (const form of formsIn(text).filter(sends)) assert.match(form.body, /privacy-policy\.html/, `${file}: a form without a link to the policy`);
        if (file !== 'privacy-policy.html') assert.doesNotMatch(text, /details only to/, `${file}: ad measurement also uses these details`);
    }
});

test('the policy has the parts Indian law asks for, and no unfinished ones', () => {
    for (const part of ['What our forms ask for', 'How we use your details', 'Who receives your details', 'How long we keep your details', 'How we protect your details', 'What you can ask us to do', 'within one month', 'Under 18s', 'Ray2Volt Solar Private Limited', 'sales@ray2voltsolar.com']) {
        assert.ok(policy.includes(part), part);
    }
    assert.doesNotMatch(policy, /to confirm|\[|\bTBC\b|TODO|lorem/i);
    const ids = new Set([...main.matchAll(/\bid="([^"]+)"/g)].map(match => match[1]));
    for (const [, id] of main.matchAll(/href="#([^"]+)"/g)) assert.ok(ids.has(id), `#${id}`);
});

test('a change to the text comes with a new date', () => {
    const dated = policy.replace(/Last updated: \d+ \w+ \d{4}/, '');
    const text = crypto.createHash('sha256').update(dated).digest('hex').slice(0, 12);
    const [, date] = policy.match(/Last updated: (\d+ \w+ \d{4})/);
    assert.deepEqual({ date, text }, REVIEWED, 'the policy text or date changed: put today\'s date on the page and in sitemap.xml, then copy both values into REVIEWED');
    const lastmod = read('sitemap.xml').match(/privacy-policy\.html<\/loc>\s*<lastmod>([^<]+)/)[1];
    assert.equal(lastmod, new Date(date + ' UTC').toISOString().slice(0, 10), 'sitemap.xml');
});

test('the policy is reviewed when the law changes on 13 May 2027', () => {
    // From that day the 2011 rules fall away and the Digital Personal Data Protection Act's duties apply:
    // forms need their own short notice, and a permission must be as easy to take back as to give.
    if (Date.now() < Date.UTC(2027, 4, 13)) return;
    assert.ok(new Date(REVIEWED.date + ' UTC') >= Date.UTC(2027, 3, 1), 'review privacy-policy.html against the Digital Personal Data Protection Act, 2023');
});

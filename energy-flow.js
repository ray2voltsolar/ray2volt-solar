/* ==========================================================================
   Ray2Volt Solar - Energy flow scenes
   A 3D model of a home or a business that shows where solar power goes in sun,
   cloud, evening, night and a power cut, through the inverter, the net meter,
   the grid and the battery. The model itself is flow3d.js.

   <div class="energy-flow" data-energy-flow data-segment="home"
        data-system="ongrid" data-choices="segment system"></div>

   data-segment  home | business      the scene shown first
   data-system   ongrid | hybrid      the system shown first
   data-choices  the switches to show: "segment", "system", both or neither
   data-scenario noon | cloudy | evening | night | holiday | outage
                 the condition shown first (optional)
   Styles are in solar-visuals.css, the model's source is in
   _infographics/flow3d/. Every figure is illustrative.
   ========================================================================== */
(function () {
    'use strict';

    const roots = document.querySelectorAll('[data-energy-flow]');
    if (!roots.length) return;

    const AUTOPLAY_MS = 7000;
    const reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let uid = 0;

    // ──────────────────────────────────────────────────────────
    // 1. Scenarios
    //    Power is in kW. grid > 0 exports and grid < 0 imports;
    //    battery > 0 charges and battery < 0 discharges. Each one balances:
    //    solar + diesel = load + battery + grid.
    // ──────────────────────────────────────────────────────────
    const SCENARIOS = {
        home: {
            ongrid: [
                {
                    id: 'noon', chip: 'Sunny noon', clock: '12:30 pm', sky: 'noon',
                    solar: 2.8, load: 0.8, grid: 2.0, lights: 'day',
                    title: 'The sun runs your home and the surplus is exported',
                    text: 'Your home uses solar first. The 2 kW it does not need flows out through the net meter, which records it as export units for your bill.'
                },
                {
                    id: 'cloudy', chip: 'Cloudy', clock: '11:00 am', sky: 'cloudy',
                    solar: 0.9, load: 1.4, grid: -0.5, lights: 'day',
                    title: 'Clouds cut the output and the grid tops it up',
                    text: 'Thick cloud can bring output down to about a third of a clear day. Every solar unit is still used at home, and the grid supplies the rest with no switching.'
                },
                {
                    id: 'evening', chip: 'Evening', clock: '6:15 pm', sky: 'evening',
                    solar: 0.3, load: 1.9, grid: -1.6, lights: 'on',
                    title: 'As the sun sets, the grid takes over',
                    text: 'Output fades just as the lights, fans and TV come on. The grid supplies the difference, and the units you exported at noon are set off against it.'
                },
                {
                    id: 'night', chip: 'Night', clock: '10:00 pm', sky: 'night',
                    solar: 0, load: 1.2, grid: -1.2, lights: 'on',
                    title: 'At night the grid runs the home',
                    text: 'The inverter sleeps after dark. Units you import now are netted against the units you exported in the day, so you pay for the difference.'
                },
                {
                    id: 'outage', chip: 'Power cut', clock: '1:00 pm', sky: 'noon', gridDown: true,
                    solar: 0, load: 0, grid: 0, lights: 'off', inverterOff: true,
                    title: 'In a power cut, an on-grid system switches off',
                    text: 'Even in bright sun, the inverter disconnects within milliseconds when the grid fails, to protect line workers. It restarts by itself when the supply returns.'
                }
            ],
            hybrid: [
                {
                    id: 'noon', chip: 'Sunny noon', clock: '12:30 pm', sky: 'noon',
                    solar: 2.8, load: 0.8, battery: 1.2, grid: 0.8, soc: 64, lights: 'day',
                    title: 'Solar runs the home, charges the battery, then exports',
                    text: 'Spare power charges the battery first. Only what is left after that goes out through the net meter.'
                },
                {
                    id: 'cloudy', chip: 'Cloudy', clock: '11:00 am', sky: 'cloudy',
                    solar: 0.9, load: 1.4, battery: -0.5, grid: 0, soc: 56, lights: 'day',
                    title: 'The battery covers what the clouds take away',
                    text: 'With output down, the battery can make up the shortfall, so the home draws little from the grid. How much it gives depends on how the system is set to run.'
                },
                {
                    id: 'evening', chip: 'Evening', clock: '6:15 pm', sky: 'evening',
                    solar: 0.3, load: 1.9, battery: -1.6, grid: 0, soc: 78, lights: 'on',
                    title: 'After sunset, the battery takes over',
                    text: 'The energy stored at noon now runs the evening load, so you draw less from the grid when everyone is at home.'
                },
                {
                    id: 'night', chip: 'Night', clock: '10:00 pm', sky: 'night',
                    solar: 0, load: 1.2, battery: 0, grid: -1.2, soc: 30, lights: 'on',
                    title: 'Overnight, the battery keeps a reserve for power cuts',
                    text: 'Once the battery reaches its reserve level, it stops discharging and holds that charge for an outage. The grid runs the home until morning.'
                },
                {
                    id: 'outage', chip: 'Power cut', clock: '1:00 pm', sky: 'noon', gridDown: true,
                    solar: 2.6, load: 0.9, battery: 1.7, grid: 0, soc: 58, lights: 'essential',
                    title: 'In a power cut, your essential loads keep running',
                    text: 'A changeover switch separates the home from the grid in milliseconds. Solar and the battery run the backup circuits for lights, fans, the fridge and Wi-Fi, while the AC waits for the grid.'
                }
            ]
        },
        business: {
            ongrid: [
                {
                    id: 'noon', chip: 'Working day', clock: '12:30 pm', sky: 'noon',
                    solar: 84, load: 70, grid: 14, lights: 'day',
                    title: 'On a working day, most solar is used on site',
                    text: 'Machines run while the sun is up, so most of the units the panels make replace units bought at the full tariff. A small surplus is exported.'
                },
                {
                    id: 'cloudy', chip: 'Cloudy', clock: '11:00 am', sky: 'cloudy',
                    solar: 30, load: 70, grid: -40, lights: 'day',
                    title: 'On a cloudy day, the grid carries more of the load',
                    text: 'Output drops with the light, and the grid makes up the balance. Each solar unit still cuts the energy charge on your bill.'
                },
                {
                    id: 'holiday', chip: 'Sunday', clock: '12:30 pm', sky: 'noon',
                    solar: 84, load: 12, grid: 72, lights: 'idle',
                    title: 'On a Sunday, most of the output is exported',
                    text: 'With most machines off, the spare output goes to the grid and is credited on your bill, usually at less than you pay for a unit. Solar is worth most when it is used on site.'
                },
                {
                    id: 'evening', chip: 'Evening peak', clock: '7:00 pm', sky: 'evening',
                    solar: 0, load: 60, grid: -60, lights: 'on',
                    title: 'In the evening peak, every unit comes from the grid',
                    text: 'From 6 to 10 pm, time-of-day billing charges more for each unit. Panels cannot help after sunset. A battery can.'
                },
                {
                    id: 'outage', chip: 'Power cut', clock: '2:00 pm', sky: 'noon', gridDown: true,
                    solar: 0, diesel: 40, load: 40, grid: 0, lights: 'essential', inverterOff: true,
                    title: 'In a power cut, the solar plant stops and the generator starts',
                    text: 'An on-grid solar plant switches off for the safety of line workers, so the diesel generator carries your critical loads. A solar and generator controller can let the panels share that load.'
                }
            ],
            hybrid: [
                {
                    id: 'noon', chip: 'Working day', clock: '12:30 pm', sky: 'noon',
                    solar: 84, load: 70, battery: 14, grid: 0, soc: 60, lights: 'day',
                    title: 'Solar runs the factory and tops up the battery',
                    text: 'The machines use most of the output. What they do not need charges the battery for the evening, instead of being exported.'
                },
                {
                    id: 'cloudy', chip: 'Cloudy', clock: '11:00 am', sky: 'cloudy',
                    solar: 30, load: 70, battery: 0, grid: -40, soc: 82, lights: 'day',
                    title: 'The battery holds its charge for the evening peak',
                    text: 'The grid covers the cloudy-day shortfall at the normal rate. The stored energy is kept for the hours when units cost more.'
                },
                {
                    id: 'holiday', chip: 'Sunday', clock: '12:30 pm', sky: 'noon',
                    solar: 84, load: 12, battery: 40, grid: 32, soc: 72, lights: 'idle',
                    title: 'On a Sunday, the battery takes the spare output first',
                    text: 'With most machines off, the battery charges as fast as it can and only the rest is exported, so less of the output is credited at the lower export value.'
                },
                {
                    id: 'evening', chip: 'Evening peak', clock: '7:00 pm', sky: 'evening',
                    solar: 0, load: 60, battery: -45, grid: -15, soc: 52, lights: 'on',
                    title: 'The battery shaves the evening peak',
                    text: 'From 6 to 10 pm, time-of-day billing charges more for each unit. The battery supplies most of the load, so far fewer units are bought at the peak rate.'
                },
                {
                    id: 'outage', chip: 'Power cut', clock: '2:00 pm', sky: 'noon', gridDown: true,
                    solar: 70, diesel: 0, load: 40, battery: 30, grid: 0, soc: 66, lights: 'essential',
                    title: 'In a power cut, solar and the battery carry critical loads',
                    text: 'The hybrid inverter separates the site from the grid and keeps the panels working. Critical loads stay on and the generator can stay off through shorter outages.'
                }
            ]
        }
    };

    const LABELS = {
        home: { load: 'Home', size: '3 kW' },
        business: { load: 'Factory', size: '100 kW' }
    };

    // ──────────────────────────────────────────────────────────
    // 2. The 3D model, fetched when the widget is about to be seen.
    //    Without WebGL the widget keeps its controls and readings.
    // ──────────────────────────────────────────────────────────
    const TAGS = ['solar', 'inverter', 'board', 'battery', 'meter', 'load', 'grid', 'diesel'];
    const SCENE_SRC = new URL('flow3d.js', document.currentScript ? document.currentScript.src : location.href).href;
    let loading = null;

    function loadScene() {
        if (!loading) {
            loading = new Promise((done, fail) => {
                const script = document.createElement('script');
                script.src = SCENE_SRC;
                script.onload = () => done(window.R2VFlow3D);
                script.onerror = fail;
                document.head.appendChild(script);
            });
        }
        return loading;
    }

    const round = n => Math.round(n * 100) / 100;

    // ──────────────────────────────────────────────────────────
    // 3. Small inline icons for the controls
    // ──────────────────────────────────────────────────────────
    const ICONS = {
        noon: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
        cloudy: '<path d="M17.5 19H9a7 7 0 1 1 6.7-9h1.8a4.5 4.5 0 1 1 0 9Z"/>',
        evening: '<path d="M12 10V2M4.9 10.9l1.4 1.4M2 18h2M20 18h2M19.1 10.9l-1.4 1.4M22 22H2M16 6l-4 4-4-4M16 18a4 4 0 0 0-8 0"/>',
        night: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
        holiday: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18M9 16l2 2 4-4"/>',
        outage: '<path d="M10.5 4.9 13.1 2.2a.5.5 0 0 1 .9.5l-1.4 4.3M15.7 10H20a1 1 0 0 1 .8 1.6l-1.7 1.8M16.3 16.3l-5.1 5.1a.5.5 0 0 1-.9-.5l1.9-6A1 1 0 0 0 11.3 13.5H4a1 1 0 0 1-.8-1.6l4.5-4.7M2 2l20 20"/>',
        play: '<path d="M7 4.5v15l12-7.5Z"/>',
        pause: '<path d="M8 5v14M16 5v14"/>'
    };

    const icon = name => `<svg class="ef-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">${ICONS[name] || ''}</svg>`;

    // ──────────────────────────────────────────────────────────
    // 4. One widget per [data-energy-flow] element
    // ──────────────────────────────────────────────────────────
    const fmtPower = (kw, segment) => {
        const v = Math.abs(kw);
        if (segment === 'home') return (v === 0 ? '0' : v.toFixed(1)) + ' kW';
        return Math.round(v) + ' kW';
    };

    function EnergyFlow(root) {
        this.root = root;
        this.segment = root.getAttribute('data-segment') === 'business' ? 'business' : 'home';
        this.system = root.getAttribute('data-system') === 'hybrid' ? 'hybrid' : 'ongrid';
        const choices = (root.getAttribute('data-choices') || '').split(/\s+/);
        this.choices = { segment: choices.indexOf('segment') !== -1, system: choices.indexOf('system') !== -1 };
        this.index = 0;
        // The tour steps through the scenarios; paused also freezes the
        // moving lines, so the button stops all motion
        this.playing = !reduceMotion;
        this.paused = false;
        this.visible = false;
        this.timer = null;
        this.build();
        this.render();
        this.observe();
    }

    EnergyFlow.prototype.build = function () {
        const root = this.root;
        root.textContent = '';
        root.classList.add('is-ready');
        const id = 'ef-' + (++uid);
        const switches = [];
        if (this.choices.segment) {
            switches.push(`<div class="ef-switch" role="group" aria-label="Building">
                <button type="button" data-segment-choice="business">Business</button>
                <button type="button" data-segment-choice="home">Home</button>
            </div>`);
        }
        if (this.choices.system) {
            switches.push(`<div class="ef-switch" role="group" aria-label="System type">
                <button type="button" data-system-choice="ongrid">On-grid</button>
                <button type="button" data-system-choice="hybrid">Hybrid<span class="ef-switch__more"> with battery</span></button>
            </div>`);
        }
        root.innerHTML = `
            ${switches.length ? `<div class="ef-bar">${switches.join('')}</div>` : ''}
            <div class="ef-body">
                <div class="ef-stage">
                    <div class="ef-view" aria-hidden="true">
                        <div class="ef-canvas"></div>
                        <div class="ef-tags"></div>
                    </div>
                    <div class="ef-scenes" role="group" aria-label="Conditions">
                        <div class="ef-chips"></div>
                        <button type="button" class="ef-play" aria-label="Pause animation">${icon('pause')}</button>
                    </div>
                </div>
                <div class="ef-panel" id="${id}-panel">
                    <p class="ef-panel__label"></p>
                    <h3 class="ef-panel__title" aria-live="${this.playing ? 'off' : 'polite'}"></h3>
                    <p class="ef-panel__text"></p>
                    <ul class="ef-stats"></ul>
                    <p class="ef-panel__note">Illustrative figures for a typical <span class="ef-size"></span> system. Your site audit sets the real numbers.</p>
                </div>
            </div>`;
        this.stage = root.querySelector('.ef-stage');
        this.canvas = root.querySelector('.ef-canvas');
        this.tags = root.querySelector('.ef-tags');
        this.chips = root.querySelector('.ef-chips');
        this.playBtn = root.querySelector('.ef-play');
        this.panel = root.querySelector('.ef-panel');
        this.title = root.querySelector('.ef-panel__title');

        root.addEventListener('click', event => {
            const seg = event.target.closest('[data-segment-choice]');
            const sys = event.target.closest('[data-system-choice]');
            // Match the chip by class: the root carries data-scenario too
            const chip = event.target.closest('.ef-chip');
            if (seg && seg.getAttribute('data-segment-choice') !== this.segment) {
                this.segment = seg.getAttribute('data-segment-choice');
                this.stop();
                this.render();
            } else if (sys && sys.getAttribute('data-system-choice') !== this.system) {
                this.system = sys.getAttribute('data-system-choice');
                this.stop();
                this.render();
            } else if (chip) {
                this.stop();
                this.show(Number(chip.getAttribute('data-scenario')));
            } else if (event.target.closest('.ef-play')) {
                if (this.paused) this.resume(); else this.pause();
            }
        });
        // Someone moving through the controls by keyboard should not have the
        // scenario change under them
        root.addEventListener('focusin', () => {
            if (this.playing) this.stop();
        });
        this.chips.addEventListener('keydown', event => {
            if (event.key !== 'ArrowRight' && event.key !== 'ArrowLeft') return;
            const list = this.list();
            const next = (this.index + (event.key === 'ArrowRight' ? 1 : list.length - 1)) % list.length;
            this.stop();
            this.show(next);
            this.chips.children[next].focus();
            event.preventDefault();
        });
        // When the chips are too wide for the row they scroll; fade whichever
        // end of the row still has chips out of view
        this.edge = () => {
            const row = this.chips;
            row.classList.toggle('is-clipped', row.scrollLeft + row.clientWidth < row.scrollWidth - 2);
            row.classList.toggle('is-clipped-start', row.scrollLeft > 2);
        };
        this.chips.addEventListener('scroll', this.edge, { passive: true });
        window.addEventListener('resize', this.edge);
        // A chip reached with Tab can sit half under the fade; bring it to the
        // middle. Not on a press: the row would slide away before the click lands.
        this.chips.addEventListener('focusin', event => {
            const chip = event.target.closest('.ef-chip');
            if (chip && chip.matches(':focus-visible')) this.centre(chip, false);
        });
        if (reduceMotion) this.playBtn.hidden = true;
    };

    EnergyFlow.prototype.list = function () {
        return SCENARIOS[this.segment][this.system];
    };

    // Lay out the current building and system, then show a scenario
    EnergyFlow.prototype.render = function () {
        const keep = this.current ? this.current.id : this.root.getAttribute('data-scenario');
        this.root.setAttribute('data-scene', this.segment);
        this.root.setAttribute('data-system', this.system);

        this.root.querySelectorAll('[data-segment-choice]').forEach(b => b.setAttribute('aria-pressed', String(b.getAttribute('data-segment-choice') === this.segment)));
        this.root.querySelectorAll('[data-system-choice]').forEach(b => b.setAttribute('aria-pressed', String(b.getAttribute('data-system-choice') === this.system)));
        this.root.querySelector('.ef-size').textContent = LABELS[this.segment].size + (this.system === 'hybrid' ? ' solar and battery' : ' on-grid');

        const list = this.list();
        this.chips.innerHTML = list.map((sc, i) =>
            `<button type="button" class="ef-chip" data-scenario="${i}" aria-pressed="false">${icon(sc.id)}<span>${sc.chip}</span></button>`).join('');
        this.edge();

        this.tags.innerHTML = '';
        this.tagEls = {};
        TAGS.filter(n => (n !== 'battery' || this.system === 'hybrid') && (n !== 'diesel' || this.segment === 'business')).forEach(name => {
            const tag = document.createElement('div');
            tag.className = 'ef-tag ef-tag--' + name;
            tag.innerHTML = '<span class="ef-tag__name"></span><strong class="ef-tag__value"></strong>';
            this.tags.appendChild(tag);
            this.tagEls[name] = tag;
        });

        const statNames = ['solar', 'load'].concat(this.system === 'hybrid' ? ['battery'] : [], ['grid'], this.segment === 'business' ? ['diesel'] : []);
        this.root.querySelector('.ef-stats').innerHTML = statNames.map(name =>
            `<li class="ef-stat ef-stat--${name}" data-stat="${name}">
                <span class="ef-stat__name"></span>
                <span class="ef-stat__bar"><span></span></span>
                <strong class="ef-stat__value"></strong>
                <span class="ef-stat__note"></span>
            </li>`).join('');

        let index = list.findIndex(sc => sc.id === keep);
        if (index < 0) index = 0;
        this.show(index, true);
        if (this.playing) this.schedule();
    };

    EnergyFlow.prototype.show = function (index, instant) {
        const list = this.list();
        const sc = list[index];
        const seg = this.segment;
        const root = this.root;
        this.index = index;
        this.current = sc;
        const peak = Math.max.apply(null, list.map(x => Math.max(x.solar, x.load, Math.abs(x.grid), Math.abs(x.battery || 0), x.diesel || 0)));

        root.classList.toggle('is-instant', !!instant);
        if (this.model) this.model.show(seg, this.system, sc, instant);

        // Where most of the load's power comes from
        const source = sc.solar >= Math.max(-sc.grid, -(sc.battery || 0), sc.diesel || 0) && sc.solar > 0 ? 'solar'
            : (sc.diesel || 0) > 0 ? 'diesel'
                : -(sc.battery || 0) >= -sc.grid ? 'battery' : 'grid';

        // Tags on the scene
        const L = LABELS[seg];
        const setTag = (name, label, value, state) => {
            const tag = this.tagEls[name];
            if (!tag) return;
            tag.querySelector('.ef-tag__name').textContent = label;
            tag.querySelector('.ef-tag__value').textContent = value;
            tag.setAttribute('data-state', state);
        };
        setTag('solar', 'Solar', sc.inverterOff ? 'Off' : fmtPower(sc.solar, seg), sc.solar > 0 ? 'on' : 'off');
        setTag('load', L.load, sc.load > 0 ? fmtPower(sc.load, seg) : 'Off', sc.load > 0 ? 'on' : 'off');
        setTag('inverter', 'Inverter', '', 'on');
        setTag('board', 'Main board', '', 'on');
setTag('meter', 'Net meter', '', 'on');
        setTag('grid', 'Grid', sc.gridDown ? 'Down' : sc.grid > 0 ? 'Export ' + fmtPower(sc.grid, seg) : sc.grid < 0 ? 'Import ' + fmtPower(sc.grid, seg) : 'Idle', sc.gridDown ? 'down' : sc.grid !== 0 ? 'on' : 'off');
        setTag('battery', 'Battery', sc.soc + '%', (sc.battery || 0) !== 0 ? 'on' : 'off');
        setTag('diesel', 'Generator', sc.diesel ? fmtPower(sc.diesel, seg) : 'Off', sc.diesel ? 'on' : 'off');

        if (this.model) this.model.place();

        // The side panel
        const panel = this.panel;
        panel.querySelector('.ef-panel__label').textContent = sc.chip + ' · ' + sc.clock;
        panel.querySelector('.ef-panel__title').textContent = sc.title;
        panel.querySelector('.ef-panel__text').textContent = sc.text;
        const bat = sc.battery || 0;
        const stats = {
            solar: ['Solar', sc.inverterOff ? 'Off' : fmtPower(sc.solar, seg), sc.inverterOff ? 'Inverter stopped for safety' : sc.solar > 0 ? 'Generating' : 'No sunlight', sc.solar],
            load: [L.load + ' uses', fmtPower(sc.load, seg), sc.load === 0 ? 'No supply' : sc.lights === 'essential' ? 'Essential loads only' : 'Mostly from ' + ({ solar: 'solar', battery: 'the battery', grid: 'the grid', diesel: 'the generator' })[source], sc.load],
            battery: ['Battery', fmtPower(bat, seg), (bat > 0 ? 'Charging' : bat < 0 ? 'Supplying' : 'Holding') + ', ' + (sc.soc || 0) + '% full', Math.abs(bat)],
            grid: ['Grid', sc.gridDown ? 'Down' : fmtPower(sc.grid, seg), sc.gridDown ? 'Power cut' : sc.grid > 0 ? 'Exporting, banked as credit' : sc.grid < 0 ? 'Importing' : 'Not used', Math.abs(sc.grid)],
            diesel: ['Generator', sc.diesel ? fmtPower(sc.diesel, seg) : 'Off', sc.diesel ? 'Running on diesel' : 'Standing by', sc.diesel || 0]
        };
        panel.querySelectorAll('[data-stat]').forEach(li => {
            const v = stats[li.getAttribute('data-stat')];
            li.querySelector('.ef-stat__name').textContent = v[0];
            li.querySelector('.ef-stat__value').textContent = v[1];
            li.querySelector('.ef-stat__note').textContent = v[2];
            li.querySelector('.ef-stat__bar span').style.transform = `scaleX(${round(Math.min(1, v[3] / peak))})`;
            li.setAttribute('data-state', v[3] > 0 ? 'on' : 'off');
        });

        this.chips.querySelectorAll('[data-scenario]').forEach((chip, i) => {
            chip.setAttribute('aria-pressed', String(i === index));
            chip.classList.toggle('is-active', i === index);
        });
        // On a narrow screen the chips scroll sideways; keep the active one in view
        if (this.chips.children[index]) this.centre(this.chips.children[index], instant);
        if (instant) {
            // Let the first paint skip the transitions, then turn them back on
            requestAnimationFrame(() => requestAnimationFrame(() => root.classList.remove('is-instant')));
        }
    };

    // Scroll the chip row so a chip sits in the middle, when the row overflows
    EnergyFlow.prototype.centre = function (chip, instant) {
        const row = this.chips;
        if (row.scrollWidth <= row.clientWidth) return;
        const left = chip.offsetLeft - (row.clientWidth - chip.offsetWidth) / 2;
        row.scrollTo({ left: Math.max(0, left), behavior: instant || reduceMotion ? 'auto' : 'smooth' });
    };

    // The tour moves through the scenarios on its own until someone picks one
    EnergyFlow.prototype.schedule = function () {
        clearTimeout(this.timer);
        this.root.classList.remove('is-ticking');
        if (!this.playing || !this.visible) return;
        void this.root.offsetWidth;
        this.root.classList.add('is-ticking');
        this.root.style.setProperty('--ef-tick', AUTOPLAY_MS + 'ms');
        this.timer = setTimeout(() => {
            this.show((this.index + 1) % this.list().length);
            this.schedule();
        }, AUTOPLAY_MS);
    };

    // Picking a scenario or a system ends the tour, while the lines keep
    // moving. From then on a new scenario is read out when it is picked.
    EnergyFlow.prototype.stop = function () {
        this.playing = false;
        clearTimeout(this.timer);
        this.root.classList.remove('is-ticking');
        this.title.setAttribute('aria-live', 'polite');
    };

    // The play button: pause freezes every animation as well as the tour
    EnergyFlow.prototype.pause = function () {
        this.stop();
        this.paused = true;
        this.root.classList.add('is-paused');
        this.move();
        this.playBtn.innerHTML = icon('play');
        this.playBtn.setAttribute('aria-label', 'Play animation');
    };

    // Play starts the motion again and moves the tour on to the next scenario
    EnergyFlow.prototype.resume = function () {
        this.paused = false;
        this.playing = true;
        this.root.classList.remove('is-paused');
        this.move();
        this.playBtn.innerHTML = icon('pause');
        this.playBtn.setAttribute('aria-label', 'Pause animation');
        this.title.setAttribute('aria-live', 'off');
        this.show((this.index + 1) % this.list().length);
        this.schedule();
    };

    // Build the 3D model, hang the tags on it and show the current scenario
    EnergyFlow.prototype.start = function () {
        loadScene().then(create => {
            const model = create(this.canvas);
            if (!model) throw new Error('no WebGL');
            this.model = model;
            TAGS.forEach(name => {
                model.tags[name] = (x, y, w) => {
                    const tag = this.tagEls[name];
                    if (!tag) return;
                    const half = tag.offsetWidth / 2 + 4;
                    // the ones that stand above their part stay inside the picture
                    if (['solar', 'inverter', 'battery', 'grid'].includes(name)) y = Math.max(y, tag.offsetHeight + 4);
                    if (name === 'board' || name === 'inverter') {      // these stand to one side of a cable
                        tag.style.transform = `translate(${round(x)}px, ${round(y)}px) translate(var(--dx), var(--dy))`;
                        return;
                    }
                    tag.style.transform = `translate(${round(Math.min(w - half, Math.max(half, x)))}px, ${round(y)}px) translate(-50%, var(--dy))`;
                };
            });
            model.show(this.segment, this.system, this.current, true);
            model.place();
            this.move();
            this.root.classList.add('has-model');
        }).catch(() => this.root.classList.add('no-model'));
    };

    // The model moves only while it can be seen and is not paused
    EnergyFlow.prototype.move = function () {
        if (this.model) this.model.run(this.visible && !this.paused && !document.hidden);
    };

    // Pause the motion and the tour while the widget is off screen
    EnergyFlow.prototype.observe = function () {
        if (!('IntersectionObserver' in window)) {
            this.visible = true;
            this.start();
            this.schedule();
            return;
        }
        // Fetch the model a little before the widget scrolls into view
        const close = new IntersectionObserver(entries => {
            if (!entries.some(entry => entry.isIntersecting)) return;
            close.disconnect();
            this.start();
        }, { rootMargin: '600px 0px' });
        close.observe(this.root);
        new IntersectionObserver(entries => {
            entries.forEach(entry => {
                this.visible = entry.isIntersecting;
                this.root.classList.toggle('is-offscreen', !entry.isIntersecting);
                this.move();
                if (this.visible) {
                    this.edge();
                    this.schedule();
                } else {
                    clearTimeout(this.timer);
                }
            });
        }, { threshold: 0.25 }).observe(this.root);
        document.addEventListener('visibilitychange', () => {
            this.move();
            if (document.hidden) clearTimeout(this.timer);
            else this.schedule();
        });
    };

    roots.forEach(root => new EnergyFlow(root));
})();

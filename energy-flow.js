/* ==========================================================================
   Ray2Volt Solar - Energy flow scenes
   A home or a business in cutaway that shows where solar power goes in sun,
   cloud, evening, night and a power cut, through the inverter, the net meter,
   the grid and the battery. The whole drawing is SVG made here.

   <div class="energy-flow" data-energy-flow data-segment="home"
        data-system="ongrid" data-choices="segment system"></div>

   data-segment  home | business      the scene shown first
   data-system   ongrid | hybrid      the system shown first
   data-choices  the switches to show: "segment", "system", both or neither
   data-scenario noon | cloudy | evening | night | holiday | outage
                 the condition shown first (optional)
   Styles are in solar-visuals.css. Every figure is illustrative.
   ========================================================================== */
(function () {
    'use strict';

    const roots = document.querySelectorAll('[data-energy-flow]');
    if (!roots.length || !document.createElementNS) return;

    const SVG_NS = 'http://www.w3.org/2000/svg';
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
    // 2. The drawing: a cutaway seen from the front, 400 x 340, with every
    //    part that power passes through drawn large. The lines run between the
    //    building and the equipment, so nothing hides them.
    //    flows  drawn from the hub outwards, except pv, inv and dg
    //    tags   the middle of each name plate; one starts with the part it names
    //    On-grid, the inverter feeds a main board; hybrid, the inverter is the hub.
    // ──────────────────────────────────────────────────────────
    const VIEW = [400, 340];
    const GROUND = 290;

    function layout(segment, hybrid) {
        const home = segment === 'home';
        const load = home
            ? [[230, 190], [215, 190], [215, 203], [42, 203]]
            : [[230, 190], [215, 190], [215, 160], [36, 160]];
        const flows = { load: load, grid: [[274, 190], [386, 190], [386, 80]] };
        const tags = { solar: [120, 24], load: [home ? 114 : 100, 315], grid: [328, 24], meter: [334, 132] };
        if (hybrid) {
            flows.pv = [[196, 78], [252, 78], [252, 162]];
            flows.batt = home ? [[252, 214], [252, 254]] : [[242, 214], [242, 254]];
            if (!home) flows.dg = [[300, 266], [286, 266], [286, 232], [267, 232], [267, 214]];
            tags.inverter = [238, 140];
            tags.battery = [home ? 252 : 236, 315];
        } else {
            flows.pv = [[196, 78], [216, 78], [216, 106], [232, 106]];
            flows.inv = [[252, 128], [252, 176]];
            if (!home) flows.dg = [[300, 266], [252, 266], [252, 206]];
            tags.inverter = [254, 68];
            tags.board = [252, 222];
        }
        if (!home) tags.diesel = [338, 315];
        return { flows: flows, tags: tags, cut: [386, 112] };
    }

    const round = n => Math.round(n * 100) / 100;

    function svgEl(tag, attrs, parent) {
        const node = document.createElementNS(SVG_NS, tag);
        if (attrs) Object.keys(attrs).forEach(key => node.setAttribute(key, attrs[key]));
        if (parent) parent.appendChild(node);
        return node;
    }

    const box = (x, y, w, h, r, cls) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" class="${cls}"/>`;
    const line = (d, cls) => `<path d="${d}" class="${cls}"/>`;

    // Solar panels on a slope facing the viewer: c = top left, top right, bottom right, bottom left
    function panels(c, cols, rows, id) {
        const at = (u, v) => {
            const l = [c[0][0] + (c[3][0] - c[0][0]) * v, c[0][1] + (c[3][1] - c[0][1]) * v];
            const r = [c[1][0] + (c[2][0] - c[1][0]) * v, c[1][1] + (c[2][1] - c[1][1]) * v];
            return [l[0] + (r[0] - l[0]) * u, l[1] + (r[1] - l[1]) * u].map(round);
        };
        const quad = (u0, u1, v0, v1) => 'M' + [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)].join(' L') + ' Z';
        let out = line(quad(0, 1, 0, 1), 'efa-frame');
        const gu = 0.05 / cols, gv = 0.07 / rows;
        for (let i = 0; i < cols; i++) {
            for (let j = 0; j < rows; j++) {
                const u = i / cols, v = j / rows, du = 1 / cols, dv = 1 / rows;
                out += line(quad(u + gu, u + du - gu, v + gv, v + dv - gv), 'efa-module');
                if (cols > 4) continue;
                let cells = '';
                for (let k = 1; k < 5; k++) cells += `M${at(u + du * k / 5, v + gv)} L${at(u + du * k / 5, v + dv - gv)}`;
                for (let k = 1; k < 4; k++) cells += `M${at(u + gu, v + dv * k / 4)} L${at(u + du - gu, v + dv * k / 4)}`;
                out += line(cells, 'efa-cells');
            }
        }
        return `<g class="efa-array">${out}<clipPath id="${id}"><path d="${quad(0, 1, 0, 1)}"/></clipPath>` +
            `<g clip-path="url(#${id})"><path class="efa-sheen" d="M-60,40 h26 l-30,100 h-26 Z"/></g></g>`;
    }

    const skyArt = (home) => `
        <rect width="400" height="340" class="efa-sky"/>
        <g class="efa-stars"><circle cx="70" cy="22" r="1"/><circle cx="196" cy="40" r="1.2"/><circle cx="232" cy="18" r="1"/><circle cx="262" cy="56" r="1"/><circle cx="14" cy="70" r="1"/><circle cx="346" cy="62" r="1.1"/></g>
        ${home ? `<g class="efa-rays">${line('M44,40 L70,58 M40,48 L58,70 M34,53 L46,80', 'efa-ray')}</g>` : ''}
        <g class="efa-sun"><circle r="17" class="efa-sun__halo"/><circle r="10.5" class="efa-sun__disc"/></g>
        <path class="efa-moon" d="M32,17 a12,12 0 1 0 9,19 a10,10 0 0 1 -9,-19 Z"/>
        <g class="efa-clouds"><path d="M14,50 a9,9 0 0 1 3,-17 a13,13 0 0 1 25,-2 a10,10 0 0 1 6,19 Z"/><path class="efa-cloud2" d="M212,58 a7,7 0 0 1 2,-13 a10,10 0 0 1 19,-2 a8,8 0 0 1 5,15 Z"/></g>
        ${box(0, GROUND, 400, 50, 0, 'efa-ground')}`;

    const lamp = (x, y, drop, w, cls) => `<g class="efa-lamp ${cls || ''}">` +
        `<path class="efa-glow" d="M${x - w},${y + drop} L${x + w},${y + drop} L${x + w * 3},${y + drop + 44} L${x - w * 3},${y + drop + 44} Z"/>` +
        line(`M${x},${y} V${y + drop - 6}`, 'efa-wire') +
        `<path class="efa-shade" d="M${x - w},${y + drop} L${x - w * 0.45},${y + drop - 7} H${round(x + w * 0.45)} L${x + w},${y + drop} Z"/></g>`;

    function homeArt(id) {
        return `
        ${line('M52,100 V120 M118,100 V120 M184,100 V120', 'efa-leg')}
        ${panels([[62, 50], [176, 50], [202, 106], [36, 106]], 3, 2, id)}
        ${box(22, 124, 186, 166, 2, 'efa-wall')}
        ${box(15, 117, 200, 10, 2, 'efa-slab')}
        ${box(29, 131, 172, 65, 1, 'efa-room')}
        ${box(29, 210, 172, 76, 1, 'efa-room')}
        <g class="efa-window">${box(38, 143, 30, 28, 1.5, 'efa-glass')}${line('M53,143 V171 M38,157 H68', 'efa-bar')}</g>
        ${lamp(178, 131, 14, 8, 'is-extra')}
        <g class="efa-fan">${line('M100,131 V141', 'efa-wire')}<ellipse cx="100" cy="143" rx="20" ry="2.6" class="efa-blades"/><circle cx="100" cy="142.5" r="3" class="efa-metal"/></g>
        <g class="efa-ac">${box(128, 138, 34, 12, 2.5, 'efa-white')}${line('M132,146 H158', 'efa-thin')}<g class="efa-air">${line('M134,154 q-3,4 0,8 M145,154 q-3,4 0,8 M156,154 q-3,4 0,8', 'efa-breeze')}</g></g>
        ${line('M80,196 V176 M80,186 H142 M142,196 V181', 'efa-furn')}${box(82, 180, 58, 8, 3, 'efa-soft')}${box(84, 175, 15, 6, 2.5, 'efa-white')}
        <g class="efa-fridge">${box(36, 234, 25, 52, 2.5, 'efa-white')}${line('M36,252 H61 M40,240 V247 M40,257 V268', 'efa-thin')}<circle cx="56" cy="240" r="1.5" class="efa-led"/></g>
        <g class="efa-tv">${box(78, 238, 46, 27, 2, 'efa-screen')}${box(80.5, 240.5, 41, 22, 1, 'efa-picture')}${line('M101,265 V270', 'efa-furn')}${box(74, 270, 54, 6, 1.5, 'efa-furnbox')}${line('M78,276 V286 M124,276 V286', 'efa-furn')}</g>
        ${lamp(156, 210, 18, 9, 'is-main')}
        ${box(146, 262, 48, 16, 4, 'efa-soft')}${box(141, 258, 9, 24, 4, 'efa-soft2')}${box(190, 258, 9, 24, 4, 'efa-soft2')}${line('M146,282 V286 M194,282 V286', 'efa-furn')}`;
    }

    // A toothed wheel
    function gear(x, y, r, teeth, cls) {
        let d = '';
        for (let i = 0; i < teeth * 4; i++) {
            const a = Math.PI * 2 * i / (teeth * 4), q = i % 4 < 2 ? r : r * 0.8;
            d += (i ? ' L' : 'M') + round(x + q * Math.cos(a)) + ',' + round(y + q * Math.sin(a));
        }
        return `<g class="efa-gear ${cls}"><path d="${d} Z" class="efa-steel"/><circle cx="${x}" cy="${y}" r="${round(r * 0.3)}" class="efa-hole"/></g>`;
    }

    function businessArt(id) {
        return `
        <path d="M34,48 H186 L213,134 H7 Z" class="efa-slab"/>
        ${panels([[43, 53], [177, 53], [199, 125], [21, 125]], 8, 4, id)}
        ${box(13, 134, 194, 156, 2, 'efa-wall')}
        ${box(20, 141, 180, 145, 1, 'efa-room')}
        ${lamp(56, 141, 32, 11, 'is-main')}${lamp(110, 141, 32, 11, 'is-extra')}${lamp(164, 141, 32, 11, 'is-extra')}
        <g class="efa-machine">
            ${box(34, 196, 40, 8, 2, 'efa-dark')}${box(36, 204, 6, 48, 0, 'efa-steel')}${box(66, 204, 6, 48, 0, 'efa-steel')}
            <g class="efa-press">${box(48, 200, 12, 22, 1, 'efa-steel')}${box(43, 220, 22, 7, 1.5, 'efa-dark')}</g>
            <g class="efa-boxes">${box(18, 239, 13, 11, 1.5, 'efa-carton')}${box(48, 239, 13, 11, 1.5, 'efa-carton')}${box(78, 239, 13, 11, 1.5, 'efa-carton')}${box(108, 239, 13, 11, 1.5, 'efa-carton')}</g>
            ${box(26, 250, 100, 8, 4, 'efa-dark')}${line('M36,258 V286 M76,258 V286 M116,258 V286', 'efa-leg')}
            ${box(136, 254, 58, 32, 2, 'efa-soft2')}${gear(156, 232, 16, 10, '')}${gear(181, 240, 10.5, 7, 'is-back')}${line('M142,264 H160 M142,270 H160', 'efa-thin')}<circle cx="184" cy="270" r="3" class="efa-led"/>
        </g>`;
    }

    // Everything that stands to the right of the building
    function equipmentArt(segment, hybrid) {
        const home = segment === 'home';
        const inverter = (x, y, w, h) => `<g class="efa-inverter">${box(x, y, w, h, 5, 'efa-white')}${box(x + 5, y + 6, w - 10, h * 0.48, 2.5, 'efa-screen')}` +
            `<path class="efa-wave" d="M${x + 10},${round(y + 6 + h * 0.24)} q${(w - 20) / 4},-${round(h * 0.3)} ${(w - 20) / 2},0 t${(w - 20) / 2},0"/>` +
            `<circle cx="${x + 9}" cy="${round(y + h * 0.75)}" r="3.2" class="efa-status"/>${line(`M${x + 18},${round(y + h * 0.71)} H${x + w - 7} M${x + 18},${round(y + h * 0.82)} H${x + w - 7}`, 'efa-thin')}</g>`;
        const board = `<g>${box(230, 175, 44, 31, 3.5, 'efa-white')}${box(235, 181, 34, 13, 1.5, 'efa-screen')}${line('M241,184 V191 M247,184 V191 M253,184 V191 M259,184 V191 M264,184 V191', 'efa-breaker')}</g>`;
        const meter = `<g class="efa-meter">${box(307, 162, 48, 56, 6, 'efa-white')}${box(312, 168, 38, 21, 2.5, 'efa-lcd')}
            <g class="efa-export">${line('M320,173 l6,5.5 l-6,5.5', 'efa-chev')}${line('M328,173 l6,5.5 l-6,5.5', 'efa-chev is-2')}${line('M336,173 l6,5.5 l-6,5.5', 'efa-chev is-3')}</g>
            <g class="efa-import">${line('M342,173 l-6,5.5 l6,5.5', 'efa-chev')}${line('M334,173 l-6,5.5 l6,5.5', 'efa-chev is-2')}${line('M326,173 l-6,5.5 l6,5.5', 'efa-chev is-3')}</g>
            ${line('M325,178.5 H337', 'efa-dash')}<circle cx="318" cy="198" r="2.6" class="efa-led"/>${line('M326,198 H344', 'efa-thin')}${box(312, 206, 38, 8, 1.5, 'efa-dark')}</g>`;
        const battery = x => `<g class="efa-battery">${box(x, 246, 48, 42, 4, 'efa-white')}${box(x + 17, 242, 14, 5, 1.5, 'efa-dark')}${box(x + 5, 251, 38, 32, 2, 'efa-screen')}` +
            `<rect x="${x + 7}" y="253" width="34" height="28" rx="1" class="efa-charge"/>${line(`M${x + 7},262.3 H${x + 41} M${x + 7},271.6 H${x + 41}`, 'efa-split')}` +
            `<path class="efa-bolt" d="M${x + 26},255 l-8,13 h6 l-2,11 l8,-14 h-6 Z"/></g>`;
        const generator = `<g class="efa-gen"><g class="efa-smoke"><circle cx="347" cy="236" r="3"/><circle cx="347" cy="236" r="3"/><circle cx="347" cy="236" r="3"/></g>
            ${line('M347,248 V239', 'efa-pipe')}<g class="efa-genbody">${box(300, 247, 60, 37, 3, 'efa-genbox')}${line('M307,255 V276 M312,255 V276 M317,255 V276 M322,255 V276 M327,255 V276', 'efa-louvre')}${box(335, 254, 19, 12, 1.5, 'efa-screen')}<circle cx="339" cy="272" r="2.4" class="efa-genled"/></g>${box(297, 284, 66, 5, 1, 'efa-dark')}</g>`;
        return {
            back: `
                ${line('M386,290 V60', 'efa-pole')}
                ${line('M368,74 H400 M374,88 H398', 'efa-arm')}
                ${line('M372,74 V67 M386,60 V55 M397,74 V67', 'efa-insul')}
                ${line('M372,67 Q392,72 412,62 M397,67 Q404,68 412,64 M386,55 Q400,60 412,50', 'efa-cable')}
`,
            front: (hybrid ? inverter(226, 160, 52, 56) : inverter(230, 84, 46, 46) + board) + meter +
                (hybrid ? battery(home ? 228 : 220) : '') + (home ? '' : generator)
        };
    }

    // A path through points, with its corners rounded off
    function route(p) {
        const xy = q => round(q[0]) + ',' + round(q[1]);
        let d = 'M' + xy(p[0]);
        for (let i = 1; i < p.length - 1; i++) {
            const a = p[i - 1], b = p[i], c = p[i + 1];
            const ab = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
            const bc = Math.hypot(c[0] - b[0], c[1] - b[1]) || 1;
            const r1 = Math.min(6, ab / 2) / ab, r2 = Math.min(6, bc / 2) / bc;
            d += ' L' + xy([b[0] + (a[0] - b[0]) * r1, b[1] + (a[1] - b[1]) * r1]) +
                ' Q' + xy(b) + ' ' + xy([b[0] + (c[0] - b[0]) * r2, b[1] + (c[1] - b[1]) * r2]);
        }
        return d + ' L' + xy(p[p.length - 1]);
    }

    // The middle of a line's longest straight run, and which way it points
    function middle(p) {
        let best = null;
        for (let i = 1; i < p.length; i++) {
            const dx = p[i][0] - p[i - 1][0], dy = p[i][1] - p[i - 1][1];
            const len = Math.hypot(dx, dy);
            if (!best || len > best.len) {
                best = { len: len, x: p[i - 1][0] + dx / 2, y: p[i - 1][1] + dy / 2, turn: Math.atan2(dy, dx) * 180 / Math.PI };
            }
        }
        return best;
    }

    // The whole scene for one building and system
    function buildScene(segment, hybrid, id) {
        const plan = layout(segment, hybrid);
        const art = equipmentArt(segment, hybrid);
        const svg = svgEl('svg', { class: 'ef-svg', viewBox: `0 0 ${VIEW.join(' ')}`, 'aria-hidden': 'true', focusable: 'false' });
        const scene = { svg: svg, flows: {}, tags: plan.tags };
        const back = svgEl('g', { class: 'ef-art' }, svg);
        back.innerHTML = skyArt(segment === 'home') + (segment === 'home' ? homeArt(id) : businessArt(id)) + art.back;
        const lines = svgEl('g', { class: 'ef-flows' }, svg);
        svgEl('g', { class: 'ef-art' }, svg).innerHTML = art.front;
        const kinds = { pv: 'solar', inv: 'solar', load: 'solar', grid: 'grid', batt: 'battery', dg: 'diesel' };
        // The cables themselves, always there; the coloured flows run on top
        Object.keys(plan.flows).forEach(name => svgEl('path', { class: 'ef-cable', d: route(plan.flows[name]) }, lines));
        Object.keys(plan.flows).forEach(name => {
            const points = plan.flows[name];
            const d = route(points);
            const g = svgEl('g', { class: 'ef-flow', 'data-flow': name, 'data-kind': kinds[name], 'data-state': 'off' }, lines);
            ['line', 'dots'].forEach(part => svgEl('path', { class: 'ef-flow__' + part, d: d }, g));
            const m = middle(points);
            const arrow = svgEl('g', { transform: `translate(${round(m.x)} ${round(m.y)}) rotate(${round(m.turn)})` }, g);
            svgEl('path', { class: 'ef-flow__arrow', d: 'M-5,-7 L7.5,0 L-5,7 Z' }, arrow);
            scene.flows[name] = g;
        });
        const down = svgEl('g', { class: 'ef-griddown', transform: `translate(${plan.cut})` }, svg);
        svgEl('circle', { class: 'ef-griddown__badge', r: 10 }, down);
        svgEl('path', { class: 'ef-griddown__cross', d: 'M-4,-4 L4,4 M4,-4 L-4,4' }, down);
        return scene;
    }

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
                <button type="button" data-segment-choice="home">Home</button>
                <button type="button" data-segment-choice="business">Business</button>
            </div>`);
        }
        if (this.choices.system) {
            switches.push(`<div class="ef-switch" role="group" aria-label="System type">
                <button type="button" data-system-choice="ongrid">On-grid</button>
                <button type="button" data-system-choice="hybrid">Hybrid with battery</button>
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
        const scene = buildScene(this.segment, this.system === 'hybrid', 'ef-clip-' + (++uid));
        this.scene = scene;
        this.canvas.textContent = '';
        this.canvas.appendChild(scene.svg);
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
        const names = ['solar', 'inverter', 'board', 'meter', 'load', 'battery', 'grid', 'diesel'].filter(n => scene.tags[n]);
        names.forEach(name => {
            const tag = document.createElement('div');
            tag.className = 'ef-tag ef-tag--' + name;
            tag.style.setProperty('--x', round(scene.tags[name][0] / VIEW[0] * 100) + '%');
            tag.style.setProperty('--y', round(scene.tags[name][1] / VIEW[1] * 100) + '%');
            tag.innerHTML = '<span class="ef-tag__name"></span><strong class="ef-tag__value"></strong>';
            this.tags.appendChild(tag);
            this.tagEls[name] = tag;
        });

        const statNames = ['solar', 'load'].concat(this.system === 'hybrid' ? ['battery'] : [], ['grid'], scene.tags.diesel ? ['diesel'] : []);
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
        const scene = this.scene;
        const root = this.root;
        this.index = index;
        this.current = sc;
        const peak = Math.max.apply(null, list.map(x => Math.max(x.solar, x.load, Math.abs(x.grid), Math.abs(x.battery || 0), x.diesel || 0)));

        root.setAttribute('data-sky', sc.sky);
        root.setAttribute('data-grid', sc.gridDown ? 'down' : 'up');
        root.setAttribute('data-lights', sc.lights);
        root.setAttribute('data-inverter', sc.inverterOff ? 'off' : (sc.solar > 0 || (sc.battery || 0) !== 0 ? 'on' : 'idle'));
        root.setAttribute('data-diesel', sc.diesel ? 'on' : 'off');
        root.setAttribute('data-meter', sc.grid > 0 ? 'export' : sc.grid < 0 ? 'import' : 'idle');
        root.style.setProperty('--ef-soc', round((sc.soc || 0) / 100));
        root.classList.toggle('is-instant', !!instant);

        // Flow directions, widths and speeds
        // Grid and battery routes are drawn from the hub outwards, so export
        // and charging run forwards along them
        const states = {
            pv: sc.solar,
            inv: sc.solar - (sc.battery || 0),
            load: sc.load,
            grid: sc.grid,
            batt: sc.battery || 0,
            dg: sc.diesel || 0
        };
        const source = sc.solar >= Math.max(-sc.grid, -(sc.battery || 0), sc.diesel || 0) && sc.solar > 0 ? 'solar'
            : (sc.diesel || 0) > 0 ? 'diesel'
                : -(sc.battery || 0) >= -sc.grid ? 'battery' : 'grid';
        Object.keys(scene.flows).forEach(name => {
            const line = scene.flows[name];
            const value = states[name] || 0;
            const share = Math.min(1, Math.abs(value) / peak);
            line.setAttribute('data-state', value > 0.001 ? 'fwd' : value < -0.001 ? 'rev' : 'off');
            if (name === 'load') line.setAttribute('data-kind', source);
            line.style.setProperty('--ef-w', round(3.5 + share * 2) + 'px');
            line.style.setProperty('--ef-dur', round(1.7 - share * 0.8) + 's');
        });

        if (this.tagEls.battery) {
            root.setAttribute('data-battery', (sc.battery || 0) > 0 ? 'charging' : (sc.battery || 0) < 0 ? 'discharging' : 'idle');
        }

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
        setTag('meter', 'Net meter', sc.gridDown ? 'No supply' : sc.grid > 0 ? 'Exporting' : sc.grid < 0 ? 'Importing' : 'Idle', sc.gridDown || !sc.grid ? 'off' : 'on');
        setTag('grid', 'Grid', sc.gridDown ? 'Down' : sc.grid > 0 ? 'Export ' + fmtPower(sc.grid, seg) : sc.grid < 0 ? 'Import ' + fmtPower(sc.grid, seg) : 'Idle', sc.gridDown ? 'down' : sc.grid !== 0 ? 'on' : 'off');
        setTag('battery', 'Battery', sc.soc + '%', (sc.battery || 0) !== 0 ? 'on' : 'off');
        setTag('diesel', 'Generator', sc.diesel ? fmtPower(sc.diesel, seg) : 'Off', sc.diesel ? 'on' : 'off');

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
        this.playBtn.innerHTML = icon('play');
        this.playBtn.setAttribute('aria-label', 'Play animation');
    };

    // Play starts the motion again and moves the tour on to the next scenario
    EnergyFlow.prototype.resume = function () {
        this.paused = false;
        this.playing = true;
        this.root.classList.remove('is-paused');
        this.playBtn.innerHTML = icon('pause');
        this.playBtn.setAttribute('aria-label', 'Pause animation');
        this.title.setAttribute('aria-live', 'off');
        this.show((this.index + 1) % this.list().length);
        this.schedule();
    };

    // Pause the motion and the tour while the widget is off screen
    EnergyFlow.prototype.observe = function () {
        if (!('IntersectionObserver' in window)) {
            this.visible = true;
            this.schedule();
            return;
        }
        new IntersectionObserver(entries => {
            entries.forEach(entry => {
                this.visible = entry.isIntersecting;
                this.root.classList.toggle('is-offscreen', !entry.isIntersecting);
                if (this.visible) {
                    this.edge();
                    this.schedule();
                } else {
                    clearTimeout(this.timer);
                }
            });
        }, { threshold: 0.25 }).observe(this.root);
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) clearTimeout(this.timer);
            else this.schedule();
        });
    };

    roots.forEach(root => new EnergyFlow(root));
})();

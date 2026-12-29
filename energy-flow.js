/* ==========================================================================
   Ray2Volt Solar - Energy flow scenes
   A realistic picture of a home or a business with its equipment on one wall,
   and light running along the cables to show where power goes in sun, cloud,
   evening, night and a power cut. The pictures are rendered by
   _infographics/render/stage.py, which also prints the anchors in SCENES.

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
                    id: 'evening', chip: 'Evening', clock: '5:45 pm', sky: 'evening',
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
                    title: 'In a power cut, an on\u2060-\u2060grid system switches off',
                    text: 'Even in bright sun, the inverter disconnects within 2 seconds when the grid fails, to protect line workers. It restarts by itself when the supply returns.'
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
                    id: 'evening', chip: 'Evening', clock: '5:45 pm', sky: 'evening',
                    solar: 0.3, load: 1.9, battery: -1.6, grid: 0, soc: 78, lights: 'on',
                    title: 'As the sun sets, the battery takes over',
                    text: 'The energy stored at noon now runs the evening load, so you draw less from the grid when everyone is at home.'
                },
                {
                    id: 'night', chip: 'Night', clock: '10:00 pm', sky: 'night',
                    solar: 0, load: 1.2, battery: 0, grid: -1.2, soc: 30, lights: 'on',
                    title: 'Overnight, the battery keeps a reserve for power cuts',
                    text: 'Once the battery reaches its reserve level, it stops discharging and holds that charge for a power cut. The grid runs the home until morning.'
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
                    text: 'The grid covers the shortfall now, while units cost less. The stored energy is kept for the evening, when they cost more.'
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
                    text: 'The hybrid inverter separates the site from the grid and keeps the panels working. Critical loads stay on and the generator can stay off through shorter power cuts.'
                }
            ]
        }
    };

    const LABELS = {
        home: { load: 'Home', size: '3 kW' },
        business: { load: 'Factory', size: '100 kW' }
    };

    // ──────────────────────────────────────────────────────────
    // 2. The picture and the light on its cables.
    //    Positions are percentages of the square picture. Light takes the
    //    colour of the source it comes from: solar, grid, battery, generator.
    // ──────────────────────────────────────────────────────────
    const TAGS = ['solar', 'inverter', 'board', 'battery', 'meter', 'load', 'grid', 'diesel'];
    // The site root: this file runs from there, or from its small copy in min/
    const FOLDER = new URL('images/r3d/flow/', document.currentScript ? document.currentScript.src.replace(/min\/[^/]*$/, '') : location.href).href;
    const SCENES = {
        home: {
            lines: {
                window: [[32.2, 79.5], [56.7, 80.9], [56.8, 67.4], [31.9, 66.1]],
                array: [[6.0, 38.5], [85.1, 41.2], [86.5, 13.3], [18.8, 12.2]],
                solar: [[79.2, 40.6], [18.2, 38.5], [17.9, 42.6], [17.9, 45.3], [18.4, 49.2]],
                feed: [[25.8, 54.9], [38.9, 55.5]],
                load: [[44.0, 61.7], [44.1, 66.7]],
                meter: [[49.2, 55.9], [63.3, 56.6]],
                grid: [[72.6, 57.0], [81.8, 57.4], [82.1, 47.2], [82.1, 46.0], [82.4, 38.9], [82.5, 36.9], [85.4, 34.0], [88.4, 30.1], [91.4, 25.4], [94.4, 19.7], [95.8, 10.7]],
                soc: [[17.9, 81.5], [19.1, 81.5], [18.8, 72.1], [17.6, 72.0]],
                battery: [[19.1, 60.5], [19.4, 67.8]]
            },
            tags: { solar: [40, 12.7], grid: [95.8, 10.7], battery: [18.6, 85.9], load: [44.2, 81.0], inverter: [18.4, 49.1], board: [44, 49.7], meter: [67.8, 50.3] }
        },
        business: {
            lines: {
                window: [[30.9, 81.0], [57.2, 82.6], [57.4, 67.7], [30.6, 66.3]],
                array: [[6.7, 39.1], [82.5, 41.8], [84.2, 14.8], [18.9, 13.7]],
                solar: [[76.6, 41.2], [18.9, 39.2], [17.9, 42.6], [17.9, 45.3], [18.4, 49.2]],
                feed: [[25.8, 54.9], [38.9, 55.5]],
                load: [[44.0, 61.7], [44.1, 66.9]],
                meter: [[49.2, 55.9], [63.3, 56.6]],
                grid: [[72.6, 57.0], [81.8, 57.4], [82.1, 47.2], [82.1, 46.0], [82.4, 38.9], [82.5, 36.9], [85.4, 34.0], [88.4, 30.1], [91.4, 25.4], [94.4, 19.7], [95.8, 10.7]],
                soc: [[17.9, 81.5], [19.1, 81.5], [18.8, 72.1], [17.6, 72.0]],
                battery: [[19.1, 60.5], [19.4, 67.8]],
                diesel: [[62.8, 74.7], [63.0, 65.3], [47.0, 64.5], [47.0, 61.9]]
            },
            tags: { diesel: [71, 92.6], solar: [40, 14], grid: [95.8, 10.7], battery: [18.6, 85.9], load: [43.9, 82.6], inverter: [18.4, 49.1], board: [44, 49.7], meter: [67.8, 50.3] }
        }
    };
    const LIGHT = { solar: [255, 184, 28], grid: [84, 170, 255], battery: [72, 214, 138], diesel: [255, 128, 72] };
    const RED = '#E5484D';

    // How brightly the rooms are lit, as a shade laid over the opening
    const SHADE = { day: 0, on: 0, idle: 0.42, essential: 0.3, off: 0.8 };
    const LINES = ['solar', 'battery', 'feed', 'load', 'meter', 'grid', 'diesel'];
    const ease = (a, b, k) => a + (b - a) * k;

    // What each line carries: kW, positive along the line, and the mix of sources in it
    function flows(sc) {
        const bat = sc.battery || 0;
        const dg = sc.diesel || 0;
        const inverter = sc.solar - bat;
        const roof = { solar: sc.solar, battery: Math.max(0, -bat) };
        const all = { solar: Math.max(0, sc.solar - Math.max(0, bat) - Math.max(0, sc.grid)), battery: roof.battery, grid: Math.max(0, -sc.grid), diesel: dg };
        const trade = sc.grid >= 0 ? { solar: 1 } : { grid: 1 };
        return {
            solar: [sc.solar, { solar: 1 }],
            battery: [bat, bat >= 0 ? { solar: 1 } : { battery: 1 }],
            feed: [inverter, roof],
            load: [sc.load, all],
            meter: [sc.grid, trade],
            grid: [sc.grid, trade],
            diesel: [dg, { diesel: 1 }]
        };
    }

    // A line with softened corners, cut into short even steps
    function trace(points, size) {
        const p = points.map(q => [q[0] * size / 100, q[1] * size / 100]);
        const out = [p[0]];
        for (let i = 1; i < p.length - 1; i++) {
            const [a, b, c] = [p[i - 1], p[i], p[i + 1]];
            const ab = Math.hypot(b[0] - a[0], b[1] - a[1]);
            const bc = Math.hypot(c[0] - b[0], c[1] - b[1]);
            const r = Math.min(size * 0.022, ab / 2, bc / 2);
            const s = [b[0] + (a[0] - b[0]) * r / ab, b[1] + (a[1] - b[1]) * r / ab];
            const e = [b[0] + (c[0] - b[0]) * r / bc, b[1] + (c[1] - b[1]) * r / bc];
            for (let t = 0; t <= 1; t += 0.125) {
                const u = 1 - t;
                out.push([u * u * s[0] + 2 * u * t * b[0] + t * t * e[0], u * u * s[1] + 2 * u * t * b[1] + t * t * e[1]]);
            }
        }
        out.push(p[p.length - 1]);
        const step = Math.max(1.5, size / 260);
        const even = [out[0]];
        let left = step;
        for (let i = 1; i < out.length; i++) {
            let [x, y] = out[i - 1];
            let d = Math.hypot(out[i][0] - x, out[i][1] - y);
            while (d >= left) {
                x += (out[i][0] - x) * left / d;
                y += (out[i][1] - y) * left / d;
                even.push([x, y]);
                d -= left;
                left = step;
            }
            left -= d;
        }
        even.push(out[out.length - 1]);
        return { points: even, step: step };
    }

    function Picture(host) {
        const canvas = document.createElement('canvas');
        const pen = canvas.getContext('2d');
        if (!pen) return null;
        host.append(canvas);
        const lines = {};
        const now = { shade: 0, soc: 0, sun: 0, down: 0 };
        let goal = null;
        let scene = null;
        let size = 0;
        let ratio = 1;
        let photo = null;
        let running = false;
        let frame = 0;
        let last = 0;
        let beat = 0;
        LINES.forEach(n => { lines[n] = { level: 0, phase: 0, mix: {}, tint: LIGHT.solar.slice() }; });

        const rgba = (c, a) => `rgba(${c[0] | 0}, ${c[1] | 0}, ${c[2] | 0}, ${a})`;
        const follow = points => {
            pen.beginPath();
            points.forEach((p, i) => (i ? pen.lineTo(p[0], p[1]) : pen.moveTo(p[0], p[1])));
        };
        const shape = corners => {
            follow(corners.map(p => [p[0] * size / 100, p[1] * size / 100]));
            pen.closePath();
        };

        function fit() {
            size = host.clientWidth;
            ratio = Math.min(2, window.devicePixelRatio || 1);
            canvas.width = canvas.height = Math.round(size * ratio);
            if (scene) LINES.forEach(n => { lines[n].path = SCENES[scene].lines[n] ? trace(SCENES[scene].lines[n], size) : null; });
        }

        // Which source a pulse belongs to, shared out so the mix along a line is right
        function source(mix, k) {
            const total = Object.values(mix).reduce((a, b) => a + b, 0) || 1;
            let at = (((k * 0.61803) % 1) + 1) % 1 * total;
            for (const n in mix) {
                at -= mix[n];
                if (at < 0) return n;
            }
            return Object.keys(mix)[0];
        }

        // A soft round glow in one colour, drawn once and reused
        const blobs = {};
        function blob(c) {
            if (blobs[c]) return blobs[c];
            const b = document.createElement('canvas');
            b.width = b.height = 64;
            const q = b.getContext('2d');
            const g = q.createRadialGradient(32, 32, 0, 32, 32, 32);
            [[0, 1], [0.25, 0.55], [0.55, 0.16], [1, 0]].forEach(([at, a]) => g.addColorStop(at, rgba(c, a)));
            q.fillStyle = g;
            q.fillRect(0, 0, 64, 64);
            return (blobs[c] = b);
        }

        function draw() {
            const w = Math.max(1.5, size * 0.0046);
            pen.setTransform(ratio, 0, 0, ratio, 0, 0);
            pen.clearRect(0, 0, size, size);
            pen.lineCap = pen.lineJoin = 'round';
            if (now.shade > 0.01) {
                shape(SCENES[scene].lines.window);
                pen.fillStyle = `rgba(8, 11, 15, ${now.shade})`;
                pen.fill();
            }
            // sunlight gathering down the panels
            if (now.sun > 0.02) {
                const a = SCENES[scene].lines.array;
                const top = a[2][1] * size / 100;
                const low = a[0][1] * size / 100;
                const at = top + (low - top) * (((beat * 0.2) % 1) * 1.7 - 0.35);
                const g = pen.createLinearGradient(0, at - size * 0.1, 0, at + size * 0.05);
                g.addColorStop(0, rgba(LIGHT.solar, 0));
                g.addColorStop(0.75, rgba(LIGHT.solar, 0.2 * now.sun));
                g.addColorStop(1, rgba(LIGHT.solar, 0));
                shape(a);
                pen.fillStyle = g;
                pen.fill();
            }
            LINES.forEach(n => {
                const line = lines[n];
                if (!line.path || (n === 'battery' && !goal.kit)) return;
                const pts = line.path.points;
                const on = Math.min(1, Math.abs(line.level) * 14);
                // the cable at rest
                if (on < 1) {
                    follow(pts);
                    pen.strokeStyle = `rgba(214, 224, 234, ${0.3 * (1 - on)})`;
                    pen.lineWidth = w * 0.6;
                    pen.stroke();
                }
                if (on < 0.02) return;
                // a steady line of light in the colour of the main source
                pen.globalAlpha = on;
                follow(pts);
                [[10, 0.025], [8.6, 0.03], [7.3, 0.035], [6.1, 0.045], [5, 0.055], [4, 0.07], [3.1, 0.09], [2.3, 0.13], [1.6, 0.22], [1, 1]].forEach(([k, a]) => {
                    pen.lineCap = k > 1 ? 'butt' : 'round';
                    pen.strokeStyle = rgba(line.tint, a);
                    pen.lineWidth = w * k;
                    pen.stroke();
                });
                // brighter waves travelling along it, with long soft tails
                const gap = size * 0.2 / line.path.step;
                const tail = gap * 0.85;
                const way = line.level < 0 ? -1 : 1;
                const total = pts.length - 1;
                const at = i => pts[way > 0 ? i : total - i];
                for (let k = Math.floor(-line.phase / gap) - 1; k * gap + line.phase < total + tail; k++) {
                    const head = k * gap + line.phase;
                    const c = LIGHT[source(line.mix, k)];
                    const ends = i => Math.max(0, Math.min(1, i / 12, (total - i) / 8));
                    for (let j = 0; j < 5; j++) {
                        const i = Math.round(head - j * tail * 0.07);
                        if (i < 0 || i > total) continue;
                        const r = w * (7.5 - j * 0.7);
                        pen.globalAlpha = on * ends(i) * (0.34 - j * 0.05);
                        pen.drawImage(blob(c), at(i)[0] - r, at(i)[1] - r, r * 2, r * 2);
                    }
                    pen.globalAlpha = on;
                    // from the tail to the head, each step laid over the last, so no joins show
                    for (let j = Math.ceil(tail); j >= 0; j--) {
                        const i = Math.floor(head - j);
                        if (i < 1 || i > total) continue;
                        const f = Math.pow(1 - j / tail, 2) * ends(i) * Math.min(1, (j + 1) / 5);
                        if (f < 0.01) continue;
                        const near = Math.min(1, f * 3);
                        pen.strokeStyle = rgba(c.map((v, n) => ease(ease(line.tint[n], v, near), 255, f * 0.85)), 1);
                        pen.lineWidth = w * (1 + 0.7 * f);
                        pen.beginPath();
                        pen.moveTo(at(i - 1)[0], at(i - 1)[1]);
                        pen.lineTo(at(i)[0], at(i)[1]);
                        pen.stroke();
                    }
                }
                pen.globalAlpha = 1;
            });
            // charge in the battery
            const b = SCENES[scene].lines.soc;
            if (b && now.soc > 0) {
                const t = now.soc;
                const up = (lo, hi) => [ease(lo[0], hi[0], t), ease(lo[1], hi[1], t)];
                pen.save();
                pen.shadowColor = rgba(LIGHT.battery, 0.9);
                pen.shadowBlur = size * 0.02 * ratio;
                shape([b[0], b[1], up(b[1], b[2]), up(b[0], b[3])]);
                pen.fillStyle = rgba(LIGHT.battery, 1);
                pen.fill();
                pen.restore();
            }
            // the grid has failed
            if (now.down > 0.02) {
                const p = lines.grid.path.points;
                const [x, y] = p[Math.floor(p.length * 0.66)];
                const r = Math.max(9, size * 0.026) * (0.6 + 0.4 * now.down);
                pen.globalAlpha = now.down;
                pen.beginPath();
                pen.arc(x, y, r, 0, 7);
                pen.fillStyle = RED;
                pen.fill();
                pen.beginPath();
                [[-1, 1], [1, 1]].forEach(([i, j]) => {
                    pen.moveTo(x - i * r * 0.36, y - j * r * 0.36);
                    pen.lineTo(x + i * r * 0.36, y + j * r * 0.36);
                });
                pen.strokeStyle = '#FFFFFF';
                pen.lineWidth = r * 0.22;
                pen.stroke();
                pen.globalAlpha = 1;
            }
        }

        function advance(dt, k) {
            now.shade = ease(now.shade, goal.shade, k);
            now.soc = ease(now.soc, goal.soc, k);
            now.sun = ease(now.sun, goal.sun, k);
            now.down = ease(now.down, goal.down, k);
            beat += dt;
            LINES.forEach(n => {
                const line = lines[n];
                const to = goal.lines[n];
                // a line that turns round dims to nothing first
                const turning = line.level * to.level < 0;
                line.level = ease(line.level, turning ? 0 : to.level, turning ? Math.min(1, k * 2) : k);
                if (turning && Math.abs(line.level) < 0.02) line.level = 0;
                if (!turning) {
                    line.mix = to.mix;
                    line.tint = line.tint.map((v, i) => ease(v, to.tint[i], k));
                }
                if (line.path) {
                    const gap = size * 0.2 / line.path.step;
                    line.phase = (line.phase + dt * size / line.path.step * (0.1 + 0.13 * Math.sqrt(Math.abs(line.level))));
                    if (line.phase > gap * 1e4) line.phase = 0;
                }
            });
        }

        function tick(t) {
            frame = 0;
            const dt = last ? Math.min(0.05, (t - last) / 1000) : 0;
            last = t;
            advance(dt, 1 - Math.exp(-dt * 5));
            draw();
            if (running) frame = requestAnimationFrame(tick);
        }

        if ('ResizeObserver' in window) {
            new ResizeObserver(() => {
                if (Math.abs(host.clientWidth - size) < 0.5) return;
                fit();
                if (goal) draw();
            }).observe(host);
        }

        return {
            // Load one picture and fade it in over the last
            photo(name, instant) {
                // Match the rendered canvas, which already accounts for screen
                // density. Let the browser choose one supported format before decoding.
                const large = canvas.width > 760;
                const src = FOLDER + name + (large ? '' : '-640') + '.webp';
                if (photo && photo.src === src) return Promise.resolve();
                const picture = document.createElement('picture');
                const avif = document.createElement('source');
                avif.type = 'image/avif';
                avif.srcset = FOLDER + name + (large ? '-1120w' : '-640w') + '.avif';
                const next = new Image();
                next.alt = '';
                next.decoding = 'async';
                picture.append(avif, next);
                next.src = src;
                photo = next;
                return next.decode().then(() => {
                    if (photo !== next) return;
                    const old = host.querySelectorAll('picture');
                    canvas.before(picture);
                    if (!instant) next.animate([{ opacity: 0 }, { opacity: 1 }], { duration: reduceMotion ? 0 : 700, easing: 'ease' });
                    setTimeout(() => old.forEach(layer => layer.remove()), instant || reduceMotion ? 0 : 750);
                });
            },
            show(kind, sc, peak, instant) {
                const f = flows(sc);
                goal = { kit: sc.soc !== undefined, shade: SHADE[sc.lights] || 0, soc: (sc.soc || 0) / 100, sun: sc.solar / peak, down: sc.gridDown ? 1 : 0, lines: {} };
                LINES.forEach(n => {
                    const [kw, mix] = f[n];
                    const main = Object.keys(mix).sort((a, b) => mix[b] - mix[a])[0];
                    goal.lines[n] = { level: Math.abs(kw) < 0.01 ? 0 : kw / peak, mix: mix, tint: LIGHT[main] };
                });
                if (scene !== kind) {
                    scene = kind;
                    fit();
                }
                if (instant || !running) {
                    LINES.forEach(n => { lines[n].level = goal.lines[n].level; });
                    advance(0, 1);
                    draw();
                }
            },
            run(on) {
                running = on && !reduceMotion;
                last = 0;
                if (running && !frame) frame = requestAnimationFrame(tick);
            }
        };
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
                    <p class="ef-panel__note">Illustrative figures for a typical <span class="ef-size"></span>. Your site audit sets the real numbers.</p>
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
        this.root.querySelector('.ef-size').textContent = LABELS[this.segment].size + (this.system === 'hybrid' ? ' solar and battery ' : ' on\u2060-\u2060grid ') + (this.segment === 'home' ? 'system' : 'plant');

        const list = this.list();
        this.chips.innerHTML = list.map((sc, i) =>
            `<button type="button" class="ef-chip" data-scenario="${i}" aria-pressed="false">${icon(sc.id)}<span>${sc.chip}</span></button>`).join('');
        this.edge();

        this.tags.innerHTML = '';
        this.tagEls = {};
        TAGS.filter(n => (n !== 'battery' || this.system === 'hybrid') && (n !== 'diesel' || this.segment === 'business')).forEach(name => {
            const tag = document.createElement('div');
            const at = SCENES[this.segment].tags[name];
            tag.className = 'ef-tag ef-tag--' + name;
            tag.style.left = at[0] + '%';
            tag.style.top = at[1] + '%';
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
        if (this.model) {
            this.model.show(seg, sc, peak, instant);
            this.model.photo(this.photoName(sc), instant);
        }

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

        // The side panel
        const panel = this.panel;
        panel.querySelector('.ef-panel__label').textContent = sc.chip + ' · ' + sc.clock;
        panel.querySelector('.ef-panel__title').textContent = sc.title;
        panel.querySelector('.ef-panel__text').textContent = sc.text;
        const bat = sc.battery || 0;
        const sources = [sc.solar > 0, sc.grid < 0, bat < 0, sc.diesel > 0].filter(Boolean).length;
        const stats = {
            solar: ['Solar', sc.inverterOff ? 'Off' : fmtPower(sc.solar, seg), sc.inverterOff ? 'Inverter stopped for safety' : sc.solar > 0 ? 'Generating' : 'No sunlight', sc.solar],
            load: [L.load + ' uses', fmtPower(sc.load, seg), sc.load === 0 ? 'No supply' : sc.lights === 'essential' ? 'Essential loads only' : (sources > 1 ? 'Mostly' : 'All') + ' from ' + ({ solar: 'solar', battery: 'the battery', grid: 'the grid', diesel: 'the generator' })[source], sc.load],
            battery: ['Battery', fmtPower(bat, seg), (bat > 0 ? 'Charging' : bat < 0 ? 'Supplying' : 'Holding') + ', ' + (sc.soc || 0) + '% full', Math.abs(bat)],
            grid: ['Grid', sc.gridDown ? 'Down' : fmtPower(sc.grid, seg), sc.gridDown ? 'Power cut' : sc.grid > 0 ? 'Exporting for credit' : sc.grid < 0 ? 'Importing' : 'Not used', Math.abs(sc.grid)],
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

    EnergyFlow.prototype.photoName = function (sc) {
        return this.segment + '-' + sc.sky + (this.system === 'hybrid' ? '-kit' : '');
    };

    // Put up the picture and the light, then fetch the other conditions
    EnergyFlow.prototype.start = function () {
        const model = Picture(this.canvas);
        if (!model) return this.root.classList.add('no-model');
        this.model = model;
        const sc = this.current;
        const list = this.list();
        const peak = Math.max.apply(null, list.map(x => Math.max(x.solar, x.load, Math.abs(x.grid), Math.abs(x.battery || 0), x.diesel || 0)));
        model.show(this.segment, sc, peak, true);
        model.photo(this.photoName(sc), true).then(() => {
            this.root.classList.add('has-model');
            this.move();
        }, () => this.root.classList.add('no-model'));
    };

    // The light moves only while it can be seen and is not paused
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
        // Fetch the picture a little before the widget scrolls into view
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

    // Build each one a little before it scrolls into view, so the page opens
    // without waiting for it
    if ('IntersectionObserver' in window) {
        const near = new IntersectionObserver(entries => entries.forEach(entry => {
            if (!entry.isIntersecting) return;
            near.unobserve(entry.target);
            new EnergyFlow(entry.target);
        }), { rootMargin: '600px 0px' });
        roots.forEach(root => near.observe(root));
    } else {
        roots.forEach(root => new EnergyFlow(root));
    }
})();

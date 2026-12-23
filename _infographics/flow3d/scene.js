/* The 3D model behind energy-flow.js: a home or a factory with its inverter, main board, net meter,
   grid tower, battery and generator set out in rows, so every cable between them is in plain view.

   window.R2VFlow3D(host) returns { show(segment, system, scenario, instant), place(), run(on), tags } or null
   without WebGL. Build with `npm install && npm run build` in this folder. */
import {
    ACESFilmicToneMapping, BoxGeometry, BufferGeometry, CanvasTexture, CapsuleGeometry, CircleGeometry, Color, ConeGeometry, CurvePath,
    CylinderGeometry, DirectionalLight, Float32BufferAttribute, Group, HemisphereLight, InstancedMesh, LineCurve3, Matrix4, Mesh, MeshBasicMaterial,
    MeshPhysicalMaterial, MeshStandardMaterial, Object3D, PCFSoftShadowMap, PerspectiveCamera, PlaneGeometry, PMREMGenerator,
    QuadraticBezierCurve3, Quaternion, RepeatWrapping, Scene, ShadowMaterial, Shape, ShapeGeometry, SphereGeometry, Sprite, SpriteMaterial, SRGBColorSpace,
    TorusGeometry, TubeGeometry, Vector3, WebGLRenderer
} from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const V = (x, y, z) => new Vector3(x, y, z);
const UP = V(0, 1, 0);
const still = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

// ── materials ────────────────────────────────────────────────────────────────
const std = (color, roughness = 0.6, metalness = 0, more) => new MeshStandardMaterial({ color, roughness, metalness, ...more });

function canvas(w, h, draw) {
    const c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    draw(c.getContext('2d'), w, h);
    const t = new CanvasTexture(c);
    t.colorSpace = SRGBColorSpace;
    t.anisotropy = 8;
    return t;
}

// One module: half-cut cells in a silver frame
const moduleFace = () => canvas(256, 256, (g, w, h) => {
    g.fillStyle = '#D9E0E8';
    g.fillRect(0, 0, w, h);
    g.fillStyle = '#93A3BC';
    g.fillRect(9, 9, w - 18, h - 18);
    const nx = 6, ny = 6, cw = (w - 22) / nx, ch = (h - 22) / ny;
    for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
        g.fillStyle = '#12306A';
        g.fillRect(11 + i * cw + 1.2, 11 + j * ch + 1.2, cw - 2.4, ch - 2.4);
    }
});

const palette = () => ({
    wall: std('#F3F1EC', 0.85), wall2: std('#DDE2E7', 0.8), slab: std('#C9CFD6', 0.8), dark: std('#2E3B4C', 0.5), trim: std('#5C6A7A', 0.55, 0.2),
    steel: std('#9AA6B3', 0.4, 0.7), tower: std('#6E7B8A', 0.45, 0.5), white: new MeshPhysicalMaterial({ color: '#FBFCFD', roughness: 0.32, clearcoat: 0.6, clearcoatRoughness: 0.25 }),
    screen: std('#0F1B2D', 0.2), lcd: std('#CFE3CB', 0.35, 0, { emissive: '#CFE3CB', emissiveIntensity: 0.25 }), ink: new MeshBasicMaterial({ color: '#0F4C86', transparent: true, toneMapped: false }),
    plinth: std('#C4CCD5', 0.85), edge: std('#B9C3CE', 0.85), door: std('#8A6A4E', 0.6), shutter: std('#AAB4BF', 0.55, 0.3),
    glassA: std('#5E7F9E', 0.12, 0.1, { emissive: '#FFC46B', emissiveIntensity: 0 }), glassB: std('#5E7F9E', 0.12, 0.1, { emissive: '#FFC46B', emissiveIntensity: 0 }),
    pv: new MeshPhysicalMaterial({ map: moduleFace(), roughness: 0.35, clearcoat: 1, clearcoatRoughness: 0.08 }), alu: std('#D5DCE3', 0.35, 0.6),
    ok: new MeshBasicMaterial({ color: '#35B36B', toneMapped: false }), charge: std('#1FA35B', 0.4, 0, { emissive: '#1FA35B', emissiveIntensity: 0.4 }),
    bolt: new MeshBasicMaterial({ color: '#FFFFFF', toneMapped: false }), genset: std('#D9A441', 0.5, 0.1), carton: std('#C79F6B', 0.85), black: std('#23272D', 0.5), wire: std('#4A5663', 0.6)
});

// ── building blocks: static parts are merged into one mesh for each material ──
class Kit {
    constructor(parent, m) {
        this.parent = parent;
        this.m = m;
        this.parts = new Map();
    }

    put(geo, mat, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) {
        const o = new Object3D();
        o.position.set(x, y, z);
        o.rotation.set(rx, ry, rz);
        o.updateMatrix();
        const g = geo.index ? geo.toNonIndexed() : geo.clone();
        g.applyMatrix4(o.matrix);
        if (!this.parts.has(mat)) this.parts.set(mat, []);
        this.parts.get(mat).push(g);
        return this;
    }

    // A box standing on y, centred on x and z
    box(mat, x, y, z, w, h, d, r = 0) {
        const s = Math.min(r, w / 2, h / 2, d / 2);
        return this.put(s ? new RoundedBoxGeometry(w, h, d, 4, s) : new BoxGeometry(w, h, d), mat, x, y + h / 2, z);
    }

    bar(mat, a, b, r) {
        const d = b.clone().sub(a), len = d.length();
        const g = new CylinderGeometry(r, r, len, 6);
        g.applyMatrix4(new Matrix4().compose(a.clone().addScaledVector(d, 0.5), new Quaternion().setFromUnitVectors(UP, d.normalize()), V(1, 1, 1)));
        return this.put(g, mat);
    }

    done(shadow = true) {
        this.parts.forEach((list, mat) => {
            const mesh = new Mesh(mergeGeometries(list), mat);
            mesh.castShadow = shadow && !(mat instanceof MeshBasicMaterial);
            mesh.receiveShadow = true;
            this.parent.add(mesh);
        });
    }
}

// A slope of modules. o: middle of its low front edge
function array(k, o, cols, rows, w, l, tilt) {
    const c = Math.cos(tilt), s = Math.sin(tilt), pw = w / cols, pl = l / rows;
    for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) {
        const u = -w / 2 + (i + 0.5) * pw, v = (j + 0.5) * pl;
        const at = q => [o.x + u, o.y + v * s + q * c, o.z - v * c + q * s];
        k.put(new BoxGeometry(pw - 0.05, 0.06, pl - 0.05), k.m.alu, ...at(0), tilt);
        k.put(new PlaneGeometry(pw - 0.07, pl - 0.07), k.m.pv, ...at(0.034), tilt - Math.PI / 2);
    }
}

function windowOn(k, glass, x, y, z, w, h, side) {
    const d = 0.07;
    if (side) {
        k.box(k.m.trim, x, y, z, d, h, w).box(glass, x + 0.02, y + 0.06, z, d, h - 0.12, w - 0.12);
        return;
    }
    k.box(k.m.trim, x, y, z, w, h, d);
    const n = w > 0.9 ? 2 : 1, g = (w - 0.06 * (n + 1)) / n;
    for (let i = 0; i < n; i++) k.box(glass, x - w / 2 + 0.06 + g / 2 + i * (g + 0.06), y + 0.06, z + 0.02, g, h - 0.12, d);
    k.box(k.m.slab, x, y + h + 0.05, z + 0.08, w + 0.16, 0.06, 0.26);
}

// Things that turn, each as { mesh, axis, speed, when }
function home(root, m, spin) {
    const k = new Kit(root, m);
    k.box(m.plinth, -2.8, 0, -1.2, 4.7, 0.12, 3.9);
    k.box(m.wall, -2.8, 0.12, -1.2, 4.4, 2.55, 3.6);
    k.box(m.slab, -2.8, 1.36, -1.2, 4.52, 0.12, 3.72);
    k.box(m.slab, -2.8, 2.62, -1.2, 4.6, 0.14, 3.8);
    [[-2.8, 0.64, 4.6, 0.1], [-2.8, -3.04, 4.6, 0.1]].forEach(p => k.box(m.wall, p[0], 2.76, p[1], p[2], 0.28, p[3]));
    [-5.05, -0.55].forEach(x => k.box(m.wall, x, 2.76, -1.2, 0.1, 0.28, 3.6));
    // front: door and windows; the ones on glassA stay lit on a backup supply
    k.box(m.door, -1.35, 0.12, 0.62, 0.62, 1.05, 0.06).box(m.slab, -1.35, 1.2, 0.8, 0.95, 0.07, 0.5).box(m.plinth, -1.35, 0, 0.95, 0.9, 0.1, 0.5);
    windowOn(k, m.glassA, -4.1, 0.5, 0.62, 1.1, 0.62);
    windowOn(k, m.glassA, -2.62, 0.5, 0.62, 1.1, 0.62);
    windowOn(k, m.glassB, -4.1, 1.72, 0.62, 1.1, 0.62);
    windowOn(k, m.glassB, -2.7, 1.72, 0.62, 1.1, 0.62);
    windowOn(k, m.glassB, -1.35, 1.72, 0.62, 0.8, 0.62);
    windowOn(k, m.glassA, -0.6, 0.5, -0.4, 0.9, 0.62, true);
    windowOn(k, m.glassB, -0.6, 1.72, -0.4, 0.9, 0.62, true);
    const tilt = 0.36, o = V(-2.8, 3.12, 0.5);
    for (const x of [-4.7, -2.8, -0.9]) {
        k.bar(m.steel, V(x, 2.76, 0.3), V(x, 3.18, 0.3), 0.045).bar(m.steel, V(x, 2.76, -2.1), V(x, 4.06, -2.1), 0.045);
    }
    array(k, o, 3, 2, 4.5, 2.95, tilt);
    // the air conditioner outside
    k.box(m.white, -0.35, 1.5, -2.1, 0.42, 0.62, 0.9, 0.05).put(new CircleGeometry(0.24, 24), m.dark, -0.137, 1.81, -2.1, 0, Math.PI / 2);
    k.done();
    spin.push(fan(root, m, V(-0.125, 1.81, -2.1), 0.22, Math.PI / 2, 9, 'all'));
}

function fan(root, m, at, r, ry, speed, when) {
    const hub = new Group(), blades = new Group();
    for (let i = 0; i < 4; i++) {
        const b = new Mesh(new BoxGeometry(r * 0.42, r * 0.95, 0.012), m.steel);
        b.position.y = r * 0.5;
        const arm = new Group();
        arm.rotation.z = i * Math.PI / 2;
        arm.add(b);
        blades.add(arm);
    }
    hub.position.copy(at);
    hub.rotation.y = ry;
    hub.add(blades);
    root.add(hub);
    return { turn: d => { blades.rotation.z += d * speed; }, when };
}

function factory(root, m, spin) {
    const k = new Kit(root, m);
    const x0 = -5.05, x1 = -0.55, zf = 0.6, zb = -3, front = 2.15, back = 3.3;
    k.box(m.plinth, -2.8, 0, -1.2, 4.7, 0.12, 3.9);
    // walls under one roof slope that faces the viewer
    const side = new Shape();
    side.moveTo(-zf, 0.12);
    side.lineTo(-zb, 0.12);
    side.lineTo(-zb, back);
    side.lineTo(-zf, front);
    side.closePath();
    k.put(new ShapeGeometry(side), m.wall, x1, 0, 0, 0, Math.PI / 2).put(new ShapeGeometry(side), m.wall, x0, 0, 0, 0, Math.PI / 2);
    k.box(m.wall, -2.8, 0.12, zf - 0.05, 4.5, front - 0.12, 0.1).box(m.wall, -2.8, 0.12, zb + 0.05, 4.5, back - 0.12, 0.1);
    for (let i = 0; i < 23; i++) k.box(m.wall2, x0 + 0.1 + i * 0.195, 0.6, zf + 0.005, 0.05, front - 0.66, 0.03);
    const tilt = Math.atan2(back - front, zf - zb), len = Math.hypot(back - front, zf - zb);
    k.put(new BoxGeometry(4.8, 0.1, len + 0.35), m.wall2, -2.8, (front + back) / 2 + 0.05, (zf + zb) / 2, tilt);
    array(k, V(-2.8, front + 0.16, zf + 0.05), 6, 4, 4.6, len - 0.02, tilt);
    // shutter, windows, and a belt that carries boxes out while the machines run
    k.box(m.trim, -4.1, 0.12, zf + 0.02, 1.3, 1.32, 0.06).box(m.shutter, -4.1, 0.75, zf + 0.04, 1.16, 0.66, 0.06).box(m.dark, -4.1, 0.12, zf + 0.04, 1.16, 0.66, 0.04);
    windowOn(k, m.glassA, -2.55, 1.05, zf + 0.02, 1.1, 0.55);
    windowOn(k, m.glassB, -1.2, 1.05, zf + 0.02, 1.0, 0.55);
    windowOn(k, m.glassB, x1 + 0.01, 1.05, -0.5, 1.0, 0.55, true);
    k.box(m.dark, -4.1, 0.34, 1.35, 0.62, 0.08, 1.7, 0.03);
    [[-4.34, 0.8], [-3.86, 0.8], [-4.34, 2.05], [-3.86, 2.05]].forEach(p => k.box(m.steel, p[0], 0, p[1], 0.07, 0.36, 0.07));
    k.put(new CylinderGeometry(0.36, 0.36, 0.08, 28), m.trim, x1 + 0.03, 2.05, -2.05, 0, 0, Math.PI / 2);
    k.done();
    spin.push(fan(root, m, V(x1 + 0.09, 2.05, -2.05), 0.32, Math.PI / 2, 7, 'work'));
    const boxes = [0, 1, 2].map(() => {
        const b = new Mesh(new BoxGeometry(0.36, 0.3, 0.36), m.carton);
        b.castShadow = true;
        root.add(b);
        return b;
    });
    let run = 0;
    const place = () => boxes.forEach((b, i) => {
        const t = (run + i / 3) % 1;
        b.position.set(-4.1, 0.57, 0.62 + t * 1.42);
        b.scale.setScalar(Math.min(1, t * 9, (1 - t) * 9) || 0.001);
    });
    place();
    spin.push({ turn: d => { run = (run + d * 0.16) % 1; place(); }, when: 'work' });
}

// ── the equipment ────────────────────────────────────────────────────────────
const BACK = -1.15, MID = 2.5;                     // the two rows, front to back
const AT = { inverter: 1.3, board: 1.3, battery: 4.05, meter: 3.75, tower: 6.05 };

const BIG = 1.22;                                   // the equipment is drawn larger than life

function grown(root, x, z, s = BIG) {
    const g = new Group();
    g.position.set(x * (1 - s), 0, z * (1 - s));
    g.scale.setScalar(s);
    root.add(g);
    return g;
}

function equipment(root, m) {
    const out = {}, gInv = grown(root, AT.inverter, BACK), gMeter = grown(root, AT.meter, MID);
    let k = new Kit(gInv, m);
    // inverter: a white cabinet with a live waveform
    k.box(m.plinth, AT.inverter, 0, BACK, 1.75, 0.14, 0.95, 0.03).box(m.white, AT.inverter, 0.14, BACK, 1.5, 1.95, 0.62, 0.12);
    k.box(m.screen, AT.inverter, 1.02, BACK + 0.29, 1.18, 0.8, 0.06, 0.03);
    for (let i = 0; i < 4; i++) k.box(m.edge, AT.inverter + 0.16, 0.42 + i * 0.12, BACK + 0.3, 0.7, 0.045, 0.03);
    const wave = canvas(256, 128, (g, w, h) => {
        g.strokeStyle = '#FFC233';
        g.lineWidth = 15;
        g.beginPath();
        for (let x = -4; x <= w + 4; x += 4) g.lineTo(x, h / 2 - Math.sin(x / w * Math.PI * 4) * h * 0.34);
        g.stroke();
    });
    wave.wrapS = RepeatWrapping;
    out.wave = new Mesh(new PlaneGeometry(1.02, 0.62), new MeshBasicMaterial({ map: wave, transparent: true, toneMapped: false }));
    out.wave.position.set(AT.inverter, 1.42, BACK + 0.327);
    out.led = new Mesh(new CircleGeometry(0.105, 24), new MeshBasicMaterial({ color: '#35B36B', toneMapped: false }));
    out.led.position.set(AT.inverter - 0.47, 0.6, BACK + 0.32);
    k.done();
    gInv.add(out.wave, out.led);
    // main board: rows of breakers
    k = new Kit(grown(root, AT.board, MID), m);
    k.box(m.plinth, AT.board, 0, MID, 1.35, 0.1, 0.7, 0.03).box(m.white, AT.board, 0.1, MID, 1.12, 0.95, 0.44, 0.07).box(m.dark, AT.board, 0.42, MID + 0.21, 0.86, 0.44, 0.04, 0.02);
    for (let i = 0; i < 5; i++) k.box(m.white, AT.board - 0.32 + i * 0.16, 0.5, MID + 0.24, 0.095, 0.28, 0.04, 0.01);
    k.done();
    k = new Kit(gMeter, m);
    // net meter: a big display whose arrows point the way the units are counted
    k.box(m.plinth, AT.meter, 0, MID, 1.6, 0.1, 0.8, 0.03).box(m.white, AT.meter, 0.1, MID, 1.38, 1.62, 0.5, 0.13);
    k.box(m.trim, AT.meter, 0.84, MID + 0.235, 1.16, 0.72, 0.05, 0.03).box(m.lcd, AT.meter, 0.89, MID + 0.25, 1.06, 0.62, 0.05, 0.02);
    k.box(m.dark, AT.meter, 0.24, MID + 0.235, 1.0, 0.2, 0.05, 0.03);
    for (const x of [-0.3, 0, 0.3]) k.put(new CylinderGeometry(0.075, 0.075, 0.04, 18), m.trim, AT.meter + x, 0.62, MID + 0.26, Math.PI / 2);
    const chev = new Shape();
    [[-0.11, 0.21], [0.02, 0.21], [0.16, 0], [0.02, -0.21], [-0.11, -0.21], [0.03, 0]].forEach((p, i) => chev[i ? 'lineTo' : 'moveTo'](...p));
    out.arrows = new Group();
    out.chevrons = [-0.3, 0, 0.3].map(x => {
        const c = new Mesh(new ShapeGeometry(chev), m.ink.clone());
        c.position.x = x;
        out.arrows.add(c);
        return c;
    });
    out.arrows.position.set(AT.meter, 1.2, MID + 0.281);
    out.dash = new Mesh(new PlaneGeometry(0.5, 0.09), m.ink.clone());
    out.dash.position.copy(out.arrows.position);
    k.done();
    gMeter.add(out.arrows, out.dash);
    k = new Kit(grown(root, AT.tower, MID, 1.2), m);
    // grid: a lattice tower with its lines running on to the next one
    const T = V(AT.tower, 0, MID), leg = (x, z, y) => V(T.x + x * (0.52 - y * 0.082), y, T.z + z * (0.52 - y * 0.082));
    const H = [0.08, 1.2, 2.2, 3.05, 3.75, 4.35, 4.9];
    k.box(m.plinth, T.x, 0, T.z, 1.35, 0.08, 1.35, 0.03);
    [[1, 1], [1, -1], [-1, -1], [-1, 1]].forEach((c, i, all) => {
        const n = all[(i + 1) % 4];
        k.bar(m.tower, leg(c[0], c[1], 0), leg(c[0], c[1], 4.9), 0.045);
        for (let j = 0; j < H.length - 1; j++) {
            k.bar(m.tower, leg(c[0], c[1], H[j]), leg(n[0], n[1], H[j + 1]), 0.024).bar(m.tower, leg(n[0], n[1], H[j]), leg(c[0], c[1], H[j + 1]), 0.024);
        }
    });
    k.put(new ConeGeometry(0.15, 0.4, 4), m.tower, T.x, 5.05, T.z, 0, Math.PI / 4);
    [[3.35, 0.95], [4.25, 0.78]].forEach(([y, r]) => [1, -1].forEach(s => {
        const tip = V(T.x + s * r, y, T.z);
        k.bar(m.tower, V(T.x, y - 0.12, T.z), tip, 0.035).bar(m.tower, V(T.x, y + 0.26, T.z), tip, 0.03);
        k.bar(m.dark, tip, V(tip.x, y - 0.3, tip.z), 0.055);
        const far = V(tip.x + 5, y + 0.7, tip.z - 13), mid = tip.clone().lerp(far, 0.5);
        k.put(new TubeGeometry(new QuadraticBezierCurve3(V(tip.x, y - 0.3, tip.z), V(mid.x, y - 0.5, mid.z), far), 20, 0.022, 5), m.wire);
    }));
    k.done();

    // battery: a cabinet with its charge showing
    out.battery = grown(root, AT.battery, BACK);
    const b = new Kit(out.battery, m), bx = AT.battery;
    b.box(m.plinth, bx, 0, BACK, 1.6, 0.14, 0.95, 0.03).box(m.white, bx, 0.14, BACK, 1.36, 1.82, 0.66, 0.12).box(m.screen, bx, 0.36, BACK + 0.31, 0.98, 1.4, 0.06, 0.05);
    b.done();
    out.level = new Mesh(new BoxGeometry(0.84, 1, 0.04), m.charge);
    out.level.position.set(bx, 0, BACK + 0.345);
    out.battery.add(out.level);
    for (let i = 1; i < 4; i++) {
        const s = new Mesh(new BoxGeometry(0.86, 0.035, 0.05), m.screen);
        s.position.set(bx, 0.42 + i * 0.32, BACK + 0.346);
        out.battery.add(s);
    }
    const bolt = new Shape();
    [[0.08, 0.4], [-0.2, -0.06], [-0.02, -0.06], [-0.08, -0.4], [0.2, 0.08], [0.02, 0.08]].forEach((p, i) => bolt[i ? 'lineTo' : 'moveTo'](...p));
    out.bolt = new Mesh(new ShapeGeometry(bolt), m.bolt);
    out.bolt.position.set(bx, 1.06, BACK + 0.378);
    out.battery.add(out.bolt);
    return out;
}

function generator(root, m) {
    const body = new Group(), k = new Kit(body, m), x = 3.6, z = 6.1;
    k.box(m.black, x, 0.06, z, 2.05, 0.14, 0.95, 0.03).box(m.genset, x, 0.2, z, 1.85, 1.0, 0.82, 0.07).box(m.screen, x + 0.55, 0.62, z + 0.4, 0.5, 0.38, 0.05, 0.02);
    for (let i = 0; i < 6; i++) k.box(m.black, x - 0.7 + i * 0.14, 0.42, z + 0.4, 0.07, 0.56, 0.04);
    k.put(new CylinderGeometry(0.08, 0.08, 0.5, 14), m.black, x + 0.6, 1.42, z - 0.1);
    k.done();
    const puffs = [0, 1, 2, 3].map(() => {
        const p = new Mesh(new SphereGeometry(0.15, 14, 10), new MeshBasicMaterial({ color: '#8A94A0', transparent: true, opacity: 0, depthWrite: false }));
        p.visible = false;
        root.add(p);
        return p;
    });
    root.add(body);
    return { body, puffs, from: V(x + 0.6, 1.7, z - 0.1) };
}

// ── the cables ───────────────────────────────────────────────────────────────
const KIND = { solar: ['#FF9D00', '#B86200'], grid: ['#1C78D2', '#0A3F78'], battery: ['#1FA35B', '#0B5E32'], diesel: ['#DB5318', '#862C06'] };

function cablePath(p) {
    const path = new CurvePath();
    let from = p[0];
    for (let i = 1; i < p.length; i++) {
        if (i === p.length - 1) {
            path.add(new LineCurve3(from, p[i]));
            break;
        }
        const a = p[i].clone().sub(from), b = p[i + 1].clone().sub(p[i]);
        const r = Math.min(0.28, a.length() * 0.9, b.length() / 2);
        const s = p[i].clone().addScaledVector(a.normalize(), -r), e = p[i].clone().addScaledVector(b.normalize(), r);
        path.add(new LineCurve3(from, s));
        path.add(new QuadraticBezierCurve3(s, p[i], e));
        from = e;
    }
    return path;
}

class Flow {
    constructor(root, points, idle) {
        this.path = cablePath(points);
        this.len = this.path.getLength();
        this.path.arcLengthDivisions = 40;
        const seg = Math.round(this.len * 12);
        this.rest = new Mesh(new TubeGeometry(this.path, seg, 0.055, 10), idle);
        this.skin = std('#FFFFFF', 0.4, 0, { emissiveIntensity: 0.34, envMapIntensity: 0.35 });
        this.tube = new Mesh(new TubeGeometry(this.path, seg, 0.105, 12), this.skin);
        this.rest.castShadow = this.tube.castShadow = true;
        this.n = Math.max(2, Math.round(this.len / 0.95));
        this.head = std('#FFFFFF', 0.45, 0, { emissiveIntensity: 0.3, envMapIntensity: 0.35 });
        const cone = new ConeGeometry(0.235, 0.46, 20);
        this.heads = new InstancedMesh(cone, this.head, this.n);
        this.heads.frustumCulled = false;
        root.add(this.rest, this.tube, this.heads);
        this.phase = 0;
        this.o = new Object3D();
        this.set(0, 'solar', 1);
    }

    set(value, kind, share) {
        this.dir = Math.sign(Math.round(value * 1000));
        this.speed = 0.75 + share * 1.0;
        const on = this.dir !== 0;
        this.tube.visible = this.heads.visible = on;
        this.rest.visible = !on;
        const [c, d] = KIND[kind];
        this.skin.color.set(c);
        this.skin.emissive.set(c);
        this.head.color.set(d);
        this.head.emissive.set(d);
        const w = 0.85 + share * 0.3;
        this.w = w;
    }

    step(dt) {
        if (!this.dir) return;
        this.phase = (this.phase + dt * this.speed / this.len) % (1 / this.n);
        for (let i = 0; i < this.n; i++) {
            const u = i / this.n + this.phase, t = this.dir > 0 ? u : 1 - u;
            this.path.getPointAt(t, this.o.position);
            const way = this.path.getTangentAt(t).multiplyScalar(this.dir);
            this.o.quaternion.setFromUnitVectors(UP, way);
            this.o.scale.setScalar(this.w * Math.max(0.001, Math.min(1, u * this.len * 2.6, (1 - u) * this.len * 2.6)));
            this.o.updateMatrix();
            this.heads.setMatrixAt(i, this.o.matrix);
        }
        this.heads.instanceMatrix.needsUpdate = true;
    }
}

const G = 0.13;                                    // cables lie on the floor at this height
const ROUTES = {
    pv: s => s === 'home'
        ? [V(-0.6, 3.75, BACK), V(AT.inverter, 3.75, BACK), V(AT.inverter, 2.55, BACK)]
        : [V(-0.6, 2.95, BACK), V(-0.15, 2.95, BACK), V(-0.15, 3.65, BACK), V(AT.inverter, 3.65, BACK), V(AT.inverter, 2.55, BACK)],
    inv: () => [V(AT.inverter, G, BACK + 0.5), V(AT.inverter, G, MID - 0.3)],
    load: () => [V(AT.board - 0.68, 0.5, MID), V(0.05, 0.5, MID), V(0.05, G, MID), V(-2.0, G, MID), V(-2.0, G, 0.78), V(-2.0, 0.62, 0.78)],
    grid: () => [V(AT.board + 0.68, 0.5, MID), V(AT.tower, 0.5, MID), V(AT.tower, 5.0, MID)],
    batt: () => [V(AT.inverter + 0.9, 1.25, BACK), V(AT.battery - 0.82, 1.25, BACK)],
    dg: () => [V(2.6, G, 6.1), V(AT.board, G, 6.1), V(AT.board, G, MID + 0.35)]
};

// ── light through the day ────────────────────────────────────────────────────
const SKY = {
    noon: { top: '#CFE3F4', low: '#E3EAF0', sun: '#FFF6E6', power: 2.7, at: [6, 11, 7], env: 0.42, hemi: 0.4, orb: '#FFC23D', orbAt: [0.1, 0.88], cloud: 0, lamp: 0 },
    cloudy: { top: '#C3CBD4', low: '#D3D9DF', sun: '#FFFFFF', power: 0.75, at: [4, 12, 5], env: 0.62, hemi: 0.6, orb: '#F0D9A0', orbAt: [0.1, 0.88], cloud: 1, lamp: 0 },
    evening: { top: '#D6C2BC', low: '#E6D8CE', sun: '#FFB27A', power: 2.1, at: [-9, 4.6, 7], env: 0.42, hemi: 0.4, orb: '#FF9548', orbAt: [0.05, 0.6], cloud: 0, lamp: 0.75 },
    night: { top: '#0F1B35', low: '#2C3E5E', sun: '#8FB2F0', power: 0.75, at: [6, 10, 6], env: 0.17, hemi: 0.3, orb: '#E8EEF8', orbAt: [0.1, 0.88], cloud: 0, lamp: 1 }
};

const disc = (inner) => canvas(256, 256, (g, w) => {
    const r = g.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2);
    r.addColorStop(0, '#FFFFFF');
    r.addColorStop(inner, '#FFFFFF');
    r.addColorStop(inner + 0.03, 'rgba(255,255,255,0.34)');
    r.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = r;
    g.fillRect(0, 0, w, w);
});

function create(host) {
    let renderer;
    try {
        renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'low-power' });
    } catch (e) {
        return null;
    }
    let ratio = Math.min(window.devicePixelRatio || 1, 2);
    renderer.setPixelRatio(ratio);
    renderer.toneMapping = ACESFilmicToneMapping;
    renderer.toneMappingExposure = 0.86;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = PCFSoftShadowMap;
    renderer.shadowMap.autoUpdate = false;
    host.appendChild(renderer.domElement);

    const scene = new Scene(), m = palette();
    const pm = new PMREMGenerator(renderer);
    scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    pm.dispose();
    const cam = new PerspectiveCamera(20, 1, 1, 160);
    scene.add(cam);
    const sun = new DirectionalLight('#FFFFFF', 3);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -8, near: 1, far: 40 });
    sun.shadow.bias = -0.0004;
    sun.shadow.normalBias = 0.03;
    sun.shadow.radius = 5;
    const hemi = new HemisphereLight('#FFFFFF', '#C8CDD3', 0.5);
    scene.add(sun, sun.target, hemi);

    // the floor only catches shadows; the backdrop behind it is the page's own gradient
    const floor = new Mesh(new PlaneGeometry(60, 60), new ShadowMaterial({ opacity: 0.2 }));
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    scene.add(floor);

    const kits = { home: new Group(), business: new Group() }, spin = { home: [], business: [] };
    home(kits.home, m, spin.home);
    factory(kits.business, m, spin.business);
    const gear = new Group(), parts = equipment(gear, m), gen = generator(kits.business, m);
    const idle = std('#8E9BA9', 0.6);
    const flows = {};
    ['inv', 'load', 'grid', 'batt'].forEach(n => { flows[n] = new Flow(gear, ROUTES[n](), idle); });
    flows.dg = new Flow(kits.business, ROUTES.dg(), idle);
    const pv = { home: new Flow(kits.home, ROUTES.pv('home'), idle), business: new Flow(kits.business, ROUTES.pv('business'), idle) };
    scene.add(kits.home, kits.business, gear);

    // the sun or moon, a cloud, and the cross on a dead line; the first two sit still in the picture
    const orb = new Sprite(new SpriteMaterial({ map: disc(0.3), transparent: true, depthWrite: false, toneMapped: false }));
    const cloud = new Group(), white = std('#FFFFFF', 1, 0, { transparent: true, emissive: '#FFFFFF', emissiveIntensity: 0.25 });
    [[0, 0, 0.5], [0.52, -0.08, 0.4], [-0.5, -0.1, 0.38], [0.18, 0.24, 0.38], [0.92, -0.18, 0.27], [-0.88, -0.2, 0.25]].forEach(([x, y, r]) => {
        const s = new Mesh(new SphereGeometry(r, 24, 18), white);
        s.position.set(x, y, 0);
        cloud.add(s);
    });
    cam.add(orb, cloud);
    const cross = new Sprite(new SpriteMaterial({
        map: canvas(128, 128, (g) => {
            g.fillStyle = '#FFFFFF';
            g.beginPath(); g.arc(64, 64, 62, 0, 7); g.fill();
            g.fillStyle = '#C8352D';
            g.beginPath(); g.arc(64, 64, 53, 0, 7); g.fill();
            g.strokeStyle = '#FFFFFF'; g.lineWidth = 15; g.lineCap = 'round';
            g.beginPath(); g.moveTo(44, 44); g.lineTo(84, 84); g.moveTo(84, 44); g.lineTo(44, 84); g.stroke();
        }), depthTest: false, transparent: true, toneMapped: false
    }));
    cross.position.set(AT.tower, 3, MID);
    cross.scale.setScalar(1.15);
    cross.renderOrder = 9;
    gear.add(cross);

    // where each label hangs; energy-flow.js moves its tags here
    const spots = {
        solar: V(-2.8, 4.35, -2.4), inverter: V(AT.inverter + 0.2, 3.62, BACK), board: V(AT.board - 0.12, 0, MID + 0.6), meter: V(AT.meter, 0, MID + 0.75),
        battery: V(AT.battery + 0.35, 2.25, BACK), grid: V(AT.tower, 7.5, MID), load: V(-4.0, 0, 3.1), diesel: V(3.6, 0, 6.85)
    };
    const BOUNDS = {
        home: [V(-5.2, 0, 1), V(-4.9, 0, 4), V(6.9, 0, 3.6), V(-5.2, 4.3, -2.4), V(-0.4, 4.3, -2.4), V(7.05, 5.2, MID), V(AT.tower, 6.9, MID)],
        business: [V(-5.2, 0, 1), V(-4.9, 0, 4), V(4.6, 0, 6.8), V(6.9, 0, 3.6), V(-5.2, 3.5, -3), V(-0.4, 3.5, -3), V(7.05, 5.2, MID), V(AT.tower, 6.9, MID)]
    };
    const PITCH = 0.62, TURN = 0.2;
    let W = 1, H = 1, dist = 40, aim = V(0.5, 1.2, 1);

    function look(turn) {
        const d = V(Math.sin(turn) * Math.cos(PITCH), Math.sin(PITCH), Math.cos(turn) * Math.cos(PITCH));
        cam.position.copy(aim).addScaledVector(d, dist);
        cam.lookAt(aim);
        cam.updateMatrixWorld();
    }

    // Fit the whole model in the frame, whatever its shape, with room on top for the labels
    function fit() {
        W = host.clientWidth || 1;
        H = host.clientHeight || 1;
        renderer.setSize(W, H, false);
        cam.aspect = W / H;
        cam.updateProjectionMatrix();
        aim = V(0.5, 1.2, 1);
        dist = 40;
        const top = 1 - 2 * 46 / H, bottom = -1 + 2 * (segment === 'home' ? 30 : 44) / H, side = 0.985;
        for (let i = 0; i < 12; i++) {
            look(TURN);
            const p = BOUNDS[segment].map(v => v.clone().project(cam));
            const xs = p.map(q => q.x), ys = p.map(q => q.y);
            const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
            const half = Math.tan(cam.fov * Math.PI / 360) * dist;
            const e = cam.matrixWorld.elements;
            aim.addScaledVector(V(e[0], e[1], e[2]), (x0 + x1) / 2 * half * cam.aspect);
            aim.addScaledVector(V(e[4], e[5], e[6]), ((y0 + y1) / 2 - (top + bottom) / 2) * half);
            dist *= Math.max((x1 - x0) / (2 * side), (y1 - y0) / (top - bottom));
        }
    }

    // state now, state wanted
    const now = {}, goal = {}, tint = ['top', 'low', 'sun', 'orb'];
    let sc = null, segment = 'home', blend = 1, running = false, raf = 0, last = 0, clock = 0, slow = 0, frames = 0, rest = 0;
    let level = 0, working = 'all';

    function mix(k) {
        const a = blend >= 1 ? 1 : k;
        tint.forEach(n => now[n].lerp(goal[n], a));
        ['power', 'env', 'hemi', 'cloud', 'lamp', 'glowA', 'glowB'].forEach(n => { now[n] += (goal[n] - now[n]) * a; });
        now.at.lerp(goal.at, a);
        now.orbAt.lerp(goal.orbAt, a);
        level += (goal.level - level) * a;
        sun.color.copy(now.sun);
        sun.intensity = now.power;
        sun.position.copy(now.at).add(sun.target.position);
        scene.environmentIntensity = now.env;
        hemi.intensity = now.hemi;
        m.glassA.emissiveIntensity = now.glowA;
        m.glassB.emissiveIntensity = now.glowB;
        host.style.background = `linear-gradient(#${now.top.getHexString()}, #${now.low.getHexString()} 42%)`;
        orb.material.color.copy(now.orb);
        const z = -110, hh = Math.tan(cam.fov * Math.PI / 360) * 110, hw = hh * cam.aspect;
        orb.position.set((now.orbAt.x * 2 - 1) * hw, (now.orbAt.y * 2 - 1) * hh, z);
        orb.scale.setScalar(hw * 0.38);
        cloud.position.set(orb.position.x + hw * 0.09, orb.position.y - hw * 0.05, z + 1);
        cloud.scale.setScalar(hw * 0.12);
        white.opacity = now.cloud;
        cloud.visible = now.cloud > 0.02;
        const h = Math.max(0.02, level * 1.28);
        parts.level.scale.y = h;
        parts.level.position.y = 0.42 + h / 2;
        renderer.shadowMap.needsUpdate = true;
    }

    const tags = {};
    const p3 = V(0, 0, 0);
    function label() {
        Object.keys(tags).forEach(n => {
            p3.copy(spots[n]);
            if (n === 'solar' && segment === 'business') p3.y = 4;
            p3.project(cam);
            tags[n]((p3.x + 1) / 2 * W, (1 - p3.y) / 2 * H, W, H);
        });
    }

    function frame(t) {
        raf = 0;
        const raw = last ? (t - last) / 1000 : 0.016, dt = Math.min(0.05, raw);
        last = t;
        clock += dt;
        // a slow phone gets fewer pixels first, then a rest between frames so the page still scrolls smoothly
        if (running && ++frames > 5 && raw < 3) {
            slow = frames === 6 ? raw : slow * 0.85 + raw * 0.15;
            if (frames > 24 && slow > 0.034) {
                if (ratio > 1) {
                    ratio = Math.max(1, ratio - (slow > 0.08 ? 1 : 0.35));
                    renderer.setPixelRatio(ratio);
                    renderer.setSize(W, H, false);
                } else if (slow > 0.05) {
                    rest = Math.min(120, slow * 700);
                }
                frames = 0;
            }
        }
        if (blend < 1) {
            blend = Math.min(1, blend + dt / 1.1);
            mix(1 - Math.exp(-dt * 5.5));
        }
        if (sc) {
            const flow = still ? 0 : dt;
            Object.values(flows).forEach(f => f.step(flow));
            pv[segment].step(flow);
            if (!still) {
                spin[segment].forEach(s => { if (working === 'all' || (working === 'part' && s.when === 'work')) s.turn(dt); });
                parts.wave.material.map.offset.x -= dt * 0.35;
                parts.chevrons.forEach((c, i) => {
                    const q = sc.grid > 0 ? i : 2 - i;
                    c.material.opacity = 0.3 + 0.7 * Math.max(0, Math.cos((clock * 1.1 - q * 0.22) * Math.PI * 2));
                });
                if (sc.battery > 0) parts.bolt.scale.setScalar(1 + 0.1 * Math.sin(clock * 5));
                if (sc.diesel) {
                    gen.body.position.x = Math.sin(clock * 70) * 0.008;
                    gen.puffs.forEach((p, i) => {
                        const u = (clock * 0.45 + i / 4) % 1;
                        p.position.copy(gen.from).add(V(u * 0.5, u * 1.3, 0));
                        p.scale.setScalar(0.5 + u * 1.5);
                        p.material.opacity = 0.5 * (1 - u);
                    });
                }
            }
        }
        look(TURN + (still ? 0 : Math.sin(clock * 0.45) * 0.045));
        label();
        renderer.render(scene, cam);
        if (!running && blend >= 1) return;
        if (rest) setTimeout(ask, rest);
        else ask();
    }

    function ask() {
        if (!raf) raf = requestAnimationFrame(frame);
    }

    const api = {
        tags,
        show(seg, system, next, instant) {
            const first = !sc, moved = seg !== segment;
            segment = seg;
            if (moved) fit();
            sc = next;
            const s = SKY[next.sky], hybrid = system === 'hybrid', biz = seg === 'business';
            kits.home.visible = !biz;
            kits.business.visible = biz;
            parts.battery.visible = hybrid;
            tint.forEach(n => { goal[n] = new Color(s[n]); });
            goal.at = V(...s.at);
            goal.orbAt = V(s.orbAt[0], s.orbAt[1], 0);
            ['power', 'env', 'hemi', 'cloud', 'lamp'].forEach(n => { goal[n] = s[n]; });
            const L = next.lights, dayGlow = L === 'off' ? 0 : 0.12;
            goal.glowA = L === 'on' ? 1.5 : L === 'essential' ? 1.25 : L === 'idle' ? 0.35 : dayGlow;
            goal.glowB = L === 'on' ? 1.5 : 0;
            goal.level = (next.soc || 0) / 100;
            working = L === 'off' ? 'none' : L === 'idle' || L === 'essential' ? 'some' : 'all';
            if (biz && L === 'essential') working = 'part';

            // the cables. Grid and battery run outwards from the board, so exporting and charging go forwards
            const bat = next.battery || 0, dg = next.diesel || 0;
            const peak = Math.max(next.solar, next.load, Math.abs(next.grid), Math.abs(bat), dg, 0.001);
            const from = next.solar >= Math.max(-next.grid, -bat, dg) && next.solar > 0 ? 'solar' : dg > 0 ? 'diesel' : -bat >= -next.grid ? 'battery' : 'grid';
            const put = (f, v, kind) => f.set(v, kind, Math.abs(v) / peak);
            Object.values(pv).forEach(f => put(f, next.solar, 'solar'));
            put(flows.inv, next.solar - bat, next.solar >= -bat ? 'solar' : 'battery');
            put(flows.load, next.load, from);
            put(flows.grid, next.grid, 'grid');
            put(flows.batt, bat, 'battery');
            put(flows.dg, dg, 'diesel');
            if (!hybrid) flows.batt.rest.visible = false;

            const live = !next.inverterOff && (next.solar > 0 || bat !== 0);
            parts.wave.visible = live;
            parts.led.material.color.set(next.inverterOff ? '#D33A31' : live ? '#35B36B' : '#9AA6B3');
            parts.arrows.visible = next.grid !== 0;
            parts.arrows.rotation.z = next.grid < 0 ? Math.PI : 0;
            parts.chevrons.forEach(c => { c.material.opacity = 1; });
            parts.dash.visible = next.grid === 0;
            m.lcd.emissiveIntensity = next.gridDown ? 0 : 0.25;
            m.lcd.color.set(next.gridDown ? '#A9B3B5' : '#CFE3CB');
            cross.visible = !!next.gridDown;
            gen.puffs.forEach(p => { p.visible = !!dg; });
            parts.bolt.scale.setScalar(1);

            blend = first || instant || still ? 1 : 0;
            if (first) {
                Object.assign(now, goal);
                tint.forEach(n => { now[n] = goal[n].clone(); });
                now.at = goal.at.clone();
                now.orbAt = goal.orbAt.clone();
            }
            if (blend === 1) mix(1);
            ask();
        },
        // Put the labels in place now, without waiting for the next frame
        place() {
            label();
        },
        run(on) {
            running = on && !still;
            last = 0;
            frames = 0;
            if (on) ask();
        }
    };
    if ('ResizeObserver' in window) new ResizeObserver(() => { fit(); if (sc) { mix(0); ask(); } }).observe(host);
    fit();
    renderer.domElement.addEventListener('webglcontextrestored', ask);
    return api;
}

window.R2VFlow3D = create;

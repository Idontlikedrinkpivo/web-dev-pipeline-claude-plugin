#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check a Figma file against frontend-design → references/figma-system.md.

Two steps, because the file is read through the Figma MCP, not from here:

  figma_audit.py js [--file-key <key or URL>] [--screens <pageId,...>] [--components <pageId>]
      prints a read-only Plugin API script. The session passes it as `code` to `use_figma` and saves the JSON the
      call returns to a file of its own — ui-design → references/figma-check.md names it
      (pipeline-work/<version>/figma-<fileKey>/<run>/<pages>-<до|после>.json). Pages are found by name — every page starting with
      «✅ Экраны» and the page starting with «🧩» — unless given by id; an id the file does not have is refused.
      --file-key goes into the result when Figma does not give the file's own key.

  figma_audit.py check <file.json> [--register <frames-register.md>] [--library]
      the one report of the check, in Russian: the file and its pages (the Tokens page with its id), «Ошибки»
      (the run is not done), «Замечания», and a ready row of «Решения по контрасту» for every failing colour pair
      the owner has not settled.
      --register: the file's key must be the register's; its header line **Компоненты:** says which components
      must be there (without it — the core); a pair in its table «Решения по контрасту» is a note, not an error.
      --library: the file builds on a linked library, so its own variables, styles and components are not checked
      (figma-system.md, the head); the frames still are.

Exit: 0 — no errors, 1 — errors in the file, 2 — the result could not be read (or belongs to another file): read the
file again, nothing goes back to the builder.

The script changes nothing in Figma: it reads nodes, variables and styles and returns counts and a few samples per
finding. The answer is kept under the 48,000-byte limit of one use_figma call; what is cut is counted and named.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

BASE_ROLES = [
    "background", "foreground", "card", "card-foreground", "popover", "popover-foreground", "muted",
    "muted-foreground", "primary", "primary-foreground", "secondary", "secondary-foreground", "accent",
    "accent-foreground", "destructive", "destructive-foreground", "border", "input", "ring",
    "chart-1", "chart-2", "chart-3", "chart-4", "chart-5",
]
STATE_ROLES = [
    "primary-hover", "primary-active", "secondary-hover", "secondary-active", "accent-hover",
    "destructive-hover", "destructive-active",
]
STATUS_ROLES = [
    "destructive-muted", "success", "success-muted", "warning", "warning-muted", "info", "info-muted",
    "border-strong", "overlay", "shadow-sm", "shadow-md", "shadow-lg",
]
ROLES = BASE_ROLES + STATE_ROLES + STATUS_ROLES

BUTTON_VARIANTS = ["default", "secondary", "outline", "ghost", "destructive", "destructive-outline", "link"]
BUTTON_STATES = ["default", "hover", "pressed", "focus", "disabled", "loading"]
BUTTON_SIZES = ["sm", "lg", "icon"]   # beside md, which carries the whole variant × state grid

CORE = ["Button", "Input", "Field", "Dialog", "Icon"]
CLICKABLE = ["default", "hover", "pressed", "focus", "disabled"]
FIELD = ["default", "hover", "focus", "error", "disabled", "readonly"]
PICKER = ["default", "hover", "focus", "open", "error", "disabled"]   # it opens a list and has no read-only look
# component → (states, the property that marks the chosen one, its values); figma-system.md §4. A component not here
# (Badge, Card, Table, the product's own) only has to exist: it may have no states at all.
KINDS = {
    "input": (FIELD, (), ()), "textarea": (FIELD, (), ()), "select": (PICKER, (), ()), "combobox": (PICKER, (), ()),
    "checkbox": (CLICKABLE, ("checked",), ("false", "true", "indeterminate")),
    "radio": (CLICKABLE, ("checked", "selected"), ("false", "true")),
    "switch": (CLICKABLE, ("checked", "selected"), ("false", "true")),
    "tab": (CLICKABLE, ("selected", "current"), ("false", "true")),
    "nav item": (CLICKABLE, ("current",), ("false", "true")),
    "menu item": (CLICKABLE, (), ()),
}
ALIASES = {"button": ("кнопка",), "input": ("поле ввода",), "field": ("поле",), "dialog": ("диалог",), "tab": ("tabs",)}
PARTS = {"table": "table "}   # drawn as parts: «Table row», «Table header cell»
SWAPS = {"field": "control", "dialog": "content"}
SAMPLES = 4   # per finding; the report prints three

JS = r"""
const SCREEN_IDS = __SCREENS__;
const COMPONENT_ID = __COMPONENTS__;
const GIVEN_KEY = __FILE_KEY__;
const ROLES = __ROLES__;
const KNOWN = __KNOWN__;
const LIMIT = 40000;
const pages = figma.root.children;
const byPageId = id => { const p = pages.find(x => x.id === id); if (!p) throw new Error('страница не найдена: ' + id + ' — есть: ' + pages.map(x => x.id + ' ' + x.name).join(', ').slice(0, 1500)); return p; };
const screenPages = SCREEN_IDS ? SCREEN_IDS.map(byPageId) : pages.filter(p => p.name.trim().startsWith('✅ Экраны'));
const compPage = COMPONENT_ID ? byPageId(COMPONENT_ID) : pages.find(p => p.name.trim().startsWith('🧩'));
let ownKey = null;
try { ownKey = figma.fileKey || null; } catch (e) { ownKey = null; }
const ref = p => p ? {id: p.id, name: p.name} : null;
const tokens = pages.find(p => /^[^a-zа-яё]*tokens/i.test(p.name));
const out = {format: 2, fileKey: ownKey || GIVEN_KEY, fileKeySource: ownKey ? 'file' : GIVEN_KEY ? 'given' : null, givenKey: GIVEN_KEY,
  fileName: figma.root.name, checked: {screens: screenPages.map(ref), components: ref(compPage)}, cut: {},
  pages: pages.map(p => p.name), tokensPage: tokens ? tokens.name : null, tokensPageId: tokens ? tokens.id : null,
  collections: [], floats: [], textStyles: [], effectStyles: [], focusRing: [], contrast: null, components: null, screens: null, otherStray: []};
// only whether a style or a step is there matters for floats, textStyles and effectStyles; every other list has a cap, and what does not fit is counted in out.cut — never dropped silently
const cap = (list, keep, what) => { if (list.length > keep) out.cut[what] = (out.cut[what] || 0) + list.length - keep; return list.slice(0, keep); };

// ---- variables, styles, contrast
const vars = new Map(), colls = new Map(), varColl = {};
const variable = async id => { if (!vars.has(id)) vars.set(id, await figma.variables.getVariableByIdAsync(id)); return vars.get(id); };
const cols = await figma.variables.getLocalVariableCollectionsAsync();
for (const c of cols) colls.set(c.id, c);
const collection = async id => { if (!colls.has(id)) colls.set(id, await figma.variables.getVariableCollectionByIdAsync(id)); return colls.get(id); };
const colors = new Map();
for (const c of cols) {
  const o = {name: c.name, modes: c.modes.map(m => m.name), colors: 0, floats: 0, aliasColors: 0, hexColors: 0,
    visibleColors: 0, names: []};
  const mine = new Map();
  for (const id of c.variableIds) {
    const v = await variable(id);
    if (!v) continue;
    varColl[v.id] = c.name;
    if (v.resolvedType === 'COLOR') {
      o.colors++;
      mine.set(v.name, v);
      const vals = Object.values(v.valuesByMode);
      if (vals.every(x => x && x.type === 'VARIABLE_ALIAS')) o.aliasColors++; else o.hexColors++;
      if (v.scopes.length) o.visibleColors++;
      if (ROLES.includes(v.name)) o.names.push(v.name);
    } else if (v.resolvedType === 'FLOAT') {
      o.floats++;
      if (/^(space|radius)\//.test(v.name)) out.floats.push(v.name);
    }
  }
  if (/primitive/i.test(c.name)) o.names = [];
  colors.set(c, mine);
  out.collections.push(o);
}
out.collections = cap(out.collections, 40, 'коллекций переменных');
out.floats = [...out.floats.filter(n => n.startsWith('space/')).slice(0, 30), ...out.floats.filter(n => n.startsWith('radius/')).slice(0, 30)];
const first = (names, re) => [...names.filter(n => re.test(n)), ...names.filter(n => !re.test(n))];
out.textStyles = first((await figma.getLocalTextStylesAsync()).map(s => s.name), /^text-/).slice(0, 60);
const effectStyles = await figma.getLocalEffectStylesAsync();
out.effectStyles = first(effectStyles.map(s => s.name), /^(shadow\/(sm|md|lg)|focus\/ring)$/).slice(0, 30);
const ring = effectStyles.find(s => 'focus/ring' === s.name);
for (const e of ring ? ring.effects.slice(0, 6) : []) {
  if (e.visible === false) continue;
  const bound = e.boundVariables && e.boundVariables.color ? await variable(e.boundVariables.color.id) : null;
  out.focusRing.push(e.type === 'DROP_SHADOW' ? {role: bound ? bound.name : null, spread: e.spread || 0, blur: e.radius, x: e.offset.x, y: e.offset.y} : {role: e.type});
}

// a colour is [r, g, b, a] in bytes, as its hex is written: the same hex always gives the same number
const bytes = c => [c.r, c.g, c.b, c.a === undefined ? 1 : c.a].map(x => Math.round(x * 255));
const hexOf = c => '#' + (c[3] === 255 ? c.slice(0, 3) : c).map(x => x.toString(16).padStart(2, '0')).join('').toUpperCase();
const lum = c => { const [r, g, b] = c.map(x => { x /= 255; return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
const ratioOf = (fg, bg) => {
  const a = fg[3] / 255, seen = [0, 1, 2].map(i => a * fg[i] + (1 - a) * bg[i]);
  const x = lum(seen), y = lum(bg.slice(0, 3));
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
};
const down = x => Math.floor(x * 100 + 1e-9) / 100;   // 4.497 is shown as 4.49, never as a passing 4.5
// role → role → primitive, down to the colour; each collection answers in its mode of the same name, else its default
async function resolve(start, mode) {
  const seen = new Set();
  let v = start;
  while (v) {
    if (seen.has(v.id)) return {why: 'ссылки идут по кругу'};
    seen.add(v.id);
    const c = await collection(v.variableCollectionId);
    if (!c) return {why: 'нет коллекции переменной ' + v.name};
    const m = c.modes.find(x => mode === x.name);
    const value = v.valuesByMode[m ? m.modeId : c.defaultModeId];
    if (value && value.type === 'VARIABLE_ALIAS') { v = await variable(value.id); continue; }
    if (value && typeof value.r === 'number') return {v, c: bytes(value)};
    return {why: 'у ' + v.name + ' нет цвета в режиме ' + mode};
  }
  return {why: 'ссылка на удалённую переменную'};
}
// the table of figma-system.md §2
function pairsOf(names) {
  const list = [], add = (fg, bg, min) => { if (names.has(fg) && names.has(bg) && !list.some(p => p.fg === fg && p.bg === bg)) list.push({fg, bg, min}); };
  for (const name of names.keys()) if (name.endsWith('-foreground')) for (const s of ['', '-hover', '-active']) add(name, name.slice(0, -11) + s, 4.5);
  for (const bg of ['background', 'card', 'muted']) {
    for (const fg of ['foreground', 'muted-foreground']) add(fg, bg, 4.5);
    for (const fg of ['input', 'border-strong', 'ring']) add(fg, bg, 3);
  }
  for (const s of ['success', 'warning', 'info', 'destructive']) { add(s, 'card', 4.5); add(s, s + '-muted', 4.5); }
  return list;
}
const base = name => name.replace(/-(hover|active)$/, '');
const filled = (name, c) => /^(primary|destructive)$/.test(base(name)) || Math.max(c[0], c[1], c[2]) - Math.min(c[0], c[1], c[2]) >= 64;
const semantic = cols.find(c => /semantic/i.test(c.name)) || cols.find(c => colors.get(c).has('background') && colors.get(c).has('foreground'));
if (semantic) {
  const names = colors.get(semantic), pairs = pairsOf(names), con = out.contrast = {checked: 0, bad: [], unknown: [], alpha: []};
  for (const {name: mode} of semantic.modes) {
    const got = {};
    for (const n of new Set(pairs.flatMap(p => [p.fg, p.bg]))) {
      got[n] = await resolve(names.get(n), mode);
      if (!got[n].c) con.unknown.push(mode + ': ' + n + ' — ' + got[n].why);
    }
    const known = pairs.filter(p => got[p.fg].c && got[p.bg].c && got[p.bg].c[3] === 255);
    for (const p of pairs) if (got[p.fg].c && got[p.bg].c && got[p.bg].c[3] < 255) con.alpha.push(mode + ': ' + p.fg + ' на ' + p.bg + ' ' + hexOf(got[p.bg].c));
    // the nearest step of the role's own ramp that passes in every pair the role takes part in. Its rest, hover and pressed
    // looks move together when they have to: each keeps a step of its own, in the order they had
    const stepFor = async role => {
      const at = got[role].v, m = /^(.+)\/(\d+)$/.exec(at.name);
      if (!m) return {why: names.get(role) === at ? 'цвет ' + role + ' задан кодом, шкалы у него нет' : role + ' ссылается на ' + at.name + ' — это не шаг шкалы'};
      const steps = [];
      for (const v of colors.get(colls.get(at.variableCollectionId)) ? colors.get(colls.get(at.variableCollectionId)).values() : []) {
        const s = /^(.+)\/(\d+)$/.exec(v.name);
        if (s && s[1] === m[1]) steps.push({v, n: +s[2], c: (await resolve(v, mode)).c});
      }
      steps.sort((a, b) => a.n - b.n);
      const family = [];
      for (const n of ['', '-hover', '-active'].map(s => base(role) + s)) {
        const g = got[n] || (names.has(n) ? await resolve(names.get(n), mode) : {}), here = g.c ? steps.findIndex(s => s.v.id === g.v.id) : -1;
        if (here < 0) continue;
        const mine = known.filter(p => p.fg === n || p.bg === n), ok = steps.map((s, i) => i).filter(i => {
          const c = steps[i].c;
          return c && !(c[3] < 255 && mine.some(p => p.bg === n)) && mine.every(p => ratioOf(p.fg === n ? c : got[p.fg].c, p.bg === n ? c : got[p.bg].c) >= p.min);
        });
        family.push({n, here, ok, fine: ok.includes(here)});
      }
      const self = family.findIndex(f => f.n === role), near = (list, here) => [...list].sort((a, b) => Math.abs(a - here) - Math.abs(b - here))[0];
      if (self < 0) return {why: 'шкала ' + m[1] + ' не в этом файле, её шаги отсюда не видны'};
      if (!family[self].ok.length) return {why: 'в шкале ' + m[1] + ' нет шага, с которым ' + role + ' проходит во всех своих парах'};
      let best = null;
      const walk = picks => {
        const k = picks.length;
        if (k === family.length) {
          const drag = family.filter((f, i) => f.fine && picks[i] !== f.here).length, far = family.reduce((s, f, i) => s + Math.abs(picks[i] - f.here), 0);
          if (!best || drag < best.drag || (drag === best.drag && far < best.far)) best = {picks, drag, far};
          return;
        }
        for (const i of family[k].ok) if (picks.every((x, j) => Math.sign(i - x) === Math.sign(family[k].here - family[j].here))) walk([...picks, i]);
      };
      walk([]);
      const to = i => ({step: steps[i].v.name, c: steps[i].c});
      if (best) return {role, ...to(best.picks[self]), drag: best.drag, also: family.map((f, i) => ({role: f.n, ...to(best.picks[i])})).filter((x, i) => i !== self && best.picks[i] !== family[i].here)};
      // the ramp is too short to keep them apart: each goes to its own nearest step, and the looks that merge are named
      const alone = family.map(f => f.fine || !f.ok.length ? f.here : near(f.ok, f.here)), me = family[self];
      return {role, ...to(alone[self]), drag: 9, also: [],
        same: family.filter((f, i) => i !== self && Math.sign(alone[i] - alone[self]) !== Math.sign(f.here - me.here)).map(f => f.n)};
    };
    for (const p of known) {
      con.checked++;
      const fg = got[p.fg].c, bg = got[p.bg].c, r = ratioOf(fg, bg);
      if (r >= p.min) continue;
      // what moves: the text or the line; under its own X-foreground a filled surface moves (§2: white text cannot get lighter)
      const own = p.fg === base(p.bg) + '-foreground' && !['background', 'card', 'popover', 'muted'].includes(p.bg);
      const order = own ? (filled(p.bg, bg) ? [p.bg, p.fg] : [p.fg, p.bg]) : p.bg === p.fg + '-muted' ? [p.fg, p.bg] : [p.fg];
      // the first of them that moves nothing readable along; when both would, the one that moves less
      let fix = null; const why = [];
      for (const role of order) { const s = await stepFor(role); if (!s.step) why.push(s.why); else if (!fix || s.drag < fix.drag) fix = s; }
      con.bad.push({mode, fg: p.fg, bg: p.bg, fgHex: hexOf(fg), bgHex: hexOf(bg), ratio: down(r), min: p.min,
        fix: fix && {role: fix.role, step: fix.step, hex: hexOf(fix.c), ratio: down(fix.role === p.fg ? ratioOf(fix.c, bg) : ratioOf(fg, fix.c)),
          also: fix.also.map(x => ({role: x.role, step: x.step, hex: hexOf(x.c)})), ...(fix.same && fix.same.length ? {same: fix.same} : {})},
        ...(fix ? {} : {why: why.join('; ')})});
    }
  }
  con.bad = cap(con.bad, 60, 'пар с плохим контрастом');
  con.unknown = cap(con.unknown, 20, 'ролей без посчитанного цвета');
  con.alpha = cap(con.alpha, 20, 'пар на полупрозрачном фоне');
}

// ---- nodes
const SHAPES = ['VECTOR', 'ELLIPSE', 'RECTANGLE', 'LINE', 'BOOLEAN_OPERATION', 'POLYGON', 'STAR'];
const DEFAULT = /^(Frame|Rectangle|Ellipse|Group|Vector|Text|Line|Polygon|Star|Union|Subtract|Intersect|Exclude|Component|Instance)( \d+)?$/;
const shapesOnly = n => 'children' in n && n.children.length > 0 && n.children.every(c => SHAPES.includes(c.type));
const isPrim = id => /primitive/i.test(varColl[id] || '');
const path = n => { const a = []; let c = n; while (c && c.type !== 'PAGE' && a.length < 4) { a.unshift(c.name); c = c.parent; } return a.join(' › ').slice(0, 160); };
// a layer whose fills differ inside it: a text by its styled segments, a vector by its regions; null — nothing to read them from
function mixedFills(n) {
  if (n.type === 'TEXT') return n.getStyledTextSegments(['fills']).flatMap(s => s.fills);
  const regions = n.vectorNetwork && n.vectorNetwork.regions;
  return regions && regions.length && regions.every(r => Array.isArray(r.fills)) ? regions.flatMap(r => r.fills) : null;
}
function audit(n, acc, ctx) {
  const glyph = ctx.glyph || /^(Icon|Palette glyph)\//.test(n.name) || shapesOnly(n);
  const canvas = ctx.canvas || /^(холст|canvas)/i.test(n.name);
  if (DEFAULT.test(n.name) && !(glyph && SHAPES.concat(['GROUP']).includes(n.type))) acc.add('defaultNames', n);
  if (ctx.screen && n.visible === false) acc.add('hidden', n);
  if ('fills' in n && !['SECTION', 'COMPONENT_SET'].includes(n.type)) {
    const mixed = figma.mixed === n.fills, fills = mixed ? mixedFills(n) : n.fills, kinds = [];
    if (mixed && !fills) acc.add('mixedFill', n);
    for (const f of Array.isArray(fills) ? fills : []) {
      if (f.type !== 'SOLID' || f.visible === false) continue;
      acc.c.fills++;
      const b = f.boundVariables && f.boundVariables.color;
      if (!b) kinds.push('hexFill'); else if (isPrim(b.id)) kinds.push('primitiveFill');
    }
    for (const k of mixed ? new Set(kinds) : kinds) acc.add(k, n);   // one mixed layer is one finding, however many pieces it has
  }
  if ('strokes' in n && Array.isArray(n.strokes) && !['SECTION', 'COMPONENT_SET'].includes(n.type)) for (const f of n.strokes) {
    if (f.type !== 'SOLID' || f.visible === false) continue;
    acc.c.strokes++;
    const b = f.boundVariables && f.boundVariables.color;
    if (!b) acc.add('hexStroke', n); else if (isPrim(b.id)) acc.add('primitiveStroke', n);
  }
  if (n.type === 'TEXT') {
    acc.c.texts++;
    const bare = figma.mixed === n.textStyleId ? n.getStyledTextSegments(['textStyleId']).some(s => !s.textStyleId) : !n.textStyleId;
    if (bare) acc.add(canvas ? 'unstyledCanvasText' : 'unstyledText', n);
  }
  if ('effects' in n && n.effects.length && !n.effectStyleId) acc.add('effectNoStyle', n);
  const bv = n.boundVariables || {};
  if (['FRAME', 'COMPONENT'].includes(n.type)) {
    acc.c.frames++;
    if (n.layoutMode === 'NONE') { if (!glyph && !canvas && n.children.length) acc.add('nonAL', n); }
    else if (['paddingLeft', 'paddingRight', 'paddingTop', 'paddingBottom', 'itemSpacing'].some(k => n[k] > 0 && !bv[k])) acc.add('unboundSpace', n);
  }
  if (['FRAME', 'COMPONENT', 'RECTANGLE'].includes(n.type) && typeof n.cornerRadius === 'number' && n.cornerRadius > 0 && !bv.topLeftRadius && !glyph && !canvas) acc.add('unboundRadius', n);
  if (n.type === 'INSTANCE') { acc.c.instances++; if (!ctx.open) return; }   // its layers are the component's
  if ('children' in n) for (const c of n.children) audit(c, acc, {screen: ctx.screen && !ctx.open, glyph, canvas});
}
function makeAcc() {
  const acc = {c: {fills: 0, strokes: 0, texts: 0, frames: 0, instances: 0}, k: {}, s: {}};
  acc.add = (key, n) => { acc.k[key] = (acc.k[key] || 0) + 1; const s = acc.s[key] = acc.s[key] || []; if (s.length < __SAMPLES__) s.push(path(n)); };
  return acc;
}
const label = n => (n.type + ' ' + n.name).slice(0, 80);
// what lies on a page or in a section, sections inside sections opened
const inside = list => list.flatMap(n => n.type === 'SECTION' ? inside(n.children) : [n]);
const stray = page => page.children.filter(n => n.type !== 'SECTION').map(label);
if (compPage) {
  await compPage.loadAsync();
  const comp = {page: compPage.name, sets: [], singles: 0, singleNames: [], singleSwaps: {}, singlesNoDesc: [], icons: 0,
    stray: cap(stray(compPage), 10, 'слоёв вне разделов'), perSet: {}};
  const described = o => !!(o.description && o.description.trim());
  const swapsOf = o => Object.entries(o.componentPropertyDefinitions || {}).filter(([, d]) => d.type === 'INSTANCE_SWAP').map(([k]) => k.split('#')[0]).slice(0, 12);
  const collect = o => {
    if (o.type === 'COMPONENT_SET') {
      let defs;
      try { defs = o.componentPropertyDefinitions; } catch (e) { comp.sets.push({n: o.name, axes: {}, swaps: [], desc: true, broken: true}); return; }
      const axes = {};
      for (const [k, d] of Object.entries(defs)) if (d.type === 'VARIANT') axes[k.split('#')[0]] = d.variantOptions;
      const set = {n: o.name, axes, swaps: swapsOf(o), desc: described(o)};
      if (/^(button|кнопка)$/i.test(o.name.trim())) {
        // size → variant → states really drawn; a set with no size axis is all md
        set.combos = {};
        for (const c of o.children) {
          const v = {};
          for (const [k, x] of Object.entries(c.variantProperties || {})) v[k.trim().toLowerCase()] = String(x).trim().toLowerCase();
          const bySize = set.combos[v.size || 'md'] = set.combos[v.size || 'md'] || {};
          const states = bySize[v.variant || 'default'] = bySize[v.variant || 'default'] || [];
          if (!states.includes(v.state || 'default')) states.push(v.state || 'default');
        }
      }
      comp.sets.push(set);
    } else if (o.type === 'COMPONENT') {
      if (/^Icon\//.test(o.name)) { comp.icons++; return; }
      comp.singles++;
      comp.singleNames.push(o.name.slice(0, 80));
      if (/^(field|поле|dialog|диалог)$/i.test(o.name.trim())) comp.singleSwaps[o.name] = swapsOf(o);
      if (!described(o)) comp.singlesNoDesc.push(o.name.slice(0, 80));
    } else if (['FRAME', 'GROUP'].includes(o.type)) o.children.forEach(collect);
  };
  const perSet = [];
  for (const o of inside(compPage.children)) {
    collect(o);
    const acc = makeAcc();
    audit(o, acc, {screen: false, glyph: false, canvas: false});
    if (Object.keys(acc.k).length) perSet.push([o.name.slice(0, 80), acc.k]);
  }
  const top = s => KNOWN.includes((s.n || s).trim().toLowerCase()) ? 0 : 1;   // the names the check asks for never fall off the end
  comp.sets = cap(comp.sets.sort((a, b) => top(a) - top(b)), 120, 'наборов компонентов');
  for (const s of comp.sets) for (const k of Object.keys(s.axes)) if (!/^(variant|size|state|checked|selected|current)$/i.test(k)) s.axes[k] = s.axes[k].slice(0, 6);   // an axis nobody checks
  comp.singleNames = cap(comp.singleNames.sort((a, b) => top(a) - top(b)), 150, 'одиночных компонентов');
  comp.singlesNoDesc = cap(comp.singlesNoDesc, 20, 'компонентов без описания');
  comp.perSet = Object.fromEntries(cap(perSet, 60, 'замечаний по компонентам'));
  out.components = comp;
}
if (screenPages.length) {
  const acc = makeAcc();
  const scr = {pages: [], screenFrames: 0, stray: []};
  for (const p of screenPages) {
    await p.loadAsync();
    scr.pages.push(p.name);
    scr.stray.push(...stray(p));
    // a layer outside a section is read like any other; a lone arrow or note is read too, but is not a screen
    for (const f of inside(p.children)) {
      if (['FRAME', 'INSTANCE', 'COMPONENT'].includes(f.type)) scr.screenFrames++;
      // a whole screen that is an instance is opened: nothing else reads it; a library's own is only named
      let open = f.type === 'INSTANCE';
      if (open) { const main = await f.getMainComponentAsync(); if (main && main.remote) { open = false; acc.add('libraryScreen', f); } }
      audit(f, acc, {screen: true, glyph: false, canvas: false, open});
    }
  }
  scr.stray = cap(scr.stray, 10, 'слоёв вне разделов');
  scr.counts = acc.c; scr.findings = acc.k; scr.samples = acc.s;
  out.screens = scr;
}
// the plugin's own other pages: only whether their frames lie in sections; a page of the file's own order is not looked at
for (const p of pages) {
  if (!/^(📄 Обложка|🎨 Направления|🎨 Tokens|🗄 Архив)/.test(p.name.trim()) || screenPages.includes(p) || p === compPage) continue;
  await p.loadAsync();
  const names = stray(p);
  if (names.length) out.otherStray.push({page: p.name, n: names.length, names: names.slice(0, 3)});
}
out.pages = cap(out.pages, 60, 'страниц в перечне');

// ---- the answer has to fit one call: the least needed lists go first
const size = () => { let n = 0; for (const ch of JSON.stringify(out)) { const c = ch.codePointAt(0); n += c < 128 ? (ch === '"' || ch === '\\' ? 2 : 1) : c < 2048 ? 2 : c < 65536 ? 3 : 4; } return n; };
const shrink = [
  () => { if (out.screens) for (const k of Object.keys(out.screens.samples)) out.screens.samples[k] = cap(out.screens.samples[k], 1, 'примеров слоёв'); },
  () => { if (out.components) out.components.perSet = Object.fromEntries(cap(Object.entries(out.components.perSet), 15, 'замечаний по компонентам')); },
  () => { out.pages = cap(out.pages, 10, 'страниц в перечне'); if (out.components) out.components.singlesNoDesc = cap(out.components.singlesNoDesc, 5, 'компонентов без описания'); },
  () => { if (out.components) out.components.singleNames = cap(out.components.singleNames, 40, 'одиночных компонентов'); },
  () => { if (out.contrast) out.contrast.bad = cap(out.contrast.bad, 25, 'пар с плохим контрастом'); },
  () => { if (out.components) out.components.sets = cap(out.components.sets, 50, 'наборов компонентов'); },
];
for (const step of shrink) if (size() > LIMIT) step();
return JSON.stringify(out);
"""


class Unread(Exception):
    """The result is not a reading of this file: nothing in it may be judged."""


def _usage(text: str) -> SystemExit:
    print(text, file=sys.stderr)
    return SystemExit(2)


def _options(argv: list[str], valued: tuple[str, ...], flags: tuple[str, ...] = ()) -> tuple[list[str], dict]:
    rest, opts, it = [], {}, iter(argv)
    for a in it:
        if a in valued:
            opts[a] = next(it, None)
            if not opts[a] or opts[a].startswith("--"):
                raise _usage(f"у {a} нет значения")
        elif a in flags:
            opts[a] = True
        elif a.startswith("--"):
            raise _usage(f"неизвестный аргумент: {a}")
        else:
            rest.append(a)
    return rest, opts


def _page_id(value: str) -> str:
    if not re.fullmatch(r"\d+[:-]\d+", value.strip()):
        raise _usage(f"не id страницы Figma: {value} (нужен вид 12:34)")
    return value.strip().replace("-", ":")


def _keys(text: str) -> set[str]:
    """The file keys a Figma line or URL names; for a branch URL — the branch's too."""
    keys = set(re.findall(r"fileKey\s*[:=]?\s*`?([A-Za-z0-9]+)", text))
    for m in re.finditer(r"figma\.com/(?:design|file|proto)/([A-Za-z0-9]+)(?:/branch/([A-Za-z0-9]+))?", text):
        keys |= {k for k in m.groups() if k}
    return keys


def js(argv: list[str]) -> str:
    rest, opts = _options(argv, ("--screens", "--components", "--file-key"))
    if rest:
        raise _usage(f"неизвестный аргумент: {rest[0]}")
    screens, components, key = (opts.get(k) for k in ("--screens", "--components", "--file-key"))
    if key:
        m = re.search(r"/branch/([A-Za-z0-9]+)", key)
        key = m.group(1) if m else next(iter(_keys(key)), key)
        if not re.fullmatch(r"[A-Za-z0-9]+", key):
            raise _usage(f"не ключ файла Figma: {key}")
    known = {*KINDS, *(c.lower() for c in CORE), *(a for names in ALIASES.values() for a in names)}
    for name, value in (("__SCREENS__", [_page_id(x) for x in screens.split(",") if x.strip()] if screens else None),
                        ("__COMPONENTS__", _page_id(components) if components else None), ("__FILE_KEY__", key),
                        ("__ROLES__", ROLES), ("__KNOWN__", sorted(known)), ("__SAMPLES__", SAMPLES)):
        opts[name] = json.dumps(value, ensure_ascii=False)
    # the session retypes this text into `use_figma`, so the indents and the comments stay here
    code = re.sub(r"^\s+|^//.*\n|   // .*$", "", re.sub(r"^\s+", "", JS, flags=re.M), flags=re.M)
    return re.sub(r"__[A-Z_]+__", lambda m: opts[m.group(0)], code).strip()


# ---- the frames register ---------------------------------------------------------------------------------------------
COLUMNS = {"file": "файл", "mode": "режим", "fg": "роль", "fgHex": "цвет", "bg": "фон", "bgHex": "цвет фона", "min": "порог",
           "reason": "причина", "date": "дата"}
TABLE = ("## Решения по контрасту\n\n| Файл | Режим | Роль | Цвет | Фон | Цвет фона | Порог | Причина | Дата |\n"
         "|---|---|---|---|---|---|---|---|---|")


def _hex(text: str) -> str:
    h = text.strip().lstrip("#").upper()
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h)
    return "#" + (h[:6] if len(h) == 8 and h.endswith("FF") else h)


def _number(text: str) -> float | None:
    m = re.match(r"\s*(\d+(?:[.,]\d+)?)", text)
    return float(m.group(1).replace(",", ".")) if m else None


def _cells(line: str) -> list[str]:
    return [c.strip().strip("`*").strip() for c in re.split(r"(?<!\\)\|", re.sub(r"^\||(?<!\\)\|$", "", line.strip()))]


def _header(text: str, name: str) -> str | None:
    """A header line's value «- **Имя:** …» with its continuation lines, or None."""
    m = re.search(rf"^[ \t]*[-*]?[ \t]*\*\*{name}(?::\*\*|\*\*[ \t]*:)(.*(?:\n[ \t]+\S.*)*)", text, re.M | re.I)
    return m.group(1) if m else None


def read_register(text: str) -> dict:
    """What the check takes from a frames register: the Figma file's keys, the components, the contrast decisions."""
    line, names = _header(text, "Компоненты"), None
    if line is not None:
        line = re.sub(r"\([^)]*\)|←.*|<[^>]*>", "", line)
        names = [re.sub(r"/\*?$", "", n.strip(" \t`*«».-—")) for n in re.split(r"[,;\n]", line)]
        names = [n for n in names if n]
    table, problem = [], ""
    body = re.search(r"^#{2,6}[ \t]*Решения по контрасту[^\n]*\n(.*?)(?=^#{1,6}[ \t]|\Z)", text, re.M | re.S | re.I)
    rows = [_cells(l) for l in body.group(1).splitlines() if l.strip().startswith("|")] if body else []
    if rows:
        head = [re.sub(r"\s+", " ", c.lower()) for c in rows[0]]
        lost = [t for k, t in COLUMNS.items() if k not in ("file", "date") and t not in head]
        if lost:
            problem = "таблица «Решения по контрасту» не прочитана: нет колонок " + ", ".join(lost)
        else:
            for r in rows[1:]:
                if all(re.fullmatch(r":?-+:?", c) for c in r):
                    continue
                if len(r) != len(head):
                    problem = "в таблице «Решения по контрасту» строка с другим числом ячеек, она не учтена: | " + " | ".join(r)
                else:
                    table.append({k: r[head.index(t)] if t in head else "" for k, t in COLUMNS.items()})
    return {"keys": _keys(_header(text, "Figma") or text.split("\n## ")[0]), "components": names, "decisions": table, "table": bool(rows), "problem": problem}


def _decision(pair: dict, data: dict, reg: dict | None) -> dict | None:
    """The row for exactly this pair — the file, the mode, both roles, both colours, the threshold; one with a reason first."""
    found = []
    same = lambda a, b: a.strip().casefold() == b.strip().casefold()
    for d in (reg or {}).get("decisions") or []:
        if d["file"] != data.get("fileKey") if d["file"] else data.get("fileKey") not in reg["keys"]:
            continue
        if (same(d["mode"], pair["mode"]) and same(d["fg"], pair["fg"]) and same(d["bg"], pair["bg"])
                and _hex(d["fgHex"]) == _hex(pair["fgHex"]) and _hex(d["bgHex"]) == _hex(pair["bgHex"])
                and _number(d["min"]) == float(pair["min"])):
            found.append(d)
    return max(found, key=_settled, default=None)


def _settled(row: dict | None) -> bool:
    """A row counts as the owner's decision only with a reason; the printed <причина> is not one."""
    return bool(row and re.search(r"\w", re.sub(r"<[^>]*>", "", row["reason"])))


# ---- judging ---------------------------------------------------------------------------------------------------------
def _ru(x: float, digits: int = 2) -> str:
    return f"{x:.{digits}f}".replace(".", ",")


def _pair(p: dict) -> str:
    return (f"контраст, тема {p['mode']}: {p['fg']} {p['fgHex']} на {p['bg']} {p['bgHex']} — {_ru(p['ratio'])}:1 "
            f"при пороге {_ru(p['min'], 1 if p['min'] % 1 else 0)}:1")


def _contrast(data: dict, reg: dict | None, errors: list[str], notes: list[str]) -> list[dict]:
    """Judge the pairs; the ones left without a decision are returned."""
    con, loose = data.get("contrast") or {}, []
    for p in con.get("bad") or []:
        kept = _decision(p, data, reg)
        if _settled(kept):
            notes.append(f"{_pair(p)} — оставлено владельцем: {kept['reason']}" + (f" ({kept['date']})" if kept["date"] else ""))
            continue
        loose.append(p)
        fix = p.get("fix")
        along = ", ".join(f"{a['role']} → {a['step']} {a['hex']}" for a in (fix or {}).get("also") or [])
        same = ", ".join((fix or {}).get("same") or [])
        errors.append(_pair(p) + (f"; ближайший подходящий шаг: {fix['role']} → {fix['step']} {fix['hex']} ({_ru(fix['ratio'])}:1)"
                                  + (f", вместе с ним: {along}" if along else "")
                                  + (f"; другого шага в шкале нет, разница с {same} потеряется" if same else "")
                                  if fix else f"; подходящего шага нет: {p.get('why') or 'шкала не найдена'}")
                      + ("; строка в реестре без причины — не считается" if kept else ""))
    errors += [f"контраст не посчитан — тема {u}" for u in con.get("unknown") or []]
    notes += [f"контраст, тема {a} — фон полупрозрачный: посчитать на фактической подложке" for a in con.get("alpha") or []]
    more = (data.get("cut") or {}).get("пар с плохим контрастом")
    if more:
        errors.append(f"ещё {more} пар с плохим контрастом не показано — исправить показанные и проверить снова")
    return loose


def _semantic(data: dict) -> dict | None:
    cols = data.get("collections") or []
    named = [c for c in cols if "semantic" in c["name"].lower()]
    if named:
        return named[0]
    aliased = [c for c in cols if c.get("aliasColors")]
    return max(aliased, key=lambda c: c["aliasColors"]) if aliased else None


def _set(sets: list[dict], name: str) -> dict | None:
    want = [name.lower(), *ALIASES.get(name.lower(), ())]   # its own name first: a «Tabs» wrapper may stand beside «Tab»
    return next((s for w in want for s in sets if s["n"].strip().lower() == w), None)


def _axis(item: dict, *names: str) -> set[str]:
    return {str(v).strip().lower() for k, vs in item["axes"].items() if k.strip().lower() in names for v in vs}


def _button(btn: dict, errors: list[str]) -> None:
    """Seven variants × six states at md, and the other sizes at least at default; anything more is welcome."""
    drawn = btn.get("combos") or {}
    md = {v: set(states) for v, states in (drawn.get("md") or {}).items()}
    all_states = set().union(*md.values()) if md else set()
    no_variant = [v for v in BUTTON_VARIANTS if v not in md]
    no_state = [s for s in BUTTON_STATES if s not in all_states]
    if no_variant:
        errors.append("у Button нет вариантов variant=" + ", ".join(no_variant) + " (размер md)")
    if no_state:
        errors.append("у Button нет состояний state=" + ", ".join(no_state) + " (размер md)")
    holes = [(v, [s for s in BUTTON_STATES if s not in md[v] and s not in no_state]) for v in BUTTON_VARIANTS if v in md]
    if any(lack for _, lack in holes):
        errors.append("у Button нет сочетаний в размере md: " + "; ".join(f"{v} — {', '.join(lack)}" for v, lack in holes if lack))
    no_size = [s for s in BUTTON_SIZES if "default" not in (drawn.get(s) or {}).get("default", [])]
    if no_size:
        errors.append("у Button нет размеров: " + ", ".join(no_size) + " (нужны хотя бы variant=default, state=default)")


def _required(comp: dict, names: list[str], cut: dict, errors: list[str], notes: list[str]) -> None:
    """Every component the register names, and always the core, is there with the states of its kind."""
    sets, singles = comp.get("sets") or [], comp.get("singleNames") or []
    done = set()
    for name in [*CORE, *names]:
        low = "tab" if name.lower() == "tabs" else name.lower()   # tabs are drawn one by one
        if low in done:
            continue
        done.add(low)
        if low == "icon" or low.startswith("icon/"):
            if not comp.get("icons") and low == "icon":
                errors.append("нет компонентов иконок Icon/<имя>")
            continue
        item = _set(sets, low)
        single = next((s for s in singles if s.strip().lower() in {low, *ALIASES.get(low, ())}), None)
        if item and item.get("broken"):
            continue
        if low == "button" and item:
            _button(item, errors)
        elif low in SWAPS and (item or single):
            swaps = item.get("swaps") if item else (comp.get("singleSwaps") or {}).get(single)
            if SWAPS[low] not in {s.strip().lower() for s in swaps or []}:
                errors.append(f"у {name} нет сменной части {SWAPS[low]} (свойство INSTANCE_SWAP)")
        elif low in KINDS and item:
            states, marks, values = KINDS[low]
            lack = [s for s in states if s not in _axis(item, "state")]
            if lack:
                errors.append(f"у {name} нет состояний state=" + ", ".join(lack))
            # the chosen look is its own axis or, for a thing that is only on or off, one of the states
            as_state = len(values) == 2 and _axis(item, "state") & set(marks)
            lack = [v for v in values if v not in _axis(item, *marks)]
            if lack and not as_state:
                errors.append(f"у {name} нет значений {' или '.join(marks)}=" + ", ".join(lack))
        elif not item and (low in KINDS or not single):
            part = PARTS.get(low)
            if part and any(n.strip().lower().startswith(part) for n in [s["n"] for s in sets] + singles):
                continue
            asked_first = low in KINDS or name in CORE   # those names are never cut from the answer
            if not asked_first and (cut.get("наборов компонентов") or cut.get("одиночных компонентов")):
                notes.append(f"{name}: набора нет среди показанных, а показаны не все — посмотреть в файле")
            else:
                errors.append(f"нет набора {name}" + ("" if asked_first else " и нет такого компонента"))


def _system(data: dict, reg: dict | None, errors: list[str], notes: list[str]) -> None:
    cols = data.get("collections") or []
    prim = [c for c in cols if "primitive" in c["name"].lower()]
    sem = _semantic(data)
    if not prim or not sem:
        errors.append("переменные не в два слоя: нужны коллекции Primitives и Semantic (есть: "
                      + (", ".join(c["name"] for c in cols) or "никаких") + ")")
    if sem:
        if sem.get("hexColors"):
            errors.append(f"в {sem['name']} {sem['hexColors']} цветов заданы кодом, а не ссылкой на Primitives")
        have = set(sem.get("names") or [])
        missing = [r for r in ROLES if r not in have]
        if missing:
            errors.append("нет ролей в " + sem["name"] + ": " + ", ".join(missing))
    for c in prim:
        if c.get("visibleColors"):
            notes.append(f"{c['name']}: {c['visibleColors']} цветов видны в выборе — у примитивов scopes пустые")
    floats = data.get("floats") or []
    if not any(f.startswith("space/") for f in floats) or not any(f.startswith("radius/") for f in floats):
        errors.append("нет переменных отступов space/* или скруглений radius/*")
    if not any(t.startswith("text-") for t in data.get("textStyles") or []):
        errors.append("нет стилей текста по шкале Tailwind (text-sm/Medium и т. п.)")
    es = data.get("effectStyles") or []
    if "focus/ring" not in es:
        errors.append("нет стиля эффекта focus/ring (кольцо фокуса)")
    else:
        flat = {(e.get("role"), e.get("spread")) for e in data.get("focusRing") or [] if not (e.get("blur") or e.get("x") or e.get("y"))}
        if not {("card", 2), ("ring", 4)} <= flat:
            errors.append("кольцо фокуса focus/ring собрано не так: нужны две тени без размытия и сдвига — card со spread 2 "
                          "и под ней ring со spread 4 (2 px просвета и 2 px кольца)")
    if not all(f"shadow/{s}" in es for s in ("sm", "md", "lg")):
        notes.append("нет полного набора стилей теней shadow/sm, shadow/md, shadow/lg")
    if not data.get("tokensPage"):
        errors.append("нет страницы «🎨 Tokens»")

    comp = data.get("components")
    if not comp:
        errors.append("нет страницы компонентов «🧩 Компоненты»")
        return
    _required(comp, (reg or {}).get("components") or [], data.get("cut") or {}, errors, notes)
    sets = comp.get("sets") or []
    errors += [f"набор {s['n']} сломан в самой Figma: варианты повторяются или называют разные свойства" for s in sets if s.get("broken")]
    nodesc = [s["n"] for s in sets if not s.get("desc")] + list(comp.get("singlesNoDesc") or [])
    if nodesc:
        notes.append("без описания: " + ", ".join(nodesc[:20]) + (f" и ещё {len(nodesc) - 20}" if len(nodesc) > 20 else ""))
    nofocus = [s["n"] for s in sets if "hover" in _axis(s, "state") and "focus" not in _axis(s, "state")]
    if nofocus:
        notes.append("есть hover, нет focus: " + ", ".join(nofocus))
    if comp.get("stray"):
        notes.append("на странице компонентов вне разделов: " + ", ".join(comp["stray"]))
    words = {"hexFill": "заливок кодом", "hexStroke": "обводок кодом", "primitiveFill": "заливок примитивом",
             "primitiveStroke": "обводок примитивом", "unstyledText": "текстов без стиля",
             "unstyledCanvasText": "текстов без стиля на холсте", "mixedFill": "слоёв с неразобранной смешанной заливкой",
             "effectNoStyle": "эффектов без стиля", "nonAL": "рамок без автовёрстки",
             "unboundSpace": "отступов без space/*", "unboundRadius": "скруглений без radius/*",
             "defaultNames": "слоёв с именем по умолчанию"}
    for name, k in sorted((comp.get("perSet") or {}).items()):
        parts = [f"{words[key]} {n}" for key, n in k.items() if key in words and n]
        if parts:
            notes.append(f"компонент {name}: " + ", ".join(parts))


def _screens(data: dict, library: bool, errors: list[str], notes: list[str]) -> None:
    scr = data.get("screens")
    if not scr:
        errors.append("экраны не проверены: нет страницы экранов «✅ Экраны» (страница с другим именем — js --screens <id>)")
        return
    if not scr.get("screenFrames"):
        errors.append("экраны не проверены: на странице " + ", ".join(f"«{p}»" for p in scr.get("pages") or []) + " нет ни одного кадра")
    f = scr.get("findings") or {}
    s = scr.get("samples") or {}

    def ex(key: str) -> str:
        got = s.get(key) or []
        return (" — например: " + "; ".join(got[:3])) if got else ""

    hard = [("hexFill", "заливок кодом"), ("hexStroke", "обводок кодом"),
            ("primitiveFill", "заливок примитивом, а не ролью Semantic"),
            ("primitiveStroke", "обводок примитивом, а не ролью Semantic"),
            ("unstyledText", "текстов без стиля"), ("defaultNames", "слоёв с именем по умолчанию"),
            ("nonAL", "рамок без автовёрстки")]
    if library:
        hard = [h for h in hard if not h[0].startswith("primitive")]
    soft = [("mixedFill", "слоёв со смешанной заливкой, которую не разобрать, — посмотреть глазами"),
            ("libraryScreen", "экранов — экземпляры из библиотеки, внутри не проверены"),
            ("unstyledCanvasText", "текстов без стиля на холсте"),
            ("effectNoStyle", "эффектов без стиля"), ("unboundSpace", "отступов без space/*"),
            ("unboundRadius", "скруглений без radius/*"), ("hidden", "скрытых слоёв")]
    for words, where in ((hard, errors), (soft, notes)):
        where += [f"на экранах {f[key]} {word}{ex(key)}" for key, word in words if f.get(key, 0) > 0]
    if scr.get("stray"):
        notes.append("на странице экранов вне разделов (проверены как обычные): " + ", ".join(scr["stray"]))


def check(data: dict, library: bool, register: dict | None = None) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    notes: list[str] = []
    if not library:
        _system(data, register, errors, notes)
        _contrast(data, register, errors, notes)
    _screens(data, library, errors, notes)
    for o in data.get("otherStray") or []:
        notes.append(f"на странице {o['page']} вне разделов: {o['n']} ({', '.join(o['names'])}{', …' if o['n'] > len(o['names']) else ''})")
    if register is not None:
        if not library and register["components"] is None:
            notes.append("в реестре нет строки «Компоненты» — проверена только основа: " + ", ".join(CORE))
        if not register["keys"]:
            notes.append("в реестре нет ключа файла Figma (строка «Figma») — тот ли это файл, не сверено")
        if register["problem"]:
            notes.append(register["problem"])
    cut = {k: n for k, n in (data.get("cut") or {}).items() if n}
    if cut:
        notes.append("в ответ Figma не поместилось: " + ", ".join(f"{k} — ещё {n}" for k, n in cut.items()))
    return errors, notes


def load(path: Path) -> dict:
    """The saved answer of use_figma, or Unread: a broken reading must not look like faults of the frames."""
    try:
        raw = path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError) as e:
        raise Unread(f"файл {path} не открылся ({type(e).__name__})")
    if not raw:
        raise Unread(f"файл {path} пустой")
    try:
        data = json.loads(raw)
        if isinstance(data, str):   # the tool sometimes returns the JSON as a quoted string
            data = json.loads(data)
    except (ValueError, RecursionError):
        raise Unread("это не JSON или он обрезан: " + raw[:120].replace("\n", " "))
    if not isinstance(data, dict):
        raise Unread("в файле не ответ проверки")
    if data.get("format") != 2:
        raise Unread("нет полей нынешней проверки — ответ чужой или снят прежней версией скрипта; напечатать код заново (js)")
    kinds = {"pages": list, "collections": list, "textStyles": list, "effectStyles": list, "screens": (dict, type(None)),
             "components": (dict, type(None)), "contrast": (dict, type(None))}
    lost = [k for k, kind in kinds.items() if k not in data or not isinstance(data[k], kind)]
    if lost or not data["pages"]:
        raise Unread("в ответе нет частей: " + ", ".join(lost or ["pages"]))
    scr = data["screens"]
    if scr is not None and not (type(scr.get("screenFrames")) is int and isinstance(scr.get("findings"), dict)
                                and all(type(n) is int for n in scr["findings"].values())):
        raise Unread("обход экранов не закончен")
    return data


def _file_name(data: dict) -> str:
    """«Имя» of the file read, or nothing: inside use_figma the root is called «Document» whatever the file is."""
    name = data.get("fileName")
    return f"«{name}»" if name and name != "Document" else ""


def same_file(data: dict, reg: dict | None) -> None:
    key, given, name = data.get("fileKey"), data.get("givenKey"), _file_name(data)
    if data.get("fileKeySource") == "file" and given and given != key:
        raise Unread(f"прочитан другой файл: {name + ' ' if name else ''}с ключом {key}, а нужен {given}")
    if reg is None:
        return
    if not key:
        raise Unread("в ответе нет ключа файла — напечатать код заново: js --file-key <ключ из реестра>")
    if reg["keys"] and key not in reg["keys"]:
        raise Unread(f"прочитан другой файл: {name + ' ' if name else ''}с ключом {key}, а в реестре {', '.join(sorted(reg['keys']))}")


def report(data: dict, library: bool, reg: dict | None) -> tuple[str, int]:
    errors, notes = check(data, library, reg)
    key, pages = data.get("fileKey"), data.get("checked") or {}
    source = {"file": "из самого файла", "given": "передан при чтении, сам файл его не подтвердил"}.get(data.get("fileKeySource"), "")
    name = _file_name(data)
    named = lambda p: f"{p['name']} ({p['id']})"
    lines = [f"Проверка системы в Figma: ошибок {len(errors)}, замечаний {len(notes)}",
             f"Файл: {name + ', ' if name else ''}ключ {key or 'не записан'}" + (f" ({source})" if key and source else "")]
    if data.get("screens"):
        lines.append("Экраны: " + (", ".join(map(named, pages.get("screens") or [])) or ", ".join(data["screens"].get("pages") or []))
                     + f" — кадров {data['screens']['screenFrames']}")
    if not library:
        if pages.get("components"):
            lines.append("Компоненты: " + named(pages["components"]))
        if data.get("tokensPageId"):
            lines.append("Tokens: " + named({"name": data.get("tokensPage"), "id": data["tokensPageId"]}))
        loose, con = _contrast(data, reg, [], []), data.get("contrast")
        if con:
            bad = len(con.get("bad") or []) + (data.get("cut") or {}).get("пар с плохим контрастом", 0)
            lines.append(f"Контраст: посчитано пар {con.get('checked', 0)}, не проходят {bad}, из них оставлено владельцем "
                         f"{len(con.get('bad') or []) - len(loose)}")
    for title, items in (("Ошибки", errors), ("Замечания", notes)):
        if items:
            lines += [f"{title}:", *(f"- {i}" for i in items)]
    if not library and loose:
        lines.append("Строки для таблицы «Решения по контрасту» в реестре — только для пар, которые владелец решил оставить; "
                     "вместо <причина> — его причина, без неё решение не считается:")
        if not (reg or {}).get("table"):
            lines.append(TABLE)
        lines += [f"| {key or '<ключ файла>'} | {p['mode']} | {p['fg']} | {p['fgHex']} | {p['bg']} | {p['bgHex']} | "
                  f"{_ru(p['min'], 1 if p['min'] % 1 else 0)}:1 | <причина> | {date.today().isoformat()} |" for p in loose]
    return "\n".join(lines), 1 if errors else 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("js", "check"):
        print(__doc__)
        return 2
    if argv[0] == "js":
        print(js(argv[1:]))
        return 0
    rest, opts = _options(argv[1:], ("--register",), ("--library",))
    if len(rest) != 1:
        print("нужен один путь к JSON, который вернул use_figma")
        return 2
    try:
        reg = None
        if "--register" in opts:
            try:
                reg = read_register(Path(opts["--register"]).read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError):
                print(f"реестр кадров не открылся: {opts['--register']} — проверьте путь в --register")
                return 2
        data = load(Path(rest[0]))
        same_file(data, reg)
        try:
            text, code = report(data, "--library" in opts, reg)
        except (KeyError, TypeError, AttributeError, ValueError) as e:
            raise Unread(f"в ответе не хватает данных ({type(e).__name__}: {e})")
    except Unread as e:
        print(f"результат не прочитан, повторите чтение: {e}")
        return 2
    print(text)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

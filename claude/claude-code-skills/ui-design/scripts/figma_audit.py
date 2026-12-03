#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check a Figma file against frontend-design → references/figma-system.md.

Two steps, because the file is read through the Figma MCP, not from here:

  figma_audit.py js [--screens <pageId,...>] [--components <pageId>]
      prints a read-only Plugin API script. The session passes it as `code` to `use_figma` and saves the JSON the
      call returns to a file (pipeline-work/figma-audit.json). Pages are found by name — every page starting with
      «✅ Экраны» and the page starting with «🧩» — unless given by id.

  figma_audit.py check <file.json> [--library]
      prints «Ошибки» (the run is not done) and «Замечания» in Russian; exit 1 when there is an error.
      --library: the file builds on a linked library, so its own variables, styles and components are not checked
      (figma-system.md, the head); the frames still are.

The script changes nothing in Figma: it reads nodes, variables and styles and returns counts and at most a few
samples per finding, well under the 48,000-byte limit of one use_figma call.
"""
from __future__ import annotations

import json
import sys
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
BUTTON_VARIANTS = {"default", "secondary", "outline", "ghost", "destructive", "destructive-outline"}
BUTTON_STATES = {"default", "hover", "pressed", "focus", "disabled", "loading"}
INPUT_STATES = {"default", "hover", "focus", "error", "disabled", "readonly"}
SAMPLE_CAP = 8

JS = r"""
const SCREEN_IDS = __SCREENS__;
const COMPONENT_ID = __COMPONENTS__;
const pages = figma.root.children;
const screenPages = SCREEN_IDS ? SCREEN_IDS.map(id => pages.find(p => p.id === id)).filter(Boolean)
  : pages.filter(p => p.name.trim().startsWith('✅ Экраны'));
const compPage = COMPONENT_ID ? pages.find(p => p.id === COMPONENT_ID)
  : pages.find(p => p.name.trim().startsWith('🧩'));
const out = {pages: pages.map(p => p.name), collections: [], floats: [], textStyles: [], effectStyles: [],
  components: null, screens: null};
const varColl = {};
const cols = await figma.variables.getLocalVariableCollectionsAsync();
for (const c of cols) {
  const o = {name: c.name, modes: c.modes.map(m => m.name), colors: 0, floats: 0, aliasColors: 0, hexColors: 0,
    visibleColors: 0, names: []};
  for (const id of c.variableIds) {
    const v = await figma.variables.getVariableByIdAsync(id);
    if (!v) continue;
    varColl[v.id] = c.name;
    if (v.resolvedType === 'COLOR') {
      o.colors++;
      const vals = Object.values(v.valuesByMode);
      if (vals.every(x => x && x.type === 'VARIABLE_ALIAS')) o.aliasColors++; else o.hexColors++;
      if (v.scopes.length) o.visibleColors++;
      o.names.push(v.name);
    } else if (v.resolvedType === 'FLOAT') {
      o.floats++;
      if (/^(space|radius)\//.test(v.name)) out.floats.push(v.name);
    }
  }
  if (/primitive/i.test(c.name)) o.names = [];
  out.collections.push(o);
}
out.textStyles = (await figma.getLocalTextStylesAsync()).map(s => s.name);
out.effectStyles = (await figma.getLocalEffectStylesAsync()).map(s => s.name);
const SHAPES = ['VECTOR', 'ELLIPSE', 'RECTANGLE', 'LINE', 'BOOLEAN_OPERATION', 'POLYGON', 'STAR'];
const DEFAULT = /^(Frame|Rectangle|Ellipse|Group|Vector|Text|Line|Polygon|Star|Union|Subtract|Intersect|Exclude|Component|Instance)( \d+)?$/;
const shapesOnly = n => 'children' in n && n.children.length > 0 && n.children.every(c => SHAPES.includes(c.type));
const isPrim = id => /primitive/i.test(varColl[id] || '');
const path = n => { const a = []; let c = n; while (c && c.type !== 'PAGE' && a.length < 4) { a.unshift(c.name); c = c.parent; } return a.join(' › ').slice(0, 160); };
function audit(n, acc, ctx) {
  const glyph = ctx.glyph || /^(Icon|Palette glyph)\//.test(n.name) || shapesOnly(n);
  const canvas = ctx.canvas || /^(холст|canvas)/i.test(n.name);
  if (DEFAULT.test(n.name) && !(glyph && SHAPES.concat(['GROUP']).includes(n.type))) acc.add('defaultNames', n);
  if (ctx.screen && n.visible === false) acc.add('hidden', n);
  if ('fills' in n && Array.isArray(n.fills) && !['SECTION', 'COMPONENT_SET'].includes(n.type)) for (const f of n.fills) {
    if (f.type !== 'SOLID' || f.visible === false) continue;
    acc.c.fills++;
    const b = f.boundVariables && f.boundVariables.color;
    if (!b) acc.add('hexFill', n); else if (isPrim(b.id)) acc.add('primitiveFill', n);
  }
  if ('strokes' in n && Array.isArray(n.strokes) && !['SECTION', 'COMPONENT_SET'].includes(n.type)) for (const f of n.strokes) {
    if (f.type !== 'SOLID' || f.visible === false) continue;
    acc.c.strokes++;
    const b = f.boundVariables && f.boundVariables.color;
    if (!b) acc.add('hexStroke', n); else if (isPrim(b.id)) acc.add('primitiveStroke', n);
  }
  if (n.type === 'TEXT') { acc.c.texts++; if (n.textStyleId === '') acc.add(canvas ? 'unstyledCanvasText' : 'unstyledText', n); }
  if ('effects' in n && n.effects.length && !n.effectStyleId) acc.add('effectNoStyle', n);
  const bv = n.boundVariables || {};
  if (['FRAME', 'COMPONENT'].includes(n.type)) {
    acc.c.frames++;
    if (n.layoutMode === 'NONE') { if (!glyph && !canvas && n.children.length) acc.add('nonAL', n); }
    else if (['paddingLeft', 'paddingRight', 'paddingTop', 'paddingBottom', 'itemSpacing'].some(k => n[k] > 0 && !bv[k])) acc.add('unboundSpace', n);
  }
  if (['FRAME', 'COMPONENT', 'RECTANGLE'].includes(n.type) && typeof n.cornerRadius === 'number' && n.cornerRadius > 0 && !bv.topLeftRadius && !glyph && !canvas) acc.add('unboundRadius', n);
  if (n.type === 'INSTANCE') { acc.c.instances++; return; }
  if ('children' in n) for (const c of n.children) audit(c, acc, {screen: ctx.screen, glyph, canvas});
}
function makeAcc() {
  const acc = {c: {fills: 0, strokes: 0, texts: 0, frames: 0, instances: 0}, k: {}, s: {}};
  acc.add = (key, n) => { acc.k[key] = (acc.k[key] || 0) + 1; const s = acc.s[key] = acc.s[key] || []; if (s.length < 8) s.push(path(n)); };
  return acc;
}
if (compPage) {
  await compPage.loadAsync();
  const comp = {page: compPage.name, sets: [], singles: 0, singlesNoDesc: [], icons: 0, stray: [], perSet: {}};
  for (const top of compPage.children) {
    if (top.type !== 'SECTION') comp.stray.push(top.type + ' ' + top.name);
    const owners = top.type === 'SECTION' ? top.children : [top];
    for (const o of owners) {
      if (o.type === 'COMPONENT_SET') {
        const axes = {}, types = {};
        for (const [k, d] of Object.entries(o.componentPropertyDefinitions)) {
          types[d.type] = (types[d.type] || 0) + 1;
          if (d.type === 'VARIANT') axes[k.split('#')[0]] = d.variantOptions;
        }
        comp.sets.push({n: o.name, axes, types, desc: !!(o.description && o.description.trim())});
      } else if (o.type === 'COMPONENT') {
        if (/^Icon\//.test(o.name)) comp.icons++;
        else { comp.singles++; if (!(o.description && o.description.trim()) && comp.singlesNoDesc.length < 30) comp.singlesNoDesc.push(o.name); }
      } else if (o.type === 'FRAME') {
        for (const c of o.children) if (c.type === 'COMPONENT' && /^Icon\//.test(c.name)) comp.icons++;
      }
      const acc = makeAcc();
      audit(o, acc, {screen: false, glyph: false, canvas: false});
      if (Object.keys(acc.k).length) comp.perSet[o.name] = acc.k;
    }
  }
  out.components = comp;
}
if (screenPages.length) {
  const acc = makeAcc();
  const scr = {pages: [], screenFrames: 0, stray: []};
  for (const p of screenPages) {
    await p.loadAsync();
    scr.pages.push(p.name);
    for (const top of p.children) {
      if (top.type !== 'SECTION') { scr.stray.push(top.type + ' ' + top.name); continue; }
      for (const f of top.children) { scr.screenFrames++; audit(f, acc, {screen: true, glyph: false, canvas: false}); }
    }
  }
  scr.counts = acc.c; scr.findings = acc.k; scr.samples = acc.s;
  out.screens = scr;
}
return JSON.stringify(out);
"""


def js(argv: list[str]) -> str:
    screens, components = "null", "null"
    it = iter(argv)
    for a in it:
        if a == "--screens":
            screens = json.dumps([x.strip().replace("-", ":") for x in next(it).split(",") if x.strip()])
        elif a == "--components":
            components = json.dumps(next(it).strip().replace("-", ":"))
        else:
            raise SystemExit(f"неизвестный аргумент: {a}")
    return JS.replace("__SCREENS__", screens).replace("__COMPONENTS__", components).strip()


def _semantic(data: dict) -> dict | None:
    cols = data.get("collections") or []
    named = [c for c in cols if "semantic" in c["name"].lower()]
    if named:
        return named[0]
    aliased = [c for c in cols if c.get("aliasColors")]
    return max(aliased, key=lambda c: c["aliasColors"]) if aliased else None


def _set(sets: list[dict], *names: str) -> dict | None:
    want = {n.lower() for n in names}
    for s in sets:
        if s["n"].strip().lower() in want:
            return s
    return None


def check(data: dict, library: bool) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    notes: list[str] = []
    if not library:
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
            missing = [r for r in BASE_ROLES + STATE_ROLES + STATUS_ROLES if r not in have]
            if missing:
                errors.append("нет ролей в " + sem["name"] + ": " + ", ".join(missing))
        for c in prim:
            if c.get("visibleColors"):
                notes.append(f"{c['name']}: {c['visibleColors']} цветов видны в выборе — у примитивов scopes пустые")
        floats = data.get("floats") or []
        if not any(f.startswith("space/") for f in floats) or not any(f.startswith("radius/") for f in floats):
            errors.append("нет переменных отступов space/* или скруглений radius/*")
        ts = [t for t in data.get("textStyles") or [] if t.startswith("text-")]
        if not ts:
            errors.append("нет стилей текста по шкале Tailwind (text-sm/Medium и т. п.)")
        es = data.get("effectStyles") or []
        if "focus/ring" not in es:
            errors.append("нет стиля эффекта focus/ring (кольцо фокуса)")
        if not all(f"shadow/{s}" in es for s in ("sm", "md", "lg")):
            notes.append("нет полного набора стилей теней shadow/sm, shadow/md, shadow/lg")

        comp = data.get("components")
        if not comp:
            errors.append("нет страницы компонентов «🧩 Компоненты»")
        else:
            sets = comp.get("sets") or []
            btn = _set(sets, "Button", "Кнопка")
            if not btn:
                errors.append("нет набора Button")
            else:
                ax = {k.lower(): set(v) for k, v in btn["axes"].items()}
                lack_v = BUTTON_VARIANTS - ax.get("variant", set())
                lack_s = BUTTON_STATES - ax.get("state", set())
                if lack_v:
                    errors.append("у Button нет вариантов variant=" + ", ".join(sorted(lack_v)))
                if lack_s:
                    errors.append("у Button нет состояний state=" + ", ".join(sorted(lack_s)))
            inp = _set(sets, "Input", "Поле ввода")
            if not inp:
                errors.append("нет набора Input")
            else:
                lack = INPUT_STATES - {v for k, vs in inp["axes"].items() if k.lower() == "state" for v in vs}
                if lack:
                    errors.append("у Input нет состояний state=" + ", ".join(sorted(lack)))
            if not comp.get("icons"):
                notes.append("иконки не компоненты Icon/<имя>")
            nodesc = [s["n"] for s in sets if not s.get("desc")] + list(comp.get("singlesNoDesc") or [])
            if nodesc:
                notes.append("без описания: " + ", ".join(nodesc[:20]) + (" …" if len(nodesc) > 20 else ""))
            nofocus = [s["n"] for s in sets
                       for k, v in s["axes"].items() if k.lower() == "state" and "hover" in v and "focus" not in v]
            if nofocus:
                notes.append("есть hover, нет focus: " + ", ".join(nofocus))
            if comp.get("stray"):
                notes.append("на странице компонентов вне разделов: " + ", ".join(comp["stray"][:10]))
            words = {"hexFill": "заливок кодом", "hexStroke": "обводок кодом", "primitiveFill": "заливок примитивом",
                     "primitiveStroke": "обводок примитивом", "unstyledText": "текстов без стиля",
                     "unstyledCanvasText": "текстов без стиля на холсте",
                     "effectNoStyle": "эффектов без стиля", "nonAL": "рамок без автовёрстки",
                     "unboundSpace": "отступов без space/*", "unboundRadius": "скруглений без radius/*",
                     "defaultNames": "слоёв с именем по умолчанию"}
            for name, k in sorted((comp.get("perSet") or {}).items()):
                parts = [f"{words[key]} {n}" for key, n in k.items() if key in words and n]
                if parts:
                    notes.append(f"компонент {name}: " + ", ".join(parts))

    scr = data.get("screens")
    if not scr:
        errors.append("нет страницы экранов «✅ Экраны»")
    else:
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
        for key, word in hard:
            if f.get(key):
                errors.append(f"на экранах {f[key]} {word}{ex(key)}")
        for key, word in [("unstyledCanvasText", "текстов без стиля на холсте"),
                          ("effectNoStyle", "эффектов без стиля"), ("unboundSpace", "отступов без space/*"),
                          ("unboundRadius", "скруглений без radius/*"), ("hidden", "скрытых слоёв")]:
            if f.get(key):
                notes.append(f"на экранах {f[key]} {word}{ex(key)}")
        if scr.get("stray"):
            notes.append("на странице экранов вне разделов: " + ", ".join(scr["stray"][:10]))
    return errors, notes


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("js", "check"):
        print(__doc__)
        return 2
    if argv[0] == "js":
        print(js(argv[1:]))
        return 0
    if len(argv) < 2:
        print("нужен путь к JSON, который вернул use_figma")
        return 2
    raw = Path(argv[1]).read_text(encoding="utf-8").strip()
    if raw.startswith('"'):
        raw = json.loads(raw)  # the tool sometimes returns the JSON as a quoted string
    data = json.loads(raw)
    errors, notes = check(data, "--library" in argv[2:])
    print(f"Проверка системы в Figma: ошибок {len(errors)}, замечаний {len(notes)}")
    if errors:
        print("Ошибки:")
        print("\n".join(f"- {e}" for e in errors))
    if notes:
        print("Замечания:")
        print("\n".join(f"- {n}" for n in notes))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

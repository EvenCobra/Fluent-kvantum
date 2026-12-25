#!/usr/bin/env python3
"""Apply build-time tweaks to installed Kvantum theme directories.

Currently supports the "solid" tweak: disables translucency in the kvconfig
files and forces theme surface fills in the SVGs to be fully opaque while
leaving intentional overlays, shadows, and selection opacities untouched.
"""
import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET

GEN_RE = re.compile(
    r'^(?:path|rect|ellipse|circle|g|stop|linearGradient|radialGradient|clipPath|'
    r'filter|tspan|text|image|use|fe|svg|namedview|defs|metadata|title|desc|mask|'
    r'pattern|symbol|marker|sodipodi|rdf|cc|dc)\d+'
)
NOT_THEME = {
    'svg2', 'namedview1', 'metadata1', 'defs1', 'path-effect1',
    'grid3851', 'clipPath3290', 'rec443',
}
SURFACE_PREFIXES = (
    'window-normal',
    'menubar-normal',
    'tolba-normal',
    'menu-normal',
    'tooltip-normal',
)

GENERAL_FALSE = ('translucent_windows', 'blurring', 'popup_blurring')
HACKS_FALSE = ('blur_translucent',)


def theme_like(i):
    return bool(i and i not in NOT_THEME and not GEN_RE.match(i))


def is_surface_id(i):
    return any(i == p or i.startswith(p + '-') for p in SURFACE_PREFIXES)


def parse_style(style):
    props = []
    for item in (style or '').split(';'):
        item = item.strip()
        if not item or ':' not in item:
            continue
        key, value = item.split(':', 1)
        props.append([key.strip(), value.strip()])
    return props


def serialize_style(props):
    return ';'.join(f'{key}:{value}' for key, value in props)


def set_prop(props, key, value):
    for pair in props:
        if pair[0] == key:
            if pair[1] == value:
                return False
            pair[1] = value
            return True
    props.append([key, value])
    return True


def apply_solid_kvconfig(path):
    with open(path, 'r', encoding='utf-8') as fh:
        lines = fh.readlines()

    section = None
    found = set()
    out = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith('[') and stripped.endswith(']'):
            section = stripped[1:-1]
            out.append(line)
            continue
        if '=' in line and section in ('%General', 'Hacks'):
            key, _ = line.split('=', 1)
            key = key.strip()
            if section == '%General' and (key in GENERAL_FALSE or key == 'reduce_window_opacity'):
                found.add(key)
                out.append(f'{key}={0 if key == "reduce_window_opacity" else "false"}\n')
                continue
            if section == 'Hacks' and key in HACKS_FALSE:
                found.add(key)
                out.append(f'{key}=false\n')
                continue
        out.append(line)

    expected = set(GENERAL_FALSE) | {'reduce_window_opacity'} | set(HACKS_FALSE)
    missing = expected - found
    if missing:
        raise RuntimeError(f'{path}: missing expected keys: {", ".join(sorted(missing))}')

    text = ''.join(out)
    # Strip alpha from #RRGGBBAA colors so no config-level translucency remains.
    text = re.sub(r'(?<![0-9a-fA-F])#([0-9a-fA-F]{6})[0-9a-fA-F]{2}(?![0-9a-fA-F])',
                  r'#\1', text)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)


def apply_solid_svg(path):
    with open(path, 'r', encoding='utf-8') as fh:
        text = fh.read()
    root = ET.fromstring(text)
    seen = set()
    styles = {}
    for elem in root.iter():
        elem_id = elem.get('id')
        if not elem_id:
            continue
        if elem_id in seen:
            raise RuntimeError(f'{path}: duplicate id {elem_id}')
        seen.add(elem_id)
        styles[elem_id] = parse_style(elem.get('style', ''))

    tag_spans = {}
    for match in re.finditer(r'<!--.*?-->|<!\[CDATA\[.*?\]\]>|<\?.*?\?>|</?[A-Za-z_][^>]*>', text, re.S):
        tag = match.group(0)
        if tag.startswith(('<!--', '<![CDATA[', '<?', '</')):
            continue
        id_match = re.search(r'\bid="([^"]+)"', tag)
        if id_match:
            tag_spans[id_match.group(1)] = (match.start(), match.end())

    modified = set()
    for elem_id, props in styles.items():
        if not theme_like(elem_id) or not is_surface_id(elem_id):
            continue
        changed = set_prop(props, 'fill-opacity', '1')
        changed |= set_prop(props, 'opacity', '1')
        if changed:
            modified.add(elem_id)

    edits = []
    for elem_id in sorted(modified):
        if elem_id not in tag_spans:
            raise RuntimeError(f'{path}: no start tag for modified id {elem_id}')
        start, end = tag_spans[elem_id]
        tag = text[start:end]
        style = serialize_style(styles[elem_id])
        style_match = re.search(r'\bstyle="[^"]*"', tag)
        if style_match:
            tag = tag[:style_match.start()] + f'style="{style}"' + tag[style_match.end():]
        else:
            close = re.search(r'(\s*)/?>$', tag)
            if not close:
                raise RuntimeError(f'{path}: cannot insert style on {elem_id}')
            ws = close.group(1) or ' '
            tag = tag[:close.start()] + f' style="{style}"' + ws + tag[close.end():]
        edits.append((start, end, tag))

    for start, end, tag in sorted(edits, reverse=True):
        text = text[:start] + tag + text[end:]

    # Validate the result before writing it back.
    new_root = ET.fromstring(text)
    new_ids = [e.get('id') for e in new_root.iter() if e.get('id')]
    if len(new_ids) != len(set(new_ids)):
        raise RuntimeError(f'{path}: duplicate ids after applying tweaks')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)


def iter_files(roots, suffix):
    for base in roots:
        if os.path.isfile(base):
            if base.endswith(suffix):
                yield base
            continue
        for dirpath, _, filenames in os.walk(base):
            for name in sorted(filenames):
                if name.endswith(suffix):
                    yield os.path.join(dirpath, name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tweak', action='append', choices=['solid'], default=[],
                        help='tweak to apply (repeatable)')
    parser.add_argument('dirs', nargs='+', help='Kvantum theme root directories')
    args = parser.parse_args()

    if 'solid' not in args.tweak:
        return 0

    kvconfigs = list(iter_files(args.dirs, '.kvconfig'))
    svgs = list(iter_files(args.dirs, '.svg'))
    if not kvconfigs or not svgs:
        print('apply-tweaks: no .kvconfig or .svg files found', file=sys.stderr)
        return 1

    for path in kvconfigs:
        apply_solid_kvconfig(path)
    for path in svgs:
        apply_solid_svg(path)
    return 0


if __name__ == '__main__':
    sys.exit(main())

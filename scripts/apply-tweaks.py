#!/usr/bin/env python3
"""Apply build-time tweaks to installed Kvantum theme directories.

Currently supports the "solid" tweak: removes every alpha/transparency from
the theme while preserving colors (RGB), geometry, and styling:

* disables translucent windows, blur, and transparent Hacks in kvconfig files;
* removes alpha from all #RRGGBBAA/rgba() colors in kvconfig, .colors, and SVGs;
* sets every opacity/fill-opacity/stroke-opacity/stop-opacity property and
  attribute in SVGs to 1 without changing fill/stroke RGB values.
"""
import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET

GENERAL_FALSE = ('translucent_windows', 'blurring', 'popup_blurring')
HACKS_FALSE = ('blur_translucent',)
HACKS_FALSE_PREFIXES = ('transparent_',)
OPACITY_KEYS = {
    'opacity',
    'fill-opacity',
    'stroke-opacity',
    'stop-opacity',
    'flood-opacity',
    'solid-opacity',
}

HEX8_RE = re.compile(
    r'(?<![0-9a-fA-F])#([0-9a-fA-F]{6})[0-9a-fA-F]{2}(?![0-9a-fA-F])'
)
RGBA_RE = re.compile(
    r'rgba\(\s*([^,]+?)\s*,\s*([^,]+?)\s*,\s*([^,]+?)\s*,\s*[^)]*\)',
    re.IGNORECASE,
)


def strip_color_alpha(text):
    """Drop alpha from #RRGGBBAA and rgba(...) while keeping RGB verbatim."""
    text = HEX8_RE.sub(r'#\1', text)
    text = RGBA_RE.sub(r'rgb(\1, \2, \3)', text)
    return text


def opaque_style(style):
    """Set all opacity properties in an SVG style string to 1 in place."""
    parts = style.split(';')
    changed = False
    for index, item in enumerate(parts):
        if ':' not in item:
            continue
        key, sep, value = item.partition(':')
        key_name = key.strip()
        if key_name in OPACITY_KEYS or key_name.endswith('-opacity'):
            if value.strip() != '1':
                lead = value[:len(value) - len(value.lstrip())]
                trail = value[len(value.rstrip()):]
                parts[index] = f'{key}{sep}{lead}1{trail}'
                changed = True
        else:
            new_value = strip_color_alpha(value)
            if new_value != value:
                parts[index] = key + sep + new_value
                changed = True
    return ';'.join(parts) if changed else style


def opaque_attr_value(name, value):
    if name == 'style':
        value = opaque_style(value)
    elif name in OPACITY_KEYS and value.strip() != '1':
        lead = value[:len(value) - len(value.lstrip())]
        trail = value[len(value.rstrip()):]
        value = f'{lead}1{trail}'
    else:
        value = strip_color_alpha(value)
    return value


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
            key, value = line.split('=', 1)
            key = key.strip()
            if section == '%General' and (key in GENERAL_FALSE or key == 'reduce_window_opacity'):
                found.add(key)
                out.append(f'{key}={0 if key == "reduce_window_opacity" else "false"}\n')
                continue
            if section == 'Hacks' and (
                key in HACKS_FALSE
                or key.startswith(HACKS_FALSE_PREFIXES)
                or key == 'disabled_icon_opacity'
            ):
                found.add(key)
                new_value = '100' if key == 'disabled_icon_opacity' else 'false'
                out.append(f'{key}={new_value}\n')
                continue
        out.append(line)

    expected = (
        set(GENERAL_FALSE)
        | {'reduce_window_opacity'}
        | set(HACKS_FALSE)
        | {
            'transparent_ktitle_label',
            'transparent_dolphin_view',
            'transparent_pcmanfm_sidepane',
            'transparent_pcmanfm_view',
            'transparent_menutitle',
            'disabled_icon_opacity',
        }
    )
    missing = expected - found
    if missing:
        raise RuntimeError(f'{path}: missing expected keys: {", ".join(sorted(missing))}')

    text = strip_color_alpha(''.join(out))
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)

    validate_solid_kvconfig(path)


def validate_solid_kvconfig(path):
    with open(path, 'r', encoding='utf-8') as fh:
        text = fh.read()
    if HEX8_RE.search(text) or RGBA_RE.search(text):
        raise RuntimeError(f'{path}: alpha color remains after solid tweak')
    section = None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith('[') and stripped.endswith(']'):
            section = stripped[1:-1]
            continue
        if '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip()
        if section == '%General' and key in GENERAL_FALSE and value != 'false':
            raise RuntimeError(f'{path}: {key} is not false after solid tweak')
        if section == 'Hacks' and (
            key in HACKS_FALSE or key.startswith(HACKS_FALSE_PREFIXES)
        ) and value != 'false':
            raise RuntimeError(f'{path}: {key} is not false after solid tweak')
        if section == 'Hacks' and key == 'disabled_icon_opacity' and value != '100':
            raise RuntimeError(f'{path}: disabled_icon_opacity is not 100 after solid tweak')


def validate_solid_svg(text, path):
    root = ET.fromstring(text)
    seen = set()
    for elem in root.iter():
        elem_id = elem.get('id')
        if elem_id:
            if elem_id in seen:
                raise RuntimeError(f'{path}: duplicate id {elem_id}')
            seen.add(elem_id)
        for name, value in elem.attrib.items():
            local_name = name.rsplit('}', 1)[-1]
            if local_name == 'style':
                for item in value.split(';'):
                    if ':' not in item:
                        continue
                    key, prop_value = item.split(':', 1)
                    key = key.strip()
                    if key in OPACITY_KEYS or key.endswith('-opacity'):
                        if prop_value.strip() != '1':
                            raise RuntimeError(f'{path}: {key} remains {prop_value.strip()}')
            elif local_name in OPACITY_KEYS and value.strip() != '1':
                raise RuntimeError(f'{path}: {local_name} remains {value.strip()}')
            elif HEX8_RE.search(value) or RGBA_RE.search(value):
                raise RuntimeError(f'{path}: alpha color remains in {local_name}')
    if HEX8_RE.search(text) or RGBA_RE.search(text):
        raise RuntimeError(f'{path}: alpha color remains after solid tweak')


def apply_solid_svg(path):
    with open(path, 'r', encoding='utf-8') as fh:
        text = fh.read()

    # Validate the source first so malformed input fails before editing.
    ET.fromstring(text)

    attr_re = re.compile(
        r'(?P<head>(?<![:\w-])[A-Za-z_][-A-Za-z0-9_:.]*\s*=\s*")(?P<value>[^"]*)(?P<tail>")'
    )

    def fix_tag(tag_match):
        tag = tag_match.group(0)

        def fix_attr(attr_match):
            head = attr_match.group('head')
            name = head.split('=', 1)[0].strip()
            value = attr_match.group('value')
            new_value = opaque_attr_value(name, value)
            if new_value == value:
                return attr_match.group(0)
            return head + new_value + attr_match.group('tail')

        return attr_re.sub(fix_attr, tag)

    tag_re = re.compile(
        r'<!--.*?-->|<!\[CDATA\[.*?\]\]>|<\?.*?\?>|</?[A-Za-z_][^>]*>',
        re.S,
    )

    def replace_tag(match):
        tag = match.group(0)
        if tag.startswith(('<!--', '<![CDATA[', '<?', '</')):
            return tag
        return fix_tag(match)

    new_text = tag_re.sub(replace_tag, text)
    validate_solid_svg(new_text, path)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(new_text)


def apply_solid_colors(path):
    with open(path, 'r', encoding='utf-8') as fh:
        text = fh.read()
    new_text = strip_color_alpha(text)
    if HEX8_RE.search(new_text) or RGBA_RE.search(new_text):
        raise RuntimeError(f'{path}: alpha color remains after solid tweak')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(new_text)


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
    colors = list(iter_files(args.dirs, '.colors'))
    if not kvconfigs or not svgs:
        print('apply-tweaks: no .kvconfig or .svg files found', file=sys.stderr)
        return 1

    for path in kvconfigs:
        apply_solid_kvconfig(path)
    for path in svgs:
        apply_solid_svg(path)
    for path in colors:
        apply_solid_colors(path)
    return 0


if __name__ == '__main__':
    sys.exit(main())

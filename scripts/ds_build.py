# -*- coding: utf-8 -*-
"""Build a Decent Sampler VST3 state from a full .dspreset (preserving effects/buses/ui)."""
import re
from xml.sax.saxutils import escape as _xesc
from ds_state import unpack, pack, b64_decode, b64_encode

ROOT_ATTR_RE = re.compile(r"(<DecentSampler\b[^>]*?)(/?>)", re.S)


def _attrs_to_dict(tag):
    return dict(re.findall(r'([\w:.-]+)="([^"]*)"', tag))


def _esc(v):
    return _xesc(v, {'"': "&quot;"})


def _dict_to_attrs(d):
    return " ".join('%s="%s"' % (k, _esc(v)) for k, v in d.items())


def build_full_state(template_state, preset_text, sample_path, name="preset"):
    outer_xml, outer_tail = unpack(template_state)
    outer = outer_xml.decode("utf-8")
    m = re.search(r"<IComponent>(.*?)</IComponent>", outer, re.S)
    inner_xml, inner_tail = unpack(b64_decode(m.group(1).strip()))
    template_inner = inner_xml.decode("utf-8")

    tm = ROOT_ATTR_RE.search(template_inner)
    tattrs = _attrs_to_dict(tm.group(1)) if tm else {}

    pm = ROOT_ATTR_RE.search(preset_text)
    if not pm:
        raise ValueError("no <DecentSampler> root in preset")
    preset_attrs = _attrs_to_dict(pm.group(1))

    merged = dict(tattrs)
    merged.update(preset_attrs)
    merged["_presetName"] = name
    merged["_samplePath"] = sample_path.replace("\\", "/")

    body = preset_text[pm.start():].lstrip("\ufeff").strip()
    body = ROOT_ATTR_RE.sub(lambda mm: "<DecentSampler " + _dict_to_attrs(merged) + ">", body, count=1)

    new_inner = pack(body.encode("utf-8"), inner_tail)
    outer = outer[:m.start(1)] + b64_encode(new_inner) + outer[m.end(1):]
    return pack(outer.encode("utf-8"), outer_tail)


def build_groups_state(template_state, preset_text, sample_path, name="preset"):
    """Fallback: swap only <groups> (with attributes allowed) into the template inner XML."""
    outer_xml, outer_tail = unpack(template_state)
    outer = outer_xml.decode("utf-8")
    m = re.search(r"<IComponent>(.*?)</IComponent>", outer, re.S)
    inner_xml, inner_tail = unpack(b64_decode(m.group(1).strip()))
    inner = inner_xml.decode("utf-8")
    gm = re.search(r"<groups\b[^>]*>.*?</groups>", preset_text, re.S)
    if not gm:
        raise ValueError("no <groups>...</groups> in preset")
    groups = gm.group(0)
    inner = re.sub(r"<groups\s*/>|<groups\b[^>]*>.*?</groups>", lambda _: groups, inner, count=1, flags=re.S)
    sp = _esc(sample_path.replace("\\", "/"))
    inner = re.sub(r'_samplePath="[^"]*"', lambda _: '_samplePath="%s"' % sp, inner)
    inner = re.sub(r'_presetName="[^"]*"', lambda _: '_presetName="%s"' % _esc(name), inner)
    new_inner = pack(inner.encode("utf-8"), inner_tail)
    outer = outer[:m.start(1)] + b64_encode(new_inner) + outer[m.end(1):]
    return pack(outer.encode("utf-8"), outer_tail)

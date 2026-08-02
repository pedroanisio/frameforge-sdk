"""Every authorable contract key, named — GENERATED, do not edit.

Written by ``tooling/gen_field_types.py`` from the ``frameforge-api``
contract; ``tests/test_field_types.py`` fails if this file and a fresh
generation disagree. Regenerate with::

    python tooling/gen_field_types.py

These are the `Unpack` (PEP 692) vocabulary behind the SDK's ``**fields``
bags: a key that is not in the contract is rejected by a type checker where
it is typed, and a key that IS in the contract completes in an editor.

Values are typed only where the contract's own type is a plain scalar; the
rest are ``Any``, because reproducing them would mean importing the contract
at runtime. The contract still checks every value at ``build()``.

Note on aliases: keys are the contract's FIELD names. Where a field is
aliased (``Line.from_`` is authored as ``from``), the contract accepts the
field name too, so ``from_=[0, 0]`` both type-checks and validates.
"""
from __future__ import annotations

from typing import Any, TypedDict

__all__ = [
    "AnchorObjectFields",
    "AppearancePassFields",
    "AssetDefFields",
    "BackgroundLayerFields",
    "BaselineGridFields",
    "BibliographyFlowFields",
    "BlockFlowFields",
    "BloomEffectFields",
    "BorderSideFields",
    "BreakFieldsFields",
    "BulletListFields",
    "CanvasObjectFields",
    "CellFields",
    "CircleFields",
    "CiteInlineFields",
    "ClipPathFields",
    "ClipSpecFields",
    "CmykColorFields",
    "CodeFlowFields",
    "CodeInlineFields",
    "ColorProfileDefFields",
    "ColumnBreakFlowFields",
    "ColumnSpecFields",
    "ConnectorFields",
    "ConnectorEndpointFields",
    "ConnectorLabelFields",
    "ConnectorRouteFields",
    "CounterDefFields",
    "CurveFields",
    "DefsFields",
    "DimensionFields",
    "DocumentFields",
    "EffectObjectFields",
    "EffectStackEntryFields",
    "EllipseFields",
    "FigureFlowFields",
    "FilterFnFields",
    "FlowRegionFields",
    "FlowSectionFields",
    "FontDefFields",
    "FootnoteInlineFields",
    "GenerationParamsFields",
    "GenerativeObjectFields",
    "GradientFields",
    "GradientStopFields",
    "GrainEffectFields",
    "GroupFields",
    "HeadingFlowFields",
    "HumanizeFields",
    "IccColorFields",
    "IconFields",
    "ImageFields",
    "ImageFlowFields",
    "KeepTogetherFlowFields",
    "LayerFields",
    "LayoutFields",
    "LineFields",
    "LinkInlineFields",
    "ListFlowFields",
    "ListItemFlowFields",
    "MathFlowFields",
    "MathInlineFields",
    "MatteSpecFields",
    "NumberFields",
    "ObjBaseFields",
    "OuterRingFields",
    "PageFields",
    "PageBreakFlowFields",
    "PageLinkFields",
    "PageMarginFields",
    "PageMasterFields",
    "ParagraphFlowFields",
    "PathFields",
    "PatternFields",
    "PolygonFields",
    "PolylineFields",
    "PostEffectsFields",
    "RectFields",
    "RefInlineFields",
    "RenderOutputFields",
    "RenderTargetFields",
    "RenderingContractFields",
    "RotationFields",
    "RubyInlineFields",
    "RunningFields",
    "ShadowFields",
    "SizingFields",
    "SpacerFlowFields",
    "SpanFields",
    "SpotColorFields",
    "StarFields",
    "StringSetFields",
    "StrokeStyleFields",
    "StyleFields",
    "SymbolDefFields",
    "TableFlowFields",
    "TableObjectFields",
    "TargetAdjustmentsFields",
    "TextFields",
    "TextContractFields",
    "TextDecorationFields",
    "TextStyleFields",
    "TocFlowFields",
    "TokensFields",
    "TransformFnFields",
    "UMLActionFields",
    "UMLActivationBarFields",
    "UMLActivityNodeObjectFields",
    "UMLActorObjectFields",
    "UMLArtifactBoxFields",
    "UMLClassifierBoxFields",
    "UMLComponentBoxFields",
    "UMLFragmentFrameFields",
    "UMLLifelineFields",
    "UMLLollipopFields",
    "UMLMarkerGlyphFields",
    "UMLNodeBoxFields",
    "UMLPseudostateObjectFields",
    "UMLSocketFields",
    "UMLStateBoxFields",
    "UMLSwimlaneFields",
    "UMLTimingLaneFields",
    "UMLVisualBaseFields",
    "UrlImageFields",
    "WarichuInlineFields",
    "FIELD_TYPES",
    "NAMED_KEYS",
    "unnamed_keys",
]


class AnchorObjectFields(TypedDict, total=False):
    """Keys of the contract's ``AnchorObject``."""

    port: str
    ref: str


class AppearancePassFields(TypedDict, total=False):
    """Keys of the contract's ``AppearancePass``."""

    fill: Any
    opacity: Any
    stroke: Any
    stroke_style: Any


class AssetDefFields(TypedDict, total=False):
    """Keys of the contract's ``AssetDef``."""

    hash: str
    kind: Any
    media_type: str
    src: str


class BackgroundLayerFields(TypedDict, total=False):
    """Keys of the contract's ``BackgroundLayer``."""

    clip: Any
    color: Any
    image: Any
    position: str
    repeat: Any
    size: Any


class BaselineGridFields(TypedDict, total=False):
    """Keys of the contract's ``BaselineGrid``."""

    increment: Any
    relative_to: Any
    start: Any


class BibliographyFlowFields(TypedDict, total=False):
    """Keys of the contract's ``BibliographyFlow``."""

    break_after: Any
    break_before: Any
    break_inside: Any
    csl: str
    entries: Any
    id: str
    source: str
    title: str
    type: Any


class BlockFlowFields(TypedDict, total=False):
    """Keys of the contract's ``BlockFlow``."""

    break_after: Any
    break_before: Any
    break_inside: Any
    children: Any
    fill: Any
    id: str
    padding: Any
    role: str
    stroke: Any
    stroke_style: Any
    style: Any
    type: Any


class BloomEffectFields(TypedDict, total=False):
    """Keys of the contract's ``BloomEffect``."""

    radius: float
    strength: float
    threshold: float


class BorderSideFields(TypedDict, total=False):
    """Keys of the contract's ``BorderSide``."""

    color: Any
    style: Any
    width: Any


class BreakFieldsFields(TypedDict, total=False):
    """Keys of the contract's ``BreakFields``."""

    break_after: Any
    break_before: Any
    break_inside: Any


class BulletListFields(TypedDict, total=False):
    """Keys of the contract's ``BulletList``."""

    appearance: Any
    bind: str
    box: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    gap: float
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    indent: float
    items: Any
    marker: str
    marker_color: Any
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class CanvasObjectFields(TypedDict, total=False):
    """Keys of the contract's ``CanvasObject``."""

    background: Any
    bleed: Any
    margin: Any
    orientation: Any
    preset: Any
    size: Any
    spread: bool
    units: Any


class CellFields(TypedDict, total=False):
    """Keys of the contract's ``Cell``."""

    content: str
    span: Any
    style: Any


class CircleFields(TypedDict, total=False):
    """Keys of the contract's ``Circle``."""

    appearance: Any
    bind: str
    box: Any
    center: float
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    r: float
    rotation: Any
    shadow: Any
    sizing: Any
    stroke: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class CiteInlineFields(TypedDict, total=False):
    """Keys of the contract's ``CiteInline``."""

    key: Any
    kind: Any
    locator: str
    mode: Any
    prefix: str
    suppress_author: bool


class ClipPathFields(TypedDict, total=False):
    """Keys of the contract's ``ClipPath``."""

    args: Any
    shape: Any


class ClipSpecFields(TypedDict, total=False):
    """Keys of the contract's ``ClipSpec``."""

    radius: Any
    shape: Any


class CmykColorFields(TypedDict, total=False):
    """Keys of the contract's ``CmykColor``."""

    c: float
    k: float
    m: float
    name: str
    space: Any
    y: float


class CodeFlowFields(TypedDict, total=False):
    """Keys of the contract's ``CodeFlow``."""

    break_after: Any
    break_before: Any
    break_inside: Any
    language: str
    line_numbers: bool
    source: str
    style: Any
    type: Any


class CodeInlineFields(TypedDict, total=False):
    """Keys of the contract's ``CodeInline``."""

    kind: Any
    text: str


class ColorProfileDefFields(TypedDict, total=False):
    """Keys of the contract's ``ColorProfileDef``."""

    hash: str
    name: str
    rendering_intent: Any
    space: Any
    src: str
    total_ink_limit: float


class ColumnBreakFlowFields(TypedDict, total=False):
    """Keys of the contract's ``ColumnBreakFlow``."""

    type: Any


class ColumnSpecFields(TypedDict, total=False):
    """Keys of the contract's ``ColumnSpec``."""

    align: Any
    label: str
    width: Any


class ConnectorFields(TypedDict, total=False):
    """Keys of the contract's ``Connector``."""

    appearance: Any
    bind: str
    box: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    from_: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    label: Any
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    route: Any
    shadow: Any
    sizing: Any
    stroke: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    to: Any
    type: Any
    z: float


class ConnectorEndpointFields(TypedDict, total=False):
    """Keys of the contract's ``ConnectorEndpoint``."""

    offset: float
    point: Any
    port: str
    ref: str
    side: Any


class ConnectorLabelFields(TypedDict, total=False):
    """Keys of the contract's ``ConnectorLabel``."""

    box: Any
    style: Any
    text: str


class ConnectorRouteFields(TypedDict, total=False):
    """Keys of the contract's ``ConnectorRoute``."""

    kind: Any
    points: Any


class CounterDefFields(TypedDict, total=False):
    """Keys of the contract's ``CounterDef``."""

    format: Any
    reset_with: str
    start: int


class CurveFields(TypedDict, total=False):
    """Keys of the contract's ``Curve``."""

    appearance: Any
    bind: str
    box: Any
    construction: bool
    containment: Any
    control1: Any
    control2: Any
    decorative: bool
    effects: Any
    fill: Any
    fill_opacity: Any
    from_: float
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    to: float
    type: Any
    z: float


class DefsFields(TypedDict, total=False):
    """Keys of the contract's ``Defs``."""

    assets: Any
    baseline_grid: Any
    color_profiles: Any
    components: Any
    counters: Any
    data: Any
    masters: Any
    ontology: Any
    params: Any
    symbols: Any
    tokens: Any


class DimensionFields(TypedDict, total=False):
    """Keys of the contract's ``Dimension``."""

    appearance: Any
    arrows: Any
    bind: str
    box: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    from_: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: Any
    matte: Any
    meta: Any
    name: str
    offset: Any
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    prefix: str
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    suffix: str
    text: str
    text_style: str
    to: Any
    type: Any
    value: Any
    z: float


class DocumentFields(TypedDict, total=False):
    """Keys of the contract's ``Document``."""

    defs: Any
    description: str
    dsl: Any
    humanize: Any
    lang: str
    meta: Any
    pages: Any
    profile: Any
    targets: Any
    text_contract: Any
    title: str
    version: str


class EffectObjectFields(TypedDict, total=False):
    """Keys of the contract's ``EffectObject``."""

    blur: float
    color: Any
    dx: float
    dy: float
    opacity: Any


class EffectStackEntryFields(TypedDict, total=False):
    """Keys of the contract's ``EffectStackEntry``."""

    blur: float
    color: Any
    dx: float
    dy: float
    kind: Any
    opacity: Any
    preset: str


class EllipseFields(TypedDict, total=False):
    """Keys of the contract's ``Ellipse``."""

    appearance: Any
    bind: str
    box: Any
    center: float
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    rx: float
    ry: float
    shadow: Any
    sizing: Any
    stroke: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class FigureFlowFields(TypedDict, total=False):
    """Keys of the contract's ``FigureFlow``."""

    actual_text: str
    align: Any
    alt: str
    break_after: Any
    break_before: Any
    break_inside: Any
    caption: Any
    credit: Any
    id: str
    number: Any
    object: Any
    size: Any
    type: Any
    units: Any


class FilterFnFields(TypedDict, total=False):
    """Keys of the contract's ``FilterFn``."""

    azimuth: Any
    base_frequency: Any
    diffuse_constant: Any
    elevation: Any
    fn: Any
    lighting_color: Any
    mode: str
    num_octaves: int
    opacity: Any
    points_at_x: Any
    points_at_y: Any
    points_at_z: Any
    scale: Any
    seed: int
    shadow: Any
    specular_constant: Any
    specular_exponent: Any
    stitch_tiles: Any
    surface_scale: Any
    type: Any
    value: Any
    x: Any
    x_channel: Any
    y: Any
    y_channel: Any
    z: Any


class FlowRegionFields(TypedDict, total=False):
    """Keys of the contract's ``FlowRegion``."""

    box: Any
    column_fill: Any
    column_gap: Any
    column_rule: Any
    columns: int
    id: str
    next: str


class FlowSectionFields(TypedDict, total=False):
    """Keys of the contract's ``FlowSection``."""

    id: str
    lang: str
    links: Any
    master: str
    media: Any
    meta: Any
    mode: Any
    page_numbering: Any
    semantic: Any
    story: Any


class FontDefFields(TypedDict, total=False):
    """Keys of the contract's ``FontDef``."""

    fallback: Any
    family: str
    hash: str
    src: str
    style: Any
    weight: Any


class FootnoteInlineFields(TypedDict, total=False):
    """Keys of the contract's ``FootnoteInline``."""

    content: Any
    id: str
    kind: Any
    placement: Any


class GenerationParamsFields(TypedDict, total=False):
    """Keys of the contract's ``GenerationParams``."""

    seed: int
    size: Any
    style: str


class GenerativeObjectFields(TypedDict, total=False):
    """Keys of the contract's ``GenerativeObject``."""

    actual_text: str
    alt: str
    appearance: Any
    bind: str
    box: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: Any
    matte: Any
    meta: Any
    model: str
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    params: Any
    ports: Any
    prompt: str
    regenerate: bool
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class GradientFields(TypedDict, total=False):
    """Keys of the contract's ``Gradient``."""

    angle: Any
    at: Any
    focal: Any
    from_: Any
    kind: Any
    line: Any
    meta: Any
    radius: float
    repeating: bool
    shape: Any
    stops: Any


class GradientStopFields(TypedDict, total=False):
    """Keys of the contract's ``GradientStop``."""

    color: Any
    opacity: Any
    position: Any


class GrainEffectFields(TypedDict, total=False):
    """Keys of the contract's ``GrainEffect``."""

    amount: float
    monochrome: bool
    seed: int


class GroupFields(TypedDict, total=False):
    """Keys of the contract's ``Group``."""

    appearance: Any
    bind: str
    box: Any
    children: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    layout: Any
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class HeadingFlowFields(TypedDict, total=False):
    """Keys of the contract's ``HeadingFlow``."""

    break_after: Any
    break_before: Any
    break_inside: Any
    id: str
    lang: str
    level: int
    number: Any
    set_string: Any
    style: Any
    text: str
    type: Any


class HumanizeFields(TypedDict, total=False):
    """Keys of the contract's ``Humanize``."""

    drift_deg: float
    enabled: bool
    grain: float
    opacity: float
    roughen: float
    seed: int
    weight: float


class IccColorFields(TypedDict, total=False):
    """Keys of the contract's ``IccColor``."""

    components: float
    fallback: str
    profile: str
    space: Any


class IconFields(TypedDict, total=False):
    """Keys of the contract's ``Icon``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    font: str
    glow: Any
    glyph: str
    grid_span: Any
    humanize: Any
    id: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    size: float
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class ImageFields(TypedDict, total=False):
    """Keys of the contract's ``Image``."""

    actual_text: str
    alt: str
    appearance: Any
    bind: str
    box: Any
    clip: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    placeholder: bool
    ports: Any
    preserve_aspect_ratio: Any
    radius: Any
    rotation: Any
    shadow: Any
    sizing: Any
    src: str
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class ImageFlowFields(TypedDict, total=False):
    """Keys of the contract's ``ImageFlow``."""

    actual_text: str
    alt: str
    break_after: Any
    break_before: Any
    break_inside: Any
    caption: Any
    credit: Any
    height: Any
    preserve_aspect_ratio: Any
    src: str
    type: Any
    width: Any


class KeepTogetherFlowFields(TypedDict, total=False):
    """Keys of the contract's ``KeepTogetherFlow``."""

    break_after: Any
    break_before: Any
    break_inside: Any
    children: Any
    type: Any


class LayerFields(TypedDict, total=False):
    """Keys of the contract's ``Layer``."""

    id: str
    objects: Any
    opacity: Any
    role: Any
    z: float


class LayoutFields(TypedDict, total=False):
    """Keys of the contract's ``Layout``."""

    align: Any
    column_gap: Any
    columns: int
    gap: Any
    justify: Any
    kind: Any
    padding: Any
    row_gap: Any


class LineFields(TypedDict, total=False):
    """Keys of the contract's ``Line``."""

    appearance: Any
    bind: str
    box: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    from_: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    to: Any
    type: Any
    z: float


class LinkInlineFields(TypedDict, total=False):
    """Keys of the contract's ``LinkInline``."""

    content: Any
    href: str
    kind: Any
    title: str


class ListFlowFields(TypedDict, total=False):
    """Keys of the contract's ``ListFlow``."""

    break_after: Any
    break_before: Any
    break_inside: Any
    indent: Any
    items: Any
    marker: str
    ordered: bool
    style: Any
    type: Any


class ListItemFlowFields(TypedDict, total=False):
    """Keys of the contract's ``ListItemFlow``."""

    spans: Any
    style: Any
    text: str


class MathFlowFields(TypedDict, total=False):
    """Keys of the contract's ``MathFlow``."""

    alt: str
    break_after: Any
    break_before: Any
    break_inside: Any
    id: str
    mathml: str
    number: Any
    tex: str
    type: Any


class MathInlineFields(TypedDict, total=False):
    """Keys of the contract's ``MathInline``."""

    kind: Any
    mathml: str
    tex: str


class MatteSpecFields(TypedDict, total=False):
    """Keys of the contract's ``MatteSpec``."""

    invert: bool
    mode: Any
    source: str


class NumberFields(TypedDict, total=False):
    """Keys of the contract's ``Number``."""

    format: Any
    parent: str
    prefix: str
    reset_with: str
    series: str
    suffix: str


class ObjBaseFields(TypedDict, total=False):
    """Keys of the contract's ``ObjBase``."""

    appearance: Any
    bind: str
    box: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    z: float


class OuterRingFields(TypedDict, total=False):
    """Keys of the contract's ``OuterRing``."""

    color: Any
    dash: Any
    gap: float
    offset: float
    opacity: Any
    width: float


class PageFields(TypedDict, total=False):
    """Keys of the contract's ``Page``."""

    canvas: Any
    id: str
    layers: Any
    links: Any
    master: str
    meta: Any
    mode: Any
    notes: str
    post: Any
    reading_order: Any
    rendering: Any
    semantic: Any
    side: Any


class PageBreakFlowFields(TypedDict, total=False):
    """Keys of the contract's ``PageBreakFlow``."""

    type: Any


class PageLinkFields(TypedDict, total=False):
    """Keys of the contract's ``PageLink``."""

    external: bool
    label: str
    relation: Any
    to: str


class PageMarginFields(TypedDict, total=False):
    """Keys of the contract's ``PageMargin``."""

    bottom: Any
    gutter: Any
    inside: Any
    left: Any
    outside: Any
    right: Any
    top: Any


class PageMasterFields(TypedDict, total=False):
    """Keys of the contract's ``PageMaster``."""

    canvas: Any
    fixed: Any
    footnote_area: Any
    margin: Any
    next: str
    regions: Any
    running: Any
    side: Any


class ParagraphFlowFields(TypedDict, total=False):
    """Keys of the contract's ``ParagraphFlow``."""

    break_after: Any
    break_before: Any
    break_inside: Any
    lang: str
    orphans: int
    spans: Any
    style: Any
    text: str
    type: Any
    widows: int


class PathFields(TypedDict, total=False):
    """Keys of the contract's ``Path``."""

    appearance: Any
    bind: str
    box: Any
    construction: bool
    containment: Any
    d: Any
    decorative: bool
    direction: Any
    effects: Any
    fill: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class PatternFields(TypedDict, total=False):
    """Keys of the contract's ``Pattern``."""

    angle: Any
    background: Any
    kind: Any
    pattern: Any
    spacing: Any
    stroke: Any


class PolygonFields(TypedDict, total=False):
    """Keys of the contract's ``Polygon``."""

    appearance: Any
    bind: str
    box: Any
    construction: bool
    containment: Any
    decorative: bool
    direction: Any
    effects: Any
    fill: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    points: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class PolylineFields(TypedDict, total=False):
    """Keys of the contract's ``Polyline``."""

    appearance: Any
    bind: str
    box: Any
    closed: bool
    construction: bool
    containment: Any
    decorative: bool
    direction: Any
    effects: Any
    fill: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    points: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class PostEffectsFields(TypedDict, total=False):
    """Keys of the contract's ``PostEffects``."""

    bloom: Any
    blur: float
    grain: Any


class RectFields(TypedDict, total=False):
    """Keys of the contract's ``Rect``."""

    appearance: Any
    bind: str
    box: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    radius: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class RefInlineFields(TypedDict, total=False):
    """Keys of the contract's ``RefInline``."""

    kind: Any
    show: Any
    target: str


class RenderOutputFields(TypedDict, total=False):
    """Keys of the contract's ``RenderOutput``."""

    background: Any
    bleed_marks: bool
    color_bars: bool
    color_profile: str
    color_space: Any
    crop_marks: bool
    dpi: float
    font_embedding: Any
    format: Any
    output_intent: Any
    page_information: bool
    quality: Any
    registration_marks: bool
    scale: float


class RenderTargetFields(TypedDict, total=False):
    """Keys of the contract's ``RenderTarget``."""

    adjustments: Any
    canvas: Any
    name: str
    output: Any


class RenderingContractFields(TypedDict, total=False):
    """Keys of the contract's ``RenderingContract``."""

    baseline_grid: Any
    coordinate_mode: Any
    debug_boxes: bool
    preserve_manual_line_breaks: bool
    semantics: Any
    text: Any
    typography: Any


class RotationFields(TypedDict, total=False):
    """Keys of the contract's ``Rotation``."""

    angle: float
    center: Any


class RubyInlineFields(TypedDict, total=False):
    """Keys of the contract's ``RubyInline``."""

    align: Any
    base: Any
    kind: Any
    position: Any
    size: Any
    text: Any


class RunningFields(TypedDict, total=False):
    """Keys of the contract's ``Running``."""

    footer: Any
    header: Any
    page_number: Any


class ShadowFields(TypedDict, total=False):
    """Keys of the contract's ``Shadow``."""

    blur: Any
    color: Any
    inset: bool
    offset_x: Any
    offset_y: Any
    spread: Any


class SizingFields(TypedDict, total=False):
    """Keys of the contract's ``Sizing``."""

    grow: float
    height: Any
    max: Any
    min: Any
    width: Any


class SpacerFlowFields(TypedDict, total=False):
    """Keys of the contract's ``SpacerFlow``."""

    height: Any
    type: Any


class SpanFields(TypedDict, total=False):
    """Keys of the contract's ``Span``."""

    lang: str
    style: Any
    text: str


class SpotColorFields(TypedDict, total=False):
    """Keys of the contract's ``SpotColor``."""

    alternate: Any
    name: str
    space: Any
    system: Any
    tint: Any


class StarFields(TypedDict, total=False):
    """Keys of the contract's ``Star``."""

    appearance: Any
    bind: str
    box: Any
    center: float
    construction: bool
    containment: Any
    decorative: bool
    direction: Any
    effects: Any
    fill: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    inner_radius: float
    inner_roundness: Any
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_radius: float
    outer_ring: Any
    outer_roundness: Any
    overlap: Any
    points: int
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    star_type: Any
    stroke: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class StringSetFields(TypedDict, total=False):
    """Keys of the contract's ``StringSet``."""

    name: str
    value: str


class StrokeStyleFields(TypedDict, total=False):
    """Keys of the contract's ``StrokeStyle``."""

    align: Any
    align_to_baseline: bool
    arrow_end: Any
    arrow_start: Any
    backdrop_filter: Any
    background: Any
    background_blend_mode: Any
    background_clip: Any
    background_color: Any
    background_image: Any
    background_origin: Any
    background_position: str
    background_repeat: Any
    background_size: Any
    bold: bool
    border: Any
    border_bottom: Any
    border_left: Any
    border_radius: Any
    border_right: Any
    border_top: Any
    box_shadow: Any
    box_sizing: Any
    class_: Any
    clip_path: Any
    color: Any
    css: str
    dash: Any
    direction: Any
    fill: Any
    fill_rule: Any
    filter: Any
    font: str
    font_family: Any
    font_feature_settings: str
    font_kerning: Any
    font_size: Any
    font_stretch: Any
    font_style: Any
    font_variant: str
    font_variant_caps: Any
    font_variant_ligatures: str
    font_variant_numeric: str
    font_variation_settings: str
    font_weight: Any
    hanging_punctuation: Any
    height: Any
    hyphenate_character: str
    hyphenate_limit_chars: Any
    hyphens: Any
    isolation: Any
    italic: bool
    letter_spacing: Any
    line_clamp: int
    line_height: Any
    margin: Any
    mask: Any
    max_height: Any
    max_lines: int
    max_width: Any
    min_font_size: float
    min_height: Any
    min_width: Any
    mix_blend_mode: Any
    opacity: Any
    outline: Any
    outline_offset: Any
    overflow: Any
    overflow_wrap: Any
    overflow_x: Any
    overflow_y: Any
    overprint: Any
    overprint_mode: Any
    padding: Any
    paint_order: str
    perspective: Any
    radius: Any
    size: Any
    stroke: Any
    stroke_dasharray: Any
    stroke_dashoffset: Any
    stroke_linecap: Any
    stroke_linejoin: Any
    stroke_miterlimit: float
    stroke_width: Any
    tab_size: Any
    text_align: Any
    text_align_last: Any
    text_decoration: Any
    text_indent: Any
    text_overflow: Any
    text_shadow: Any
    text_transform: Any
    text_wrap: Any
    transform: Any
    transform_box: Any
    transform_origin: Any
    unicode_bidi: Any
    v_align: Any
    vector_effect: Any
    vertical_align: Any
    visibility: Any
    weight: Any
    white_space: Any
    width: Any
    word_break: Any
    word_spacing: Any
    wrap: bool
    writing_mode: Any
    z_index: int


class StyleFields(TypedDict, total=False):
    """Keys of the contract's ``Style``."""

    align: Any
    align_to_baseline: bool
    arrow_end: Any
    arrow_start: Any
    backdrop_filter: Any
    background: Any
    background_blend_mode: Any
    background_clip: Any
    background_color: Any
    background_image: Any
    background_origin: Any
    background_position: str
    background_repeat: Any
    background_size: Any
    bold: bool
    border: Any
    border_bottom: Any
    border_left: Any
    border_radius: Any
    border_right: Any
    border_top: Any
    box_shadow: Any
    box_sizing: Any
    class_: Any
    clip_path: Any
    color: Any
    css: str
    dash: Any
    direction: Any
    fill: Any
    fill_rule: Any
    filter: Any
    font: str
    font_family: Any
    font_feature_settings: str
    font_kerning: Any
    font_size: Any
    font_stretch: Any
    font_style: Any
    font_variant: str
    font_variant_caps: Any
    font_variant_ligatures: str
    font_variant_numeric: str
    font_variation_settings: str
    font_weight: Any
    hanging_punctuation: Any
    height: Any
    hyphenate_character: str
    hyphenate_limit_chars: Any
    hyphens: Any
    isolation: Any
    italic: bool
    letter_spacing: Any
    line_clamp: int
    line_height: Any
    margin: Any
    mask: Any
    max_height: Any
    max_lines: int
    max_width: Any
    min_font_size: float
    min_height: Any
    min_width: Any
    mix_blend_mode: Any
    opacity: Any
    outline: Any
    outline_offset: Any
    overflow: Any
    overflow_wrap: Any
    overflow_x: Any
    overflow_y: Any
    overprint: Any
    overprint_mode: Any
    padding: Any
    paint_order: str
    perspective: Any
    radius: Any
    size: Any
    stroke: Any
    stroke_dasharray: Any
    stroke_dashoffset: Any
    stroke_linecap: Any
    stroke_linejoin: Any
    stroke_miterlimit: float
    stroke_width: Any
    tab_size: Any
    text_align: Any
    text_align_last: Any
    text_decoration: Any
    text_indent: Any
    text_overflow: Any
    text_shadow: Any
    text_transform: Any
    text_wrap: Any
    transform: Any
    transform_box: Any
    transform_origin: Any
    unicode_bidi: Any
    v_align: Any
    vector_effect: Any
    vertical_align: Any
    visibility: Any
    weight: Any
    white_space: Any
    width: Any
    word_break: Any
    word_spacing: Any
    wrap: bool
    writing_mode: Any
    z_index: int


class SymbolDefFields(TypedDict, total=False):
    """Keys of the contract's ``SymbolDef``."""

    content: Any
    description: str
    meta: Any
    viewbox: Any


class TableFlowFields(TypedDict, total=False):
    """Keys of the contract's ``TableFlow``."""

    break_after: Any
    break_before: Any
    break_inside: Any
    caption: Any
    cell_padding: Any
    columns: Any
    credit: Any
    header: Any
    header_height: Any
    id: str
    number: Any
    row_height: Any
    rows: Any
    style: Any
    type: Any
    zebra: bool


class TableObjectFields(TypedDict, total=False):
    """Keys of the contract's ``TableObject``."""

    appearance: Any
    bind: str
    box: Any
    cell_padding: Any
    columns: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    header: Any
    header_height: Any
    humanize: Any
    id: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    row_height: Any
    rows: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float
    zebra: bool


class TargetAdjustmentsFields(TypedDict, total=False):
    """Keys of the contract's ``TargetAdjustments``."""

    font_scale: float
    hide: Any
    padding_delta: float


class TextFields(TypedDict, total=False):
    """Keys of the contract's ``Text``."""

    appearance: Any
    bind: str
    box: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    field: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    spans: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    text: str
    type: Any
    z: float


class TextContractFields(TypedDict, total=False):
    """Keys of the contract's ``TextContract``."""

    line_clamp: int
    measure: Any
    min_font_size: float
    overflow: Any
    text_overflow: Any


class TextDecorationFields(TypedDict, total=False):
    """Keys of the contract's ``TextDecoration``."""

    color: Any
    line: Any
    style: Any
    thickness: Any


class TextStyleFields(TypedDict, total=False):
    """Keys of the contract's ``TextStyle``."""

    align: Any
    align_to_baseline: bool
    arrow_end: Any
    arrow_start: Any
    backdrop_filter: Any
    background: Any
    background_blend_mode: Any
    background_clip: Any
    background_color: Any
    background_image: Any
    background_origin: Any
    background_position: str
    background_repeat: Any
    background_size: Any
    bold: bool
    border: Any
    border_bottom: Any
    border_left: Any
    border_radius: Any
    border_right: Any
    border_top: Any
    box_shadow: Any
    box_sizing: Any
    class_: Any
    clip_path: Any
    color: Any
    css: str
    dash: Any
    direction: Any
    fill: Any
    fill_rule: Any
    filter: Any
    font: str
    font_family: Any
    font_feature_settings: str
    font_kerning: Any
    font_size: Any
    font_stretch: Any
    font_style: Any
    font_variant: str
    font_variant_caps: Any
    font_variant_ligatures: str
    font_variant_numeric: str
    font_variation_settings: str
    font_weight: Any
    hanging_punctuation: Any
    height: Any
    hyphenate_character: str
    hyphenate_limit_chars: Any
    hyphens: Any
    isolation: Any
    italic: bool
    letter_spacing: Any
    line_clamp: int
    line_height: Any
    margin: Any
    mask: Any
    max_height: Any
    max_lines: int
    max_width: Any
    min_font_size: float
    min_height: Any
    min_width: Any
    mix_blend_mode: Any
    opacity: Any
    outline: Any
    outline_offset: Any
    overflow: Any
    overflow_wrap: Any
    overflow_x: Any
    overflow_y: Any
    overprint: Any
    overprint_mode: Any
    padding: Any
    paint_order: str
    perspective: Any
    radius: Any
    size: Any
    stroke: Any
    stroke_dasharray: Any
    stroke_dashoffset: Any
    stroke_linecap: Any
    stroke_linejoin: Any
    stroke_miterlimit: float
    stroke_width: Any
    tab_size: Any
    text_align: Any
    text_align_last: Any
    text_decoration: Any
    text_indent: Any
    text_overflow: Any
    text_shadow: Any
    text_transform: Any
    text_wrap: Any
    transform: Any
    transform_box: Any
    transform_origin: Any
    unicode_bidi: Any
    v_align: Any
    vector_effect: Any
    vertical_align: Any
    visibility: Any
    weight: Any
    white_space: Any
    width: Any
    word_break: Any
    word_spacing: Any
    wrap: bool
    writing_mode: Any
    z_index: int


class TocFlowFields(TypedDict, total=False):
    """Keys of the contract's ``TocFlow``."""

    break_after: Any
    break_before: Any
    break_inside: Any
    leader: str
    level_indent: Any
    levels: Any
    number_width: Any
    of: Any
    style: Any
    title: str
    type: Any


class TokensFields(TypedDict, total=False):
    """Keys of the contract's ``Tokens``."""

    colors: Any
    fill_styles: Any
    fonts: Any
    glyph_map: Any
    stroke_styles: Any
    styles: Any
    text_styles: Any


class TransformFnFields(TypedDict, total=False):
    """Keys of the contract's ``TransformFn``."""

    args: Any
    fn: Any


class UMLActionFields(TypedDict, total=False):
    """Keys of the contract's ``UMLAction``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLActivationBarFields(TypedDict, total=False):
    """Keys of the contract's ``UMLActivationBar``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLActivityNodeObjectFields(TypedDict, total=False):
    """Keys of the contract's ``UMLActivityNodeObject``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLActorObjectFields(TypedDict, total=False):
    """Keys of the contract's ``UMLActorObject``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLArtifactBoxFields(TypedDict, total=False):
    """Keys of the contract's ``UMLArtifactBox``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLClassifierBoxFields(TypedDict, total=False):
    """Keys of the contract's ``UMLClassifierBox``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLComponentBoxFields(TypedDict, total=False):
    """Keys of the contract's ``UMLComponentBox``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLFragmentFrameFields(TypedDict, total=False):
    """Keys of the contract's ``UMLFragmentFrame``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLLifelineFields(TypedDict, total=False):
    """Keys of the contract's ``UMLLifeline``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLLollipopFields(TypedDict, total=False):
    """Keys of the contract's ``UMLLollipop``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLMarkerGlyphFields(TypedDict, total=False):
    """Keys of the contract's ``UMLMarkerGlyph``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    position: float
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLNodeBoxFields(TypedDict, total=False):
    """Keys of the contract's ``UMLNodeBox``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLPseudostateObjectFields(TypedDict, total=False):
    """Keys of the contract's ``UMLPseudostateObject``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLSocketFields(TypedDict, total=False):
    """Keys of the contract's ``UMLSocket``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLStateBoxFields(TypedDict, total=False):
    """Keys of the contract's ``UMLStateBox``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLSwimlaneFields(TypedDict, total=False):
    """Keys of the contract's ``UMLSwimlane``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLTimingLaneFields(TypedDict, total=False):
    """Keys of the contract's ``UMLTimingLane``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    type: Any
    z: float


class UMLVisualBaseFields(TypedDict, total=False):
    """Keys of the contract's ``UMLVisualBase``."""

    appearance: Any
    bind: str
    box: Any
    color: Any
    construction: bool
    containment: Any
    decorative: bool
    effects: Any
    fill_opacity: Any
    glow: Any
    grid_span: Any
    humanize: Any
    id: str
    kind: str
    label: str
    matte: Any
    meta: Any
    name: str
    opacity: Any
    outer_ring: Any
    overlap: Any
    ports: Any
    rotation: Any
    shadow: Any
    sizing: Any
    stroke_opacity: Any
    stroke_style: Any
    style: Any
    z: float


class UrlImageFields(TypedDict, total=False):
    """Keys of the contract's ``UrlImage``."""

    url: str


class WarichuInlineFields(TypedDict, total=False):
    """Keys of the contract's ``WarichuInline``."""

    brackets: Any
    content: Any
    kind: Any
    lines: int


#: Contract class name -> the TypedDict naming its keys.
FIELD_TYPES: dict[str, type] = {
    "AnchorObject": AnchorObjectFields,
    "AppearancePass": AppearancePassFields,
    "AssetDef": AssetDefFields,
    "BackgroundLayer": BackgroundLayerFields,
    "BaselineGrid": BaselineGridFields,
    "BibliographyFlow": BibliographyFlowFields,
    "BlockFlow": BlockFlowFields,
    "BloomEffect": BloomEffectFields,
    "BorderSide": BorderSideFields,
    "BreakFields": BreakFieldsFields,
    "BulletList": BulletListFields,
    "CanvasObject": CanvasObjectFields,
    "Cell": CellFields,
    "Circle": CircleFields,
    "CiteInline": CiteInlineFields,
    "ClipPath": ClipPathFields,
    "ClipSpec": ClipSpecFields,
    "CmykColor": CmykColorFields,
    "CodeFlow": CodeFlowFields,
    "CodeInline": CodeInlineFields,
    "ColorProfileDef": ColorProfileDefFields,
    "ColumnBreakFlow": ColumnBreakFlowFields,
    "ColumnSpec": ColumnSpecFields,
    "Connector": ConnectorFields,
    "ConnectorEndpoint": ConnectorEndpointFields,
    "ConnectorLabel": ConnectorLabelFields,
    "ConnectorRoute": ConnectorRouteFields,
    "CounterDef": CounterDefFields,
    "Curve": CurveFields,
    "Defs": DefsFields,
    "Dimension": DimensionFields,
    "Document": DocumentFields,
    "EffectObject": EffectObjectFields,
    "EffectStackEntry": EffectStackEntryFields,
    "Ellipse": EllipseFields,
    "FigureFlow": FigureFlowFields,
    "FilterFn": FilterFnFields,
    "FlowRegion": FlowRegionFields,
    "FlowSection": FlowSectionFields,
    "FontDef": FontDefFields,
    "FootnoteInline": FootnoteInlineFields,
    "GenerationParams": GenerationParamsFields,
    "GenerativeObject": GenerativeObjectFields,
    "Gradient": GradientFields,
    "GradientStop": GradientStopFields,
    "GrainEffect": GrainEffectFields,
    "Group": GroupFields,
    "HeadingFlow": HeadingFlowFields,
    "Humanize": HumanizeFields,
    "IccColor": IccColorFields,
    "Icon": IconFields,
    "Image": ImageFields,
    "ImageFlow": ImageFlowFields,
    "KeepTogetherFlow": KeepTogetherFlowFields,
    "Layer": LayerFields,
    "Layout": LayoutFields,
    "Line": LineFields,
    "LinkInline": LinkInlineFields,
    "ListFlow": ListFlowFields,
    "ListItemFlow": ListItemFlowFields,
    "MathFlow": MathFlowFields,
    "MathInline": MathInlineFields,
    "MatteSpec": MatteSpecFields,
    "Number": NumberFields,
    "ObjBase": ObjBaseFields,
    "OuterRing": OuterRingFields,
    "Page": PageFields,
    "PageBreakFlow": PageBreakFlowFields,
    "PageLink": PageLinkFields,
    "PageMargin": PageMarginFields,
    "PageMaster": PageMasterFields,
    "ParagraphFlow": ParagraphFlowFields,
    "Path": PathFields,
    "Pattern": PatternFields,
    "Polygon": PolygonFields,
    "Polyline": PolylineFields,
    "PostEffects": PostEffectsFields,
    "Rect": RectFields,
    "RefInline": RefInlineFields,
    "RenderOutput": RenderOutputFields,
    "RenderTarget": RenderTargetFields,
    "RenderingContract": RenderingContractFields,
    "Rotation": RotationFields,
    "RubyInline": RubyInlineFields,
    "Running": RunningFields,
    "Shadow": ShadowFields,
    "Sizing": SizingFields,
    "SpacerFlow": SpacerFlowFields,
    "Span": SpanFields,
    "SpotColor": SpotColorFields,
    "Star": StarFields,
    "StringSet": StringSetFields,
    "StrokeStyle": StrokeStyleFields,
    "Style": StyleFields,
    "SymbolDef": SymbolDefFields,
    "TableFlow": TableFlowFields,
    "TableObject": TableObjectFields,
    "TargetAdjustments": TargetAdjustmentsFields,
    "Text": TextFields,
    "TextContract": TextContractFields,
    "TextDecoration": TextDecorationFields,
    "TextStyle": TextStyleFields,
    "TocFlow": TocFlowFields,
    "Tokens": TokensFields,
    "TransformFn": TransformFnFields,
    "UMLAction": UMLActionFields,
    "UMLActivationBar": UMLActivationBarFields,
    "UMLActivityNodeObject": UMLActivityNodeObjectFields,
    "UMLActorObject": UMLActorObjectFields,
    "UMLArtifactBox": UMLArtifactBoxFields,
    "UMLClassifierBox": UMLClassifierBoxFields,
    "UMLComponentBox": UMLComponentBoxFields,
    "UMLFragmentFrame": UMLFragmentFrameFields,
    "UMLLifeline": UMLLifelineFields,
    "UMLLollipop": UMLLollipopFields,
    "UMLMarkerGlyph": UMLMarkerGlyphFields,
    "UMLNodeBox": UMLNodeBoxFields,
    "UMLPseudostateObject": UMLPseudostateObjectFields,
    "UMLSocket": UMLSocketFields,
    "UMLStateBox": UMLStateBoxFields,
    "UMLSwimlane": UMLSwimlaneFields,
    "UMLTimingLane": UMLTimingLaneFields,
    "UMLVisualBase": UMLVisualBaseFields,
    "UrlImage": UrlImageFields,
    "WarichuInline": WarichuInlineFields,
}

#: Contract class name -> its keys, sorted. The roster as data, for a doc
#: generator or an MCP server advertising what it can set.
NAMED_KEYS: dict[str, tuple[str, ...]] = {
    "AnchorObject": ("port", "ref",),
    "AppearancePass": ("fill", "opacity", "stroke", "stroke_style",),
    "AssetDef": ("hash", "kind", "media_type", "src",),
    "BackgroundLayer": ("clip", "color", "image", "position", "repeat", "size",),
    "BaselineGrid": ("increment", "relative_to", "start",),
    "BibliographyFlow": ("break_after", "break_before", "break_inside", "csl", "entries", "id", "source", "title", "type",),
    "BlockFlow": ("break_after", "break_before", "break_inside", "children", "fill", "id", "padding", "role", "stroke", "stroke_style", "style", "type",),
    "BloomEffect": ("radius", "strength", "threshold",),
    "BorderSide": ("color", "style", "width",),
    "BreakFields": ("break_after", "break_before", "break_inside",),
    "BulletList": ("appearance", "bind", "box", "construction", "containment", "decorative", "effects", "fill_opacity", "gap", "glow", "grid_span", "humanize", "id", "indent", "items", "marker", "marker_color", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "CanvasObject": ("background", "bleed", "margin", "orientation", "preset", "size", "spread", "units",),
    "Cell": ("content", "span", "style",),
    "Circle": ("appearance", "bind", "box", "center", "construction", "containment", "decorative", "effects", "fill", "fill_opacity", "glow", "grid_span", "humanize", "id", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "r", "rotation", "shadow", "sizing", "stroke", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "CiteInline": ("key", "kind", "locator", "mode", "prefix", "suppress_author",),
    "ClipPath": ("args", "shape",),
    "ClipSpec": ("radius", "shape",),
    "CmykColor": ("c", "k", "m", "name", "space", "y",),
    "CodeFlow": ("break_after", "break_before", "break_inside", "language", "line_numbers", "source", "style", "type",),
    "CodeInline": ("kind", "text",),
    "ColorProfileDef": ("hash", "name", "rendering_intent", "space", "src", "total_ink_limit",),
    "ColumnBreakFlow": ("type",),
    "ColumnSpec": ("align", "label", "width",),
    "Connector": ("appearance", "bind", "box", "construction", "containment", "decorative", "effects", "fill_opacity", "from_", "glow", "grid_span", "humanize", "id", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "route", "shadow", "sizing", "stroke", "stroke_opacity", "stroke_style", "style", "to", "type", "z",),
    "ConnectorEndpoint": ("offset", "point", "port", "ref", "side",),
    "ConnectorLabel": ("box", "style", "text",),
    "ConnectorRoute": ("kind", "points",),
    "CounterDef": ("format", "reset_with", "start",),
    "Curve": ("appearance", "bind", "box", "construction", "containment", "control1", "control2", "decorative", "effects", "fill", "fill_opacity", "from_", "glow", "grid_span", "humanize", "id", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke", "stroke_opacity", "stroke_style", "style", "to", "type", "z",),
    "Defs": ("assets", "baseline_grid", "color_profiles", "components", "counters", "data", "masters", "ontology", "params", "symbols", "tokens",),
    "Dimension": ("appearance", "arrows", "bind", "box", "construction", "containment", "decorative", "effects", "fill_opacity", "from_", "glow", "grid_span", "humanize", "id", "kind", "matte", "meta", "name", "offset", "opacity", "outer_ring", "overlap", "ports", "prefix", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "suffix", "text", "text_style", "to", "type", "value", "z",),
    "Document": ("defs", "description", "dsl", "humanize", "lang", "meta", "pages", "profile", "targets", "text_contract", "title", "version",),
    "EffectObject": ("blur", "color", "dx", "dy", "opacity",),
    "EffectStackEntry": ("blur", "color", "dx", "dy", "kind", "opacity", "preset",),
    "Ellipse": ("appearance", "bind", "box", "center", "construction", "containment", "decorative", "effects", "fill", "fill_opacity", "glow", "grid_span", "humanize", "id", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "rx", "ry", "shadow", "sizing", "stroke", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "FigureFlow": ("actual_text", "align", "alt", "break_after", "break_before", "break_inside", "caption", "credit", "id", "number", "object", "size", "type", "units",),
    "FilterFn": ("azimuth", "base_frequency", "diffuse_constant", "elevation", "fn", "lighting_color", "mode", "num_octaves", "opacity", "points_at_x", "points_at_y", "points_at_z", "scale", "seed", "shadow", "specular_constant", "specular_exponent", "stitch_tiles", "surface_scale", "type", "value", "x", "x_channel", "y", "y_channel", "z",),
    "FlowRegion": ("box", "column_fill", "column_gap", "column_rule", "columns", "id", "next",),
    "FlowSection": ("id", "lang", "links", "master", "media", "meta", "mode", "page_numbering", "semantic", "story",),
    "FontDef": ("fallback", "family", "hash", "src", "style", "weight",),
    "FootnoteInline": ("content", "id", "kind", "placement",),
    "GenerationParams": ("seed", "size", "style",),
    "GenerativeObject": ("actual_text", "alt", "appearance", "bind", "box", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "matte", "meta", "model", "name", "opacity", "outer_ring", "overlap", "params", "ports", "prompt", "regenerate", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "Gradient": ("angle", "at", "focal", "from_", "kind", "line", "meta", "radius", "repeating", "shape", "stops",),
    "GradientStop": ("color", "opacity", "position",),
    "GrainEffect": ("amount", "monochrome", "seed",),
    "Group": ("appearance", "bind", "box", "children", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "layout", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "HeadingFlow": ("break_after", "break_before", "break_inside", "id", "lang", "level", "number", "set_string", "style", "text", "type",),
    "Humanize": ("drift_deg", "enabled", "grain", "opacity", "roughen", "seed", "weight",),
    "IccColor": ("components", "fallback", "profile", "space",),
    "Icon": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "font", "glow", "glyph", "grid_span", "humanize", "id", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "size", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "Image": ("actual_text", "alt", "appearance", "bind", "box", "clip", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "placeholder", "ports", "preserve_aspect_ratio", "radius", "rotation", "shadow", "sizing", "src", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "ImageFlow": ("actual_text", "alt", "break_after", "break_before", "break_inside", "caption", "credit", "height", "preserve_aspect_ratio", "src", "type", "width",),
    "KeepTogetherFlow": ("break_after", "break_before", "break_inside", "children", "type",),
    "Layer": ("id", "objects", "opacity", "role", "z",),
    "Layout": ("align", "column_gap", "columns", "gap", "justify", "kind", "padding", "row_gap",),
    "Line": ("appearance", "bind", "box", "construction", "containment", "decorative", "effects", "fill_opacity", "from_", "glow", "grid_span", "humanize", "id", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke", "stroke_opacity", "stroke_style", "style", "to", "type", "z",),
    "LinkInline": ("content", "href", "kind", "title",),
    "ListFlow": ("break_after", "break_before", "break_inside", "indent", "items", "marker", "ordered", "style", "type",),
    "ListItemFlow": ("spans", "style", "text",),
    "MathFlow": ("alt", "break_after", "break_before", "break_inside", "id", "mathml", "number", "tex", "type",),
    "MathInline": ("kind", "mathml", "tex",),
    "MatteSpec": ("invert", "mode", "source",),
    "Number": ("format", "parent", "prefix", "reset_with", "series", "suffix",),
    "ObjBase": ("appearance", "bind", "box", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "z",),
    "OuterRing": ("color", "dash", "gap", "offset", "opacity", "width",),
    "Page": ("canvas", "id", "layers", "links", "master", "meta", "mode", "notes", "post", "reading_order", "rendering", "semantic", "side",),
    "PageBreakFlow": ("type",),
    "PageLink": ("external", "label", "relation", "to",),
    "PageMargin": ("bottom", "gutter", "inside", "left", "outside", "right", "top",),
    "PageMaster": ("canvas", "fixed", "footnote_area", "margin", "next", "regions", "running", "side",),
    "ParagraphFlow": ("break_after", "break_before", "break_inside", "lang", "orphans", "spans", "style", "text", "type", "widows",),
    "Path": ("appearance", "bind", "box", "construction", "containment", "d", "decorative", "direction", "effects", "fill", "fill_opacity", "glow", "grid_span", "humanize", "id", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "Pattern": ("angle", "background", "kind", "pattern", "spacing", "stroke",),
    "Polygon": ("appearance", "bind", "box", "construction", "containment", "decorative", "direction", "effects", "fill", "fill_opacity", "glow", "grid_span", "humanize", "id", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "points", "ports", "rotation", "shadow", "sizing", "stroke", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "Polyline": ("appearance", "bind", "box", "closed", "construction", "containment", "decorative", "direction", "effects", "fill", "fill_opacity", "glow", "grid_span", "humanize", "id", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "points", "ports", "rotation", "shadow", "sizing", "stroke", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "PostEffects": ("bloom", "blur", "grain",),
    "Rect": ("appearance", "bind", "box", "construction", "containment", "decorative", "effects", "fill", "fill_opacity", "glow", "grid_span", "humanize", "id", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "radius", "rotation", "shadow", "sizing", "stroke", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "RefInline": ("kind", "show", "target",),
    "RenderOutput": ("background", "bleed_marks", "color_bars", "color_profile", "color_space", "crop_marks", "dpi", "font_embedding", "format", "output_intent", "page_information", "quality", "registration_marks", "scale",),
    "RenderTarget": ("adjustments", "canvas", "name", "output",),
    "RenderingContract": ("baseline_grid", "coordinate_mode", "debug_boxes", "preserve_manual_line_breaks", "semantics", "text", "typography",),
    "Rotation": ("angle", "center",),
    "RubyInline": ("align", "base", "kind", "position", "size", "text",),
    "Running": ("footer", "header", "page_number",),
    "Shadow": ("blur", "color", "inset", "offset_x", "offset_y", "spread",),
    "Sizing": ("grow", "height", "max", "min", "width",),
    "SpacerFlow": ("height", "type",),
    "Span": ("lang", "style", "text",),
    "SpotColor": ("alternate", "name", "space", "system", "tint",),
    "Star": ("appearance", "bind", "box", "center", "construction", "containment", "decorative", "direction", "effects", "fill", "fill_opacity", "glow", "grid_span", "humanize", "id", "inner_radius", "inner_roundness", "matte", "meta", "name", "opacity", "outer_radius", "outer_ring", "outer_roundness", "overlap", "points", "ports", "rotation", "shadow", "sizing", "star_type", "stroke", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "StringSet": ("name", "value",),
    "StrokeStyle": ("align", "align_to_baseline", "arrow_end", "arrow_start", "backdrop_filter", "background", "background_blend_mode", "background_clip", "background_color", "background_image", "background_origin", "background_position", "background_repeat", "background_size", "bold", "border", "border_bottom", "border_left", "border_radius", "border_right", "border_top", "box_shadow", "box_sizing", "class_", "clip_path", "color", "css", "dash", "direction", "fill", "fill_rule", "filter", "font", "font_family", "font_feature_settings", "font_kerning", "font_size", "font_stretch", "font_style", "font_variant", "font_variant_caps", "font_variant_ligatures", "font_variant_numeric", "font_variation_settings", "font_weight", "hanging_punctuation", "height", "hyphenate_character", "hyphenate_limit_chars", "hyphens", "isolation", "italic", "letter_spacing", "line_clamp", "line_height", "margin", "mask", "max_height", "max_lines", "max_width", "min_font_size", "min_height", "min_width", "mix_blend_mode", "opacity", "outline", "outline_offset", "overflow", "overflow_wrap", "overflow_x", "overflow_y", "overprint", "overprint_mode", "padding", "paint_order", "perspective", "radius", "size", "stroke", "stroke_dasharray", "stroke_dashoffset", "stroke_linecap", "stroke_linejoin", "stroke_miterlimit", "stroke_width", "tab_size", "text_align", "text_align_last", "text_decoration", "text_indent", "text_overflow", "text_shadow", "text_transform", "text_wrap", "transform", "transform_box", "transform_origin", "unicode_bidi", "v_align", "vector_effect", "vertical_align", "visibility", "weight", "white_space", "width", "word_break", "word_spacing", "wrap", "writing_mode", "z_index",),
    "Style": ("align", "align_to_baseline", "arrow_end", "arrow_start", "backdrop_filter", "background", "background_blend_mode", "background_clip", "background_color", "background_image", "background_origin", "background_position", "background_repeat", "background_size", "bold", "border", "border_bottom", "border_left", "border_radius", "border_right", "border_top", "box_shadow", "box_sizing", "class_", "clip_path", "color", "css", "dash", "direction", "fill", "fill_rule", "filter", "font", "font_family", "font_feature_settings", "font_kerning", "font_size", "font_stretch", "font_style", "font_variant", "font_variant_caps", "font_variant_ligatures", "font_variant_numeric", "font_variation_settings", "font_weight", "hanging_punctuation", "height", "hyphenate_character", "hyphenate_limit_chars", "hyphens", "isolation", "italic", "letter_spacing", "line_clamp", "line_height", "margin", "mask", "max_height", "max_lines", "max_width", "min_font_size", "min_height", "min_width", "mix_blend_mode", "opacity", "outline", "outline_offset", "overflow", "overflow_wrap", "overflow_x", "overflow_y", "overprint", "overprint_mode", "padding", "paint_order", "perspective", "radius", "size", "stroke", "stroke_dasharray", "stroke_dashoffset", "stroke_linecap", "stroke_linejoin", "stroke_miterlimit", "stroke_width", "tab_size", "text_align", "text_align_last", "text_decoration", "text_indent", "text_overflow", "text_shadow", "text_transform", "text_wrap", "transform", "transform_box", "transform_origin", "unicode_bidi", "v_align", "vector_effect", "vertical_align", "visibility", "weight", "white_space", "width", "word_break", "word_spacing", "wrap", "writing_mode", "z_index",),
    "SymbolDef": ("content", "description", "meta", "viewbox",),
    "TableFlow": ("break_after", "break_before", "break_inside", "caption", "cell_padding", "columns", "credit", "header", "header_height", "id", "number", "row_height", "rows", "style", "type", "zebra",),
    "TableObject": ("appearance", "bind", "box", "cell_padding", "columns", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "header", "header_height", "humanize", "id", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "row_height", "rows", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z", "zebra",),
    "TargetAdjustments": ("font_scale", "hide", "padding_delta",),
    "Text": ("appearance", "bind", "box", "construction", "containment", "decorative", "effects", "field", "fill_opacity", "glow", "grid_span", "humanize", "id", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "spans", "stroke_opacity", "stroke_style", "style", "text", "type", "z",),
    "TextContract": ("line_clamp", "measure", "min_font_size", "overflow", "text_overflow",),
    "TextDecoration": ("color", "line", "style", "thickness",),
    "TextStyle": ("align", "align_to_baseline", "arrow_end", "arrow_start", "backdrop_filter", "background", "background_blend_mode", "background_clip", "background_color", "background_image", "background_origin", "background_position", "background_repeat", "background_size", "bold", "border", "border_bottom", "border_left", "border_radius", "border_right", "border_top", "box_shadow", "box_sizing", "class_", "clip_path", "color", "css", "dash", "direction", "fill", "fill_rule", "filter", "font", "font_family", "font_feature_settings", "font_kerning", "font_size", "font_stretch", "font_style", "font_variant", "font_variant_caps", "font_variant_ligatures", "font_variant_numeric", "font_variation_settings", "font_weight", "hanging_punctuation", "height", "hyphenate_character", "hyphenate_limit_chars", "hyphens", "isolation", "italic", "letter_spacing", "line_clamp", "line_height", "margin", "mask", "max_height", "max_lines", "max_width", "min_font_size", "min_height", "min_width", "mix_blend_mode", "opacity", "outline", "outline_offset", "overflow", "overflow_wrap", "overflow_x", "overflow_y", "overprint", "overprint_mode", "padding", "paint_order", "perspective", "radius", "size", "stroke", "stroke_dasharray", "stroke_dashoffset", "stroke_linecap", "stroke_linejoin", "stroke_miterlimit", "stroke_width", "tab_size", "text_align", "text_align_last", "text_decoration", "text_indent", "text_overflow", "text_shadow", "text_transform", "text_wrap", "transform", "transform_box", "transform_origin", "unicode_bidi", "v_align", "vector_effect", "vertical_align", "visibility", "weight", "white_space", "width", "word_break", "word_spacing", "wrap", "writing_mode", "z_index",),
    "TocFlow": ("break_after", "break_before", "break_inside", "leader", "level_indent", "levels", "number_width", "of", "style", "title", "type",),
    "Tokens": ("colors", "fill_styles", "fonts", "glyph_map", "stroke_styles", "styles", "text_styles",),
    "TransformFn": ("args", "fn",),
    "UMLAction": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLActivationBar": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLActivityNodeObject": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLActorObject": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLArtifactBox": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLClassifierBox": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLComponentBox": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLFragmentFrame": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLLifeline": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLLollipop": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLMarkerGlyph": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "position", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLNodeBox": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLPseudostateObject": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLSocket": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLStateBox": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLSwimlane": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLTimingLane": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "type", "z",),
    "UMLVisualBase": ("appearance", "bind", "box", "color", "construction", "containment", "decorative", "effects", "fill_opacity", "glow", "grid_span", "humanize", "id", "kind", "label", "matte", "meta", "name", "opacity", "outer_ring", "overlap", "ports", "rotation", "shadow", "sizing", "stroke_opacity", "stroke_style", "style", "z",),
    "UrlImage": ("url",),
    "WarichuInline": ("brackets", "content", "kind", "lines",),
}


def unnamed_keys() -> tuple[tuple[str, str], ...]:
    """Contract keys this module fails to name, as ``(class, key)`` pairs.

    The number `audit_api_coverage.py` put at 277. It is zero, and this
    reads it from the live contract rather than asserting it from memory.
    """
    from frameforge_sdk.model import model_module

    contract = model_module()
    missing: list[tuple[str, str]] = []
    for name, keys in NAMED_KEYS.items():
        cls = getattr(contract, name, None)
        if cls is None:
            continue
        missing += [(name, key) for key in cls.model_fields if key not in keys]
    return tuple(sorted(missing))

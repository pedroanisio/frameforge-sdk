"""Drawing helpers that solve geometry before emitting FrameForge objects."""
from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Callable, Iterable, Literal, Sequence

from frameforge_sdk.geometry import (
    Camera,
    Mat4,
    Path,
    Vec2,
    Vec3,
    ViewingPipeline,
    clip_polygon_near,
    depth_key_average,
    depth_key_from_homogeneous,
    is_back_face,
    window_to_viewport,
)

# The pipeline stages live in `geometry` and are SHARED, not copied. Before v1.1
# `draw` carried private near-clip / cull / depth-key implementations while
# `geometry.ViewingPipeline` carried weaker ones, and the two drifted apart —
# the exported pipeline was the broken one. These aliases keep the old private
# spellings working while making the identity checkable (and tested).
_clip_near_polygon = clip_polygon_near
_is_back_face = is_back_face
_avg_z = depth_key_average
_avg_z_h = depth_key_from_homogeneous

Scale = str | Callable[[float], float] | dict


@dataclass(frozen=True)
class Material:
    """Face material helper for SDK-authored 2D/3D geometry.

    The helper only expands to ordinary FrameForge object fields. Translucency,
    blend modes and CSS filters already travel through the existing model/style
    surface; this class gives 3D helpers a single place to keep those fields
    together before :class:`Scene3D` bakes optional lighting into the face fill.
    """

    fill: str = "#dddddd"
    stroke: str | None = "#333333"
    opacity: float | None = None
    mix_blend_mode: str | None = None
    filter: object | None = None
    backdrop_filter: object | None = None

    def style(self) -> dict[str, object]:
        out: dict[str, object] = {"fill": self.fill}
        if self.stroke is not None:
            out["stroke"] = self.stroke
        if self.opacity is not None:
            out["opacity"] = self.opacity
        style: dict[str, object] = {}
        if self.mix_blend_mode is not None:
            style["mix_blend_mode"] = self.mix_blend_mode
        if self.filter is not None:
            style["filter"] = self.filter
        if self.backdrop_filter is not None:
            style["backdrop_filter"] = self.backdrop_filter
        if style:
            out["style"] = style
        return out

    def shaded(self, intensity: float) -> dict[str, object]:
        out = self.style()
        out["fill"] = _shade_color(self.fill, intensity)
        return out


@dataclass(frozen=True)
class Frame:
    """Map a data domain into a FrameForge page box."""

    domain: tuple[float, float, float, float]
    box: tuple[float, float, float, float]
    x_scale: Scale = "linear"
    y_scale: Scale = "linear"

    def point(self, x: float, y: float) -> Vec2:
        xmin, ymin, xmax, ymax = self.domain
        bx, by, bw, bh = self.box
        sx0 = _apply_scale(xmin, self.x_scale)
        sx1 = _apply_scale(xmax, self.x_scale)
        sy0 = _apply_scale(ymin, self.y_scale)
        sy1 = _apply_scale(ymax, self.y_scale)
        sx = _norm(_apply_scale(x, self.x_scale), sx0, sx1)
        sy = _norm(_apply_scale(y, self.y_scale), sy0, sy1)
        return Vec2(bx + sx * bw, by + (1 - sy) * bh)

    def polyline(self, points: Iterable[Sequence[float]], **fields: object) -> dict[str, object]:
        obj: dict[str, object] = {
            "type": "polyline",
            "points": [[p.x, p.y] for p in (self.point(float(x), float(y)) for x, y in points)],
        }
        obj.update(fields)
        return obj

    def path(self, points: Iterable[Sequence[float]], **fields: object) -> dict[str, object]:
        mapped = [self.point(float(x), float(y)) for x, y in points]
        path = Path()
        if mapped:
            path.move_to(mapped[0].x, mapped[0].y)
            for p in mapped[1:]:
                path.line_to(p.x, p.y)
        return path.object(**fields)


@dataclass
class Scene3D:
    """Minimal 3D scene that projects meshes to FrameForge 2D polygons."""

    faces: list[tuple[list[Vec3], dict[str, object]]] = field(default_factory=list)

    def mesh(
        self,
        vertices: Sequence[Sequence[float] | Vec3],
        faces: Sequence[Sequence[int]],
        **style: object,
    ) -> "Scene3D":
        verts = [_v3(v) for v in vertices]
        for face in faces:
            self.faces.append(([verts[i] for i in face], dict(style)))
        return self

    def parametric_surface(
        self,
        fn: Callable[[float, float], Sequence[float] | Vec3],
        *,
        u: tuple[float, float],
        v: tuple[float, float],
        steps_u: int,
        steps_v: int,
        **style: object,
    ) -> "Scene3D":
        grid = [
            [
                _v3(fn(_lerp(u[0], u[1], i / steps_u), _lerp(v[0], v[1], j / steps_v)))
                for j in range(steps_v + 1)
            ]
            for i in range(steps_u + 1)
        ]
        for i in range(steps_u):
            for j in range(steps_v):
                self.faces.append(
                    ([grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]], dict(style))
                )
        return self

    def extrude(self, polygon: Sequence[Sequence[float]], depth: float, **style: object) -> "Scene3D":
        front = [Vec3(float(x), float(y), 0.0) for x, y in polygon]
        back = [Vec3(p.x, p.y, depth) for p in front]
        self.faces.append((front, dict(style)))
        self.faces.append((list(reversed(back)), dict(style)))
        n = len(front)
        for i in range(n):
            self.faces.append(([front[i], front[(i + 1) % n], back[(i + 1) % n], back[i]], dict(style)))
        return self

    def revolve(
        self,
        profile: Sequence[Sequence[float]],
        *,
        segments: int = 24,
        **style: object,
    ) -> "Scene3D":
        rings: list[list[Vec3]] = []
        for i in range(segments + 1):
            angle = 2 * math.pi * i / segments
            co = math.cos(angle)
            si = math.sin(angle)
            rings.append([Vec3(float(r) * co, float(y), float(r) * si) for r, y in profile])
        for i in range(segments):
            for j in range(len(profile) - 1):
                self.faces.append(
                    ([rings[i][j], rings[i + 1][j], rings[i + 1][j + 1], rings[i][j + 1]], dict(style))
                )
        return self

    def _pipeline(
        self,
        camera: "Mat4 | Camera | None",
        pipeline: "ViewingPipeline | None",
        box: Sequence[float],
    ) -> ViewingPipeline:
        """Resolve the ONE pipeline this render will use (B1/B2).

        `camera` and `pipeline` are mutually exclusive: a `ViewingPipeline`
        already carries a camera and a viewport, so accepting both would mean
        silently choosing which one wins.
        """
        if pipeline is not None:
            if camera is not None:
                raise ValueError(
                    "pass either `camera` or `pipeline`, not both — a "
                    "ViewingPipeline already carries its own camera and box")
            return pipeline
        return ViewingPipeline(camera=camera if camera is not None else Mat4.isometric(),
                               box=list(box))

    def _project_faces(
        self,
        vp: ViewingPipeline,
        *,
        near_clip: bool,
        cull_backfaces: bool,
        intensities: Sequence[object],
    ) -> list[tuple[list[Vec2], float, dict[str, object], object, list[Vec3]]]:
        """Clip → project → cull, through the shared pipeline stages.

        By default a face with any vertex at/behind the near plane is dropped
        whole (`try_project` returns None) rather than crashing or
        mirror-flipping. With `near_clip=True` it is instead Sutherland-Hodgman
        clipped at that plane and its front portion kept. Fully-in-front faces
        project identically either way, so existing goldens are unchanged.
        """
        matrix = vp.matrix()
        out = []
        for (face, style), intensity in zip(self.faces, intensities):
            if near_clip:
                clipped = clip_polygon_near(matrix, face)
                if clipped is None:
                    continue  # nothing survives in front of the near plane
                pts, zkey = clipped
            else:
                maybe = [matrix.try_project(p) for p in face]
                if any(q is None for q in maybe):
                    continue  # near-plane cull (default)
                pts = [q for q in maybe if q is not None]
                zkey = depth_key_average(matrix, face)
            if cull_backfaces and is_back_face(pts):
                continue  # back-face removal (G3, opt-in)
            out.append((pts, zkey, style, intensity, list(face)))
        return out

    def render(
        self,
        *,
        camera: Mat4 | Camera | None = None,
        pipeline: "ViewingPipeline | None" = None,
        box: Sequence[float],
        fill: str = "#ddd",
        stroke: str = "#333",
        material: Material | None = None,
        light: Vec3 | Sequence[float] = Vec3(-0.35, -0.65, 0.8),
        ambient: float = 0.38,
        diffuse: float = 0.62,
        shading: Literal[
            "none", "flat", "lambert", "smooth", "gouraud", "phong"] = "none",
        specular: float = 0.35,
        shininess: float = 16.0,
        cull_backfaces: bool = False,
        near_clip: bool = False,
        depth_sort: Literal["average", "newell", "none"] = "average",
        id: str | None = None,
    ) -> dict[str, object]:
        """Project the scene to a FrameForge group of filled polygons.

        **Shading.** ``"none"`` leaves fills alone. ``"flat"`` (alias
        ``"lambert"``) is one Lambert intensity per face. ``"smooth"`` averages
        the adjoining face normals at each vertex and then averages those back to
        one intensity per face — smoother than flat, still **per-face**.
        ``"phong"`` adds a Blinn-Phong specular term, also **per-face**.
        ``"gouraud"`` is the only mode that INTERPOLATES: it fits the per-vertex
        intensities with a linear gradient across the face, which on a triangle
        is exact. See :func:`face_vertex_intensities`.

        **Depth.** ``depth_sort="average"`` (default) orders faces by mean
        projected depth — cheap, and wrong for penetrating or cyclically
        overlapping faces. ``"newell"`` runs Newell's algorithm, splitting faces
        where no ordering exists. ``"none"`` paints in authoring order.
        """
        vp = self._pipeline(camera, pipeline, box)
        cam = vp.camera
        # View direction toward the camera, for the B6 Phong specular term; the
        # orthographic/isometric path has no eye, so default to a +z headlight.
        view_dir = (cam.eye - cam.target) if isinstance(cam, Camera) else Vec3(0.0, 0.0, 1.0)
        per_vertex = _face_vertex_lighting(
            self.faces, light, ambient=ambient, diffuse=diffuse, shading=shading,
            view=view_dir, specular=specular, shininess=shininess,
        )
        lit_faces = [_collapse(v) for v in per_vertex]

        projected = self._project_faces(
            vp, near_clip=near_clip, cull_backfaces=cull_backfaces,
            intensities=list(zip(lit_faces, per_vertex)))

        if depth_sort == "newell":
            projected = _newell_sort(projected, vp)
        elif depth_sort == "average":
            projected = sorted(projected, key=lambda item: item[1])
        elif depth_sort != "none":
            raise ValueError(f"unsupported depth_sort: {depth_sort!r}")

        fitted = vp.fit([item[0] for item in projected])
        bw, bh = float(box[2]), float(box[3])
        if not fitted or not any(fitted):
            children: list[dict[str, object]] = []
        else:
            children = []
            base_material = material or Material(fill=fill, stroke=stroke)
            for (face, _z, face_style, intensity, _world), placed in zip(projected, fitted):
                flat_intensity, vertex_intensities = intensity
                style = dict(face_style)
                points = [[p.x, p.y] for p in placed]
                # Canonical closed polyline — not the deprecated 'polygon' alias.
                face_material = style.pop("material", base_material)
                if isinstance(face_material, Material):
                    material_style = face_material.style()
                else:
                    material_style = base_material.style()
                obj: dict[str, object] = {"type": "polyline", "closed": True, "points": points}
                obj.update(material_style)
                obj.update(style)
                if shading != "none" and isinstance(obj.get("fill"), str):
                    obj["fill"] = _shade_paint(
                        str(obj["fill"]), flat_intensity, vertex_intensities,
                        placed, interpolate=(shading == "gouraud"))
                children.append(obj)
        group: dict[str, object] = {"type": "group", "box": list(box), "children": children}
        if id is not None:
            group["id"] = id
        return group

    def wireframe(
        self,
        *,
        camera: Mat4 | Camera | None = None,
        pipeline: "ViewingPipeline | None" = None,
        box: Sequence[float],
        hidden: Literal["omit", "dash", "show"] = "omit",
        stroke: str = "#333",
        stroke_width: float | None = None,
        dasharray: str = "3 3",
        near_clip: bool = True,
        id: str | None = None,
    ) -> dict[str, object]:
        """Render the scene as a LINE DRAWING with hidden-line removal.

        This is the engineering-drawing counterpart to :meth:`render`. Painting
        opaque faces in depth order hides what is behind them, but an engineering
        view is a wireframe: every edge is drawn, and the ones an opaque face
        covers are either dropped (``hidden="omit"``) or dashed
        (``hidden="dash"``, the drafting convention). ``hidden="show"`` is a
        plain wireframe with no occlusion testing.

        Each edge is clipped in SCREEN space against every face that covers it
        and lies in front of it, so a partially occluded edge is split into its
        visible pieces rather than being kept or dropped whole. Faces are indexed
        in an :class:`~frameforge_sdk.AABBTree` first, so the test is
        broad-phased rather than every-edge-against-every-face.
        """
        if hidden not in ("omit", "dash", "show"):
            raise ValueError(
                f"unsupported hidden-line mode: {hidden!r} (omit | dash | show)")
        vp = self._pipeline(camera, pipeline, box)
        projected = self._project_faces(
            vp, near_clip=near_clip, cull_backfaces=False,
            intensities=[None] * len(self.faces))
        fitted = vp.fit([item[0] for item in projected])

        faces2d = [
            {"pts": placed, "depth": item[1], "style": item[2]}
            for item, placed in zip(projected, fitted)
        ]
        children: list[dict[str, object]] = []
        for index, face in enumerate(faces2d):
            pts = face["pts"]
            face_id = face["style"].get("id")
            part = 0
            for a, b in zip(pts, list(pts[1:]) + [pts[0]]):
                spans = ([(a, b)] if hidden == "show"
                         else _visible_spans(a, b, face["depth"], faces2d, index))
                hidden_spans = ([] if hidden == "show"
                                else _complement_spans(a, b, spans))
                emit = list(spans) if hidden != "dash" else list(spans) + list(hidden_spans)
                for start, end in emit:
                    seg: dict[str, object] = {
                        "type": "polyline",
                        "points": [[start.x, start.y], [end.x, end.y]],
                        "fill": "none",
                        "stroke": stroke,
                    }
                    # The contract keeps stroke GEOMETRY (width, dash, cap) in the
                    # inline `stroke_style` bundle; only the paint itself is a
                    # bare `stroke` field. Emitting `stroke_width` at the top
                    # level is rejected by the model.
                    geometry: dict[str, object] = {}
                    if stroke_width is not None:
                        geometry["stroke_width"] = stroke_width
                    if hidden == "dash" and (start, end) in hidden_spans:
                        geometry["stroke_dasharray"] = dasharray
                    if geometry:
                        seg["stroke_style"] = geometry
                    if face_id is not None:
                        seg["id"] = f"{face_id}-{part}"
                        part += 1
                    children.append(seg)
        group: dict[str, object] = {"type": "group", "box": list(box), "children": children}
        if id is not None:
            group["id"] = id
        return group


# ---- parametric / function / polar curve sampling (roadmap Appendix A.3) --- #
def _xy(value: Sequence[float] | Vec2) -> tuple[float, float]:
    if isinstance(value, Vec2):
        return value.x, value.y
    return float(value[0]), float(value[1])


def _perp_distance(p: Vec2, a: Vec2, b: Vec2) -> float:
    """Perpendicular distance of `p` from the chord `a`→`b` (page units)."""
    dx, dy = b.x - a.x, b.y - a.y
    length = math.hypot(dx, dy)
    if length == 0.0:
        return math.hypot(p.x - a.x, p.y - a.y)
    return abs((p.x - a.x) * dy - (p.y - a.y) * dx) / length


def _refine(
    project: Callable[[float], Vec2],
    t0: float, t1: float, p0: Vec2, p1: Vec2,
    tolerance: float, depth: int, max_depth: int,
) -> list[Vec2]:
    """Adaptive (de Casteljau-style) subdivision: split the interval at its midpoint
    until the sampled midpoint lies within `tolerance` of the chord, concentrating
    points where curvature is high. Returns the samples AFTER p0 (the caller emits
    p0), so concatenation yields the ordered point list."""
    tm = 0.5 * (t0 + t1)
    pm = project(tm)
    if depth >= max_depth or _perp_distance(pm, p0, p1) <= tolerance:
        return [p1]
    return (_refine(project, t0, tm, p0, pm, tolerance, depth + 1, max_depth)
            + _refine(project, tm, t1, pm, p1, tolerance, depth + 1, max_depth))


def parametric_curve(
    fn: Callable[[float], Sequence[float] | Vec2],
    domain: tuple[float, float] = (0.0, 1.0),
    *,
    frame: "Frame | None" = None,
    tolerance: float = 0.5,
    init_segments: int = 16,
    max_depth: int = 16,
    emit: Literal["polyline", "path"] = "polyline",
    **fields: object,
) -> dict[str, object]:
    """Sample a parametric curve ``fn(t) -> (x, y)`` adaptively and emit a FrameForge
    object (roadmap Appendix A.3 — the 2D curve sampler; ``parametric`` is the 3D
    surface builder).

    Each interval is split at its midpoint until the midpoint lies within
    ``tolerance`` page units of the chord, so samples concentrate where curvature is
    high — correct curves at low point counts. With a ``frame`` the curve is authored
    in data coordinates and flatness is measured in *page* space, so nonlinear scales
    (log/pow) sample correctly; without one ``fn`` is already page-space. ``emit`` is
    ``"polyline"`` or ``"path"`` (a smooth Catmull-Rom path through the samples).
    ``init_segments`` seeds the refinement so symmetric curves (e.g. a full sine)
    are not missed by a midpoint that coincidentally lands on the chord."""
    t0, t1 = float(domain[0]), float(domain[1])
    project = ((lambda t: frame.point(*_xy(fn(t)))) if frame is not None
               else (lambda t: Vec2(*_xy(fn(t)))))
    n = max(1, int(init_segments))
    ts = [t0 + (t1 - t0) * i / n for i in range(n + 1)]
    samples = [project(t) for t in ts]
    points = [samples[0]]
    for i in range(n):
        points.extend(_refine(project, ts[i], ts[i + 1], samples[i], samples[i + 1],
                              tolerance, 0, max_depth))
    if emit == "path":
        return Path().through(points).object(**fields)
    obj: dict[str, object] = {"type": "polyline", "points": [[p.x, p.y] for p in points]}
    obj.update(fields)
    return obj


def function_plot(
    f: Callable[[float], float],
    frame: "Frame",
    *,
    domain: tuple[float, float] | None = None,
    **kwargs: object,
) -> dict[str, object]:
    """Plot ``y = f(x)`` over the frame's x-domain (or ``domain``): the parametric
    curve ``(x, f(x))`` mapped through the frame (roadmap Appendix A.3)."""
    lo = frame.domain[0] if domain is None else float(domain[0])
    hi = frame.domain[2] if domain is None else float(domain[1])
    return parametric_curve(lambda x: (x, f(x)), (lo, hi), frame=frame, **kwargs)


def polar_plot(
    r: Callable[[float], float],
    frame: "Frame",
    *,
    domain: tuple[float, float] = (0.0, 2.0 * math.pi),
    **kwargs: object,
) -> dict[str, object]:
    """Plot a polar function ``radius = r(theta)`` as ``(r·cosθ, r·sinθ)`` mapped
    through the frame (roadmap Appendix A.3)."""
    def fn(theta: float) -> tuple[float, float]:
        radius = r(theta)
        return (radius * math.cos(theta), radius * math.sin(theta))
    return parametric_curve(fn, domain, frame=frame, **kwargs)


# ---- orthographic multiview (roadmap Appendix A.6) ------------------------ #
_VIEW_CAMERAS: dict[str, Callable[[], Mat4]] = {
    "front": Mat4.identity,                 # look down -Z (XY plane)
    "top": lambda: Mat4.rotate_x(90),       # look down -Y (XZ plane)
    "side": lambda: Mat4.rotate_y(90),      # look down -X (ZY plane)
    "iso": Mat4.isometric,                  # isometric 3/4 view
}


def multiview(
    scene: "Scene3D",
    *,
    box: Sequence[float],
    views: Sequence[str] = ("front", "top", "side", "iso"),
    cols: int = 2,
    gap: float = 8.0,
    labels: bool = True,
    label_size: float = 10.0,
    wireframe: bool = False,
    hidden: str = "dash",
    **render_kw: object,
) -> dict[str, object]:
    """Render a :class:`Scene3D` as an engineering **orthographic multiview** — a
    panel grid of front / top / side / isometric views (roadmap Appendix A.6).

    Each panel projects the scene through a pure-rotation camera, and ``Scene3D``'s
    projection drops depth without a perspective divide, so the views are true
    orthographic projections. ``render_kw`` (fill/stroke/shading/light/…) pass
    through to each :meth:`Scene3D.render`.

    ``wireframe=True`` draws each panel as a LINE drawing through
    :meth:`Scene3D.wireframe` instead of as shaded faces, with ``hidden``
    selecting the drafting convention for occluded edges (``"dash"`` by default,
    which is what an engineering drawing expects). This is the combination the
    multiview grid exists for."""
    bx, by, bw, bh = (float(v) for v in box[:4])
    n = len(views)
    cols = max(1, min(int(cols), n))
    rows = math.ceil(n / cols)
    pw = (bw - gap * (cols - 1)) / cols
    ph = (bh - gap * (rows - 1)) / rows
    lh = (label_size + 4.0) if labels else 0.0       # reserved label band per panel
    children: list[dict[str, object]] = []
    for i, view in enumerate(views):
        cam = _VIEW_CAMERAS.get(view)
        if cam is None:
            raise ValueError(f"unknown view: {view!r} (use front/top/side/iso)")
        r, c = divmod(i, cols)
        px, py = bx + c * (pw + gap), by + r * (ph + gap)
        if labels:
            children.append({"type": "text", "box": [px, py, pw, lh], "text": view,
                             "style": {"size": label_size, "color": "#475569", "align": "left"}})
        # the scene renders below the label band so the two never overlap
        panel_box = [px, py + lh, pw, max(ph - lh, 1.0)]
        if wireframe:
            children.append(scene.wireframe(
                camera=cam(), box=panel_box, hidden=hidden, **render_kw))  # type: ignore[arg-type]
        else:
            children.append(scene.render(camera=cam(), box=panel_box, **render_kw))
    return {"type": "group", "children": children}


def _log(value: float, base: float | None = None) -> float:
    if value <= 0:
        raise ValueError("log scale requires positive values")
    return math.log(value, base) if base else math.log(value)


def _pow(value: float, exp: float) -> float:
    return math.copysign(abs(value) ** exp, value)   # sign-preserving


def _apply_scale(value: float, scale: Scale) -> float:
    """Map a data value through a scale. Accepts a callable, a name
    (``"linear"``/``"log"``/``"pow2"``), or a structured spec — ``{"kind":"log",
    "base":b}`` / ``{"kind":"pow","exp":e}`` / ``{"kind":"linear"}`` (roadmap A.4)."""
    if callable(scale):
        return float(scale(value))
    if isinstance(scale, dict):
        kind = scale.get("kind", "linear")
        if kind == "linear":
            return value
        if kind == "log":
            return _log(value, scale.get("base"))
        if kind == "pow":
            return _pow(value, float(scale.get("exp", 1.0)))
        raise ValueError(f"unsupported scale kind: {kind!r}")
    if scale == "linear":
        return value
    if scale == "log":
        return _log(value)
    if scale == "pow2":
        return _pow(value, 2.0)
    raise ValueError(f"unsupported scale: {scale!r}")


def _norm(value: float, lo: float, hi: float) -> float:
    if abs(hi - lo) < 1e-12:
        raise ValueError("domain has zero extent after scaling")
    return (value - lo) / (hi - lo)


def _v3(value: Sequence[float] | Vec3) -> Vec3:
    if isinstance(value, Vec3):
        return value
    return Vec3(float(value[0]), float(value[1]), float(value[2]))



def _vertex_normals(
    faces: Sequence[tuple[list[Vec3], dict[str, object]]],
) -> dict[tuple[float, float, float], Vec3]:
    """Accumulate adjoining face normals at each shared vertex."""
    normals: dict[tuple[float, float, float], Vec3] = {}
    for face, _style in faces:
        normal = _face_normal(face)
        for point in face:
            key = point.tuple()
            normals[key] = normals.get(key, Vec3(0.0, 0.0, 0.0)) + normal
    return normals


def face_vertex_intensities(
    faces: Sequence[tuple[list[Vec3], dict[str, object]]],
    light: Vec3 | Sequence[float] = Vec3(-0.35, -0.65, 0.8),
    *,
    ambient: float = 0.38,
    diffuse: float = 0.62,
) -> list[list[float]]:
    """Per-VERTEX Lambert intensities, using averaged adjoining face normals.

    This is the input Gouraud shading interpolates between. It is public because
    it is the only way to check what `Scene3D.render(shading="gouraud")` is
    interpolating, and because a caller building its own gradient wants it.
    """
    light_dir = _normalize(_v3(light))
    normals = _vertex_normals(faces)
    return [
        [_light_intensity(_normalize(normals[p.tuple()]), light_dir, ambient, diffuse)
         for p in face]
        for face, _style in faces
    ]


def _face_vertex_lighting(
    faces: Sequence[tuple[list[Vec3], dict[str, object]]],
    light: Vec3 | Sequence[float],
    *,
    ambient: float,
    diffuse: float,
    shading: str,
    view: Vec3 | Sequence[float] | None = None,
    specular: float = 0.35,
    shininess: float = 16.0,
) -> list[list[float]]:
    """Per-vertex intensities for every face, one list per face.

    Modes that are constant across a face return the same value repeated, so the
    caller can collapse them with :func:`_collapse` and get exactly the scalar
    the pre-v1.1 per-face path produced.
    """
    if shading == "none":
        return [[1.0] * len(face) for face, _style in faces]
    light_dir = _normalize(_v3(light))
    ambient = max(0.0, min(1.0, ambient))
    diffuse = max(0.0, diffuse)

    if shading in ("flat", "lambert"):
        return [[_light_intensity(_face_normal(face), light_dir, ambient, diffuse)] * len(face)
                for face, _style in faces]

    if shading == "phong":
        # Blinn-Phong: diffuse base + a specular highlight along the halfway
        # vector between the light and the viewer (B6). Global light + view, so
        # the halfway vector is constant across faces. Still PER-FACE.
        view_dir = _normalize(_v3(view)) if view is not None else Vec3(0.0, 0.0, 1.0)
        half = _normalize(light_dir + view_dir)
        return [
            [_light_intensity_phong(_face_normal(face), light_dir, half,
                                    ambient, diffuse, specular, shininess)] * len(face)
            for face, _style in faces
        ]

    if shading in ("smooth", "gouraud"):
        normals = _vertex_normals(faces)
        return [
            [_light_intensity(_normalize(normals[p.tuple()]), light_dir, ambient, diffuse)
             for p in face]
            for face, _style in faces
        ]

    raise ValueError(f"unsupported Scene3D shading mode: {shading!r}")


def _collapse(values: Sequence[float]) -> float:
    """One intensity per face — the mean of its vertex intensities.

    For `flat`/`lambert`/`phong` every entry is already the same number, so this
    is the identity. For `smooth` it reproduces exactly what the pre-v1.1
    `gouraud` mode emitted (which is why that behaviour now lives under the name
    `smooth`).
    """
    return sum(values) / max(1, len(values))


def gouraud_fit_residual(
    face: Sequence[Vec3],
    light: Vec3 | Sequence[float] = Vec3(-0.35, -0.65, 0.8),
    *,
    ambient: float = 0.38,
    diffuse: float = 0.62,
) -> float:
    """Residual of the linear intensity fit over a face's projected vertices.

    Gouraud interpolation is linear across the face, so the fit is EXACT — zero
    residual — for a triangle, where three samples determine the plane. A larger
    polygon that is not planar in intensity carries a real residual, and this
    reports it rather than hiding it.
    """
    intensities = face_vertex_intensities(
        [(list(face), {})], light, ambient=ambient, diffuse=diffuse)[0]
    pts = [Vec2(p.x, p.y) for p in face]
    coeffs = _fit_plane(pts, intensities)
    if coeffs is None:
        return 0.0
    a, b, c = coeffs
    return max(abs(a * p.x + b * p.y + c - i) for p, i in zip(pts, intensities))


def _fit_plane(
    pts: Sequence[Vec2], values: Sequence[float],
) -> tuple[float, float, float] | None:
    """Least-squares fit of ``value ~= a*x + b*y + c``. ``None`` if degenerate."""
    n = len(pts)
    if n < 3:
        return None
    sx = sum(p.x for p in pts)
    sy = sum(p.y for p in pts)
    sxx = sum(p.x * p.x for p in pts)
    syy = sum(p.y * p.y for p in pts)
    sxy = sum(p.x * p.y for p in pts)
    sv = sum(values)
    sxv = sum(p.x * v for p, v in zip(pts, values))
    syv = sum(p.y * v for p, v in zip(pts, values))
    m = [[sxx, sxy, sx], [sxy, syy, sy], [sx, sy, float(n)]]
    rhs = [sxv, syv, sv]
    return _solve3(m, rhs)


def _solve3(m: list[list[float]], rhs: list[float]) -> tuple[float, float, float] | None:
    """Gaussian elimination with partial pivoting on a 3x3 system."""
    a = [row[:] + [r] for row, r in zip(m, rhs)]
    for col in range(3):
        pivot = max(range(col, 3), key=lambda r: abs(a[r][col]))
        if abs(a[pivot][col]) < 1e-12:
            return None
        a[col], a[pivot] = a[pivot], a[col]
        for row in range(3):
            if row == col:
                continue
            factor = a[row][col] / a[col][col]
            for k in range(col, 4):
                a[row][k] -= factor * a[col][k]
    return (a[0][3] / a[0][0], a[1][3] / a[1][1], a[2][3] / a[2][2])


def gouraud_gradient(
    points: Sequence[Vec2], intensities: Sequence[float],
) -> tuple[list[list[float]], float, float] | None:
    """The interpolation axis for one face: ``(line, intensity_lo, intensity_hi)``.

    Gouraud shading varies intensity LINEARLY across the face, so the emitted
    gradient must be the best linear function of position through the vertex
    intensities — and its axis must span the face's whole extent, because SVG
    pads a linear gradient beyond its line. Connecting the darkest vertex to the
    brightest is not enough: on a face wider than that chord, everything past
    the endpoints clamps to a single colour and the face reads as flat.

    So: fit ``i = a*x + b*y + c``, take ``(a, b)`` as the direction of increasing
    intensity, project every vertex onto it, and run the axis between the
    extremes. On a triangle the fit is exact, so the endpoint intensities ARE the
    minimum and maximum vertex intensities.

    Returns ``None`` when there is nothing to interpolate (a uniform face, a
    degenerate fit, or fewer than three points).
    """
    if len(points) < 3 or len(points) != len(intensities):
        return None
    if max(intensities) - min(intensities) < 1e-9:
        return None
    fit = _fit_plane(points, intensities)
    if fit is None:
        return None
    a, b, c = fit
    norm = math.hypot(a, b)
    if norm < 1e-12:
        return None
    dx, dy = a / norm, b / norm
    projections = [p.x * dx + p.y * dy for p in points]
    t_lo, t_hi = min(projections), max(projections)
    if t_hi - t_lo < 1e-9:
        return None
    anchor = points[projections.index(t_lo)]
    base = anchor.x * dx + anchor.y * dy
    p_lo = Vec2(anchor.x + (t_lo - base) * dx, anchor.y + (t_lo - base) * dy)
    p_hi = Vec2(anchor.x + (t_hi - base) * dx, anchor.y + (t_hi - base) * dy)
    i_lo = a * p_lo.x + b * p_lo.y + c
    i_hi = a * p_hi.x + b * p_hi.y + c
    return [[p_lo.x, p_lo.y], [p_hi.x, p_hi.y]], i_lo, i_hi


def _shade_paint(
    color: str,
    flat_intensity: float,
    vertex_intensities: Sequence[float],
    points: Sequence[Vec2],
    *,
    interpolate: bool,
) -> object:
    """The face fill: a shaded colour, or a gradient when Gouraud is asked for."""
    if not interpolate:
        return _shade_color(color, flat_intensity)
    axis = gouraud_gradient(points, vertex_intensities)
    if axis is None:
        return _shade_color(color, flat_intensity)   # nothing to interpolate
    line, i_lo, i_hi = axis
    from frameforge_sdk.paint import linear_gradient

    return linear_gradient(
        [(_shade_color(color, i_lo), 0.0), (_shade_color(color, i_hi), 1.0)],
        line=line,
    )


def _light_intensity(normal: Vec3, light_dir: Vec3, ambient: float, diffuse: float) -> float:
    lambert = max(0.0, _dot(normal, light_dir))
    return max(0.0, min(1.0, ambient + diffuse * lambert))


def _light_intensity_phong(
    normal: Vec3, light_dir: Vec3, half: Vec3,
    ambient: float, diffuse: float, specular: float, shininess: float,
) -> float:
    """Blinn-Phong intensity (B6): diffuse Lambert + a specular highlight
    ``specular·max(0, n·h)^shininess``, applied only where the face is lit."""
    lambert = max(0.0, _dot(normal, light_dir))
    spec = specular * (max(0.0, _dot(normal, half)) ** shininess) if lambert > 0.0 else 0.0
    return max(0.0, min(1.0, ambient + diffuse * lambert + spec))


def _face_normal(face: Sequence[Vec3]) -> Vec3:
    if len(face) < 3:
        return Vec3(0.0, 0.0, 1.0)
    origin = face[0]
    for i in range(1, len(face) - 1):
        normal = _cross(face[i] - origin, face[i + 1] - origin)
        if _length(normal) > 1e-12:
            return _normalize(normal)
    return Vec3(0.0, 0.0, 1.0)


def _shade_color(color: str, intensity: float) -> str:
    rgb = _parse_hex_color(color)
    if rgb is None:
        return color
    factor = max(0.0, min(1.0, intensity))
    return "#" + "".join(f"{max(0, min(255, round(channel * factor))):02x}" for channel in rgb)


def _parse_hex_color(color: str) -> tuple[int, int, int] | None:
    value = color.strip()
    if not value.startswith("#"):
        return None
    c = value[1:]
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if len(c) != 6:
        return None
    try:
        return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    except ValueError:
        return None


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return Vec3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x)


def _dot(a: Vec3, b: Vec3) -> float:
    return a.x * b.x + a.y * b.y + a.z * b.z


def _length(v: Vec3) -> float:
    return math.sqrt(_dot(v, v))


def _normalize(v: Vec3) -> Vec3:
    length = _length(v)
    if length < 1e-12:
        return Vec3(0.0, 0.0, 1.0)
    return Vec3(v.x / length, v.y / length, v.z / length)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


__all__ = ["Frame", "Material", "Scene3D"]


# --------------------------------------------------------------------------- #
#  Newell's depth sort (Gap 3) — the painter's algorithm, done properly        #
#                                                                              #
#  Harrington 2e names the two cases average-depth sorting cannot handle:      #
#  "penetrating faces and cyclic overlap". Foley 2e describes the remedy: the  #
#  algorithm "uses a stack to handle those cases of cyclic overlap in which    #
#  one polygon is both in front of and behind another" — and where no ordering #
#  exists at all, it SPLITS a polygon by the other's plane.                    #
# --------------------------------------------------------------------------- #
_Projected = tuple[list[Vec2], float, dict[str, object], object, list[Vec3]]


def _plane_of(face: Sequence[Vec3]) -> tuple[Vec3, float] | None:
    """Unit plane normal and offset ``d`` with ``dot(n, p) + d == 0`` on the face."""
    n = _face_normal(face)
    if _length(n) < 1e-12:
        return None
    return n, -_dot(n, face[0])


def _signed(plane: tuple[Vec3, float], p: Vec3) -> float:
    n, d = plane
    return _dot(n, p) + d


def _viewer_side(
    plane: "tuple[Vec3, float] | None", face: Sequence[Vec3], matrix: Mat4,
) -> float:
    """Which half-space of ``plane`` the viewer occupies: ``+1``, ``-1``, or
    ``0`` when it cannot be decided.

    Newell's tests 3 and 4 are both "is this polygon on the viewer's side of
    that plane?", so they need the eye. Rather than requiring a `Camera` (the
    isometric path has no eye at all), this nudges the face centroid along its
    own normal and asks the depth key which way got NEARER — which works
    identically for perspective and orthographic projections.
    """
    if plane is None or not face:
        return 0.0
    normal, _d = plane
    cx = sum(p.x for p in face) / len(face)
    cy = sum(p.y for p in face) / len(face)
    cz = sum(p.z for p in face) / len(face)
    centroid = Vec3(cx, cy, cz)
    eps = 1e-3
    ahead = Vec3(cx + normal.x * eps, cy + normal.y * eps, cz + normal.z * eps)
    here = depth_key_average(matrix, [centroid])
    there = depth_key_average(matrix, [ahead])
    if abs(there - here) < 1e-15:
        return 0.0
    return 1.0 if there > here else -1.0


def _extents(pts: Sequence[Vec2]) -> tuple[float, float, float, float]:
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _extents_disjoint(a: Sequence[Vec2], b: Sequence[Vec2]) -> bool:
    ax0, ay0, ax1, ay1 = _extents(a)
    bx0, by0, bx1, by1 = _extents(b)
    return ax1 < bx0 or bx1 < ax0 or ay1 < by0 or by1 < ay0


def _polys_disjoint_2d(a: Sequence[Vec2], b: Sequence[Vec2]) -> bool:
    """Separating-axis test for two convex projected faces.

    Scene3D's faces are triangles and quads from `mesh`/`extrude`/`revolve`/
    `parametric_surface`, all convex, so SAT is exact here. A non-convex face
    only ever makes this answer "not disjoint", which is the conservative side.
    """
    for poly in (a, b):
        n = len(poly)
        for i in range(n):
            p, q = poly[i], poly[(i + 1) % n]
            axis = (-(q.y - p.y), q.x - p.x)
            length = math.hypot(*axis)
            if length < 1e-12:
                continue
            axis = (axis[0] / length, axis[1] / length)
            pa = [axis[0] * v.x + axis[1] * v.y for v in a]
            pb = [axis[0] * v.x + axis[1] * v.y for v in b]
            if max(pa) < min(pb) - 1e-9 or max(pb) < min(pa) - 1e-9:
                return True
    return False


def _split_by_plane(
    face: Sequence[Vec3], plane: tuple[Vec3, float], eps: float = 1e-9,
) -> tuple[list[Vec3], list[Vec3]]:
    """Split a polygon by a plane into its front (positive) and back parts."""
    front: list[Vec3] = []
    back: list[Vec3] = []
    n = len(face)
    for i in range(n):
        cur, nxt = face[i], face[(i + 1) % n]
        dc, dn = _signed(plane, cur), _signed(plane, nxt)
        if dc >= -eps:
            front.append(cur)
        if dc <= eps:
            back.append(cur)
        if (dc > eps and dn < -eps) or (dc < -eps and dn > eps):
            t = dc / (dc - dn)
            cut = Vec3(cur.x + t * (nxt.x - cur.x),
                       cur.y + t * (nxt.y - cur.y),
                       cur.z + t * (nxt.z - cur.z))
            front.append(cut)
            back.append(cut)
    return front, back


def _newell_sort(projected: list[_Projected], vp: "ViewingPipeline") -> list[_Projected]:
    """Order faces back-to-front, splitting where no order exists.

    Returns a NEW list in paint order (furthest first). Faces produced by a split
    inherit the original's style and intensity.
    """
    matrix = vp.matrix()
    items = sorted(projected, key=lambda item: item[1])   # furthest first
    out: list[_Projected] = []
    # `deferred` counts how many times a face has been moved to the back of the
    # queue; the second time is Foley's cycle signal, and we split instead.
    deferred: dict[int, int] = {}
    guard = 0
    limit = 64 * max(1, len(items)) ** 2

    while items:
        guard += 1
        if guard > limit:                       # pathological input: stop cleanly
            out.extend(items)
            break
        p = items.pop(0)
        p_pts, _p_z, _p_style, _p_int, p_world = p
        p_plane = _plane_of(p_world)
        p_side = _viewer_side(p_plane, p_world, matrix)
        conflict = None
        for q in items:
            q_pts, _q_z, _q_style, _q_int, q_world = q
            if _extents_disjoint(p_pts, q_pts):
                continue                        # tests 1 & 2: screen extents miss
            # Test 4: Q lies entirely on the VIEWER's side of P's plane, so P is
            # behind Q and painting P first is right.
            if p_plane is not None and p_side and all(
                    p_side * _signed(p_plane, v) >= -1e-9 for v in q_world):
                continue
            # Test 3: P lies entirely on the far side of Q's plane from the
            # viewer — again P is behind.
            q_plane = _plane_of(q_world)
            q_side = _viewer_side(q_plane, q_world, matrix)
            if q_plane is not None and q_side and all(
                    q_side * _signed(q_plane, v) <= 1e-9 for v in p_world):
                continue
            if _polys_disjoint_2d(p_pts, q_pts):
                continue                        # test 5: projections do not overlap
            conflict = q
            break

        if conflict is None:
            out.append(p)
            continue

        key = id(p)
        if deferred.get(key, 0) == 0:
            deferred[key] = 1
            items.insert(0, conflict)           # retry with Q first
            items.remove(conflict) if items.count(conflict) > 1 else None
            items = [conflict] + [x for x in items if x is not conflict]
            items.append(p)
            continue

        # Already deferred once — this is a cycle or a penetration. Split P by
        # Q's plane and re-queue the halves; each half IS orderable.
        q_plane = _plane_of(conflict[4])
        if q_plane is None:
            out.append(p)
            continue
        front, back = _split_by_plane(p_world, q_plane)
        pieces = [piece for piece in (back, front) if len(piece) >= 3]
        if len(pieces) < 2:
            out.append(p)                       # split achieved nothing; emit it
            continue
        for piece in pieces:
            placed = clip_polygon_near(matrix, piece)
            if placed is None:
                continue
            pts, zkey = placed
            items.append((pts, zkey, p[2], p[3], piece))
        items.sort(key=lambda item: item[1])
    return out


# --------------------------------------------------------------------------- #
#  Hidden-line removal (Gap 4)                                                 #
# --------------------------------------------------------------------------- #
def _ccw(pts: Sequence[Vec2]) -> list[Vec2]:
    area = sum(pts[i].x * pts[(i + 1) % len(pts)].y - pts[(i + 1) % len(pts)].x * pts[i].y
               for i in range(len(pts))) / 2.0
    return list(pts) if area >= 0 else list(reversed(pts))


def _segment_inside_convex(
    a: Vec2, b: Vec2, poly: Sequence[Vec2],
) -> tuple[float, float] | None:
    """Cyrus-Beck: the ``[t0, t1]`` sub-range of segment ``a→b`` inside a convex
    polygon, or ``None`` when it never enters."""
    ring = _ccw(poly)
    t0, t1 = 0.0, 1.0
    dx, dy = b.x - a.x, b.y - a.y
    n = len(ring)
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        # Inward normal for a CCW ring in a Y-down space.
        nx, ny = (q.y - p.y), -(q.x - p.x)
        denom = nx * dx + ny * dy
        dist = nx * (a.x - p.x) + ny * (a.y - p.y)
        if abs(denom) < 1e-12:
            if dist > 1e-12:
                return None                     # parallel and outside
            continue
        t = -dist / denom
        if denom > 0:
            if t < t1:
                t1 = t
        elif t > t0:
            t0 = t
        if t0 > t1:
            return None
    if t1 - t0 <= 1e-9:
        return None
    return max(0.0, t0), min(1.0, t1)


def _visible_spans(
    a: Vec2, b: Vec2, edge_depth: float, faces2d: Sequence[dict], self_index: int,
) -> list[tuple[Vec2, Vec2]]:
    """The parts of edge ``a→b`` that no NEARER face covers.

    Faces are indexed in an `AABBTree` so only those whose bounds meet the
    edge's bounds are tested — the broad phase from Gap 6.
    """
    from frameforge_sdk.spatial import AABBTree, bounds_of

    tree: AABBTree = faces2d[0].get("_tree") if faces2d and "_tree" in faces2d[0] else None  # type: ignore[assignment]
    if tree is None:
        tree = AABBTree()
        for i, face in enumerate(faces2d):
            if face["pts"]:
                tree.insert(i, bounds_of(face["pts"]))
        if faces2d:
            faces2d[0]["_tree"] = tree

    hidden: list[tuple[float, float]] = []
    edge_box = bounds_of([a, b])
    for j in tree.query(edge_box):
        if j == self_index:
            continue
        other = faces2d[j]
        if other["depth"] <= edge_depth + 1e-9:
            continue                            # not in front of this edge
        if len(other["pts"]) < 3:
            continue
        span = _segment_inside_convex(a, b, other["pts"])
        if span is not None:
            hidden.append(span)

    visible = _subtract_spans(hidden)
    return [(_lerp2(a, b, t0), _lerp2(a, b, t1)) for t0, t1 in visible]


def _subtract_spans(hidden: Sequence[tuple[float, float]]) -> list[tuple[float, float]]:
    """``[0, 1]`` minus the union of ``hidden``."""
    if not hidden:
        return [(0.0, 1.0)]
    merged: list[list[float]] = []
    for lo, hi in sorted(hidden):
        if merged and lo <= merged[-1][1] + 1e-9:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    out: list[tuple[float, float]] = []
    cursor = 0.0
    for lo, hi in merged:
        if lo - cursor > 1e-6:
            out.append((cursor, lo))
        cursor = max(cursor, hi)
    if 1.0 - cursor > 1e-6:
        out.append((cursor, 1.0))
    return out


def _complement_spans(
    a: Vec2, b: Vec2, visible: Sequence[tuple[Vec2, Vec2]],
) -> list[tuple[Vec2, Vec2]]:
    """The hidden remainder of ``a→b`` given its visible pieces."""
    total = math.hypot(b.x - a.x, b.y - a.y)
    if total < 1e-12:
        return []

    def param(p: Vec2) -> float:
        return math.hypot(p.x - a.x, p.y - a.y) / total

    shown = sorted((param(s), param(e)) for s, e in visible)
    return [(_lerp2(a, b, t0), _lerp2(a, b, t1))
            for t0, t1 in _subtract_spans(shown)]


def _lerp2(a: Vec2, b: Vec2, t: float) -> Vec2:
    return Vec2(a.x + t * (b.x - a.x), a.y + t * (b.y - a.y))

"""Build the SVG assets of the GitHub profile README, in a light and a dark theme.

Usage: python scripts/build_assets.py

Standard library only. Every asset is written twice, as assets/<name>-light.svg and
assets/<name>-dark.svg; the README picks one with <picture> and prefers-color-scheme.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Final, Literal, Protocol, final
from xml.sax.saxutils import escape

type ThemeName = Literal["light", "dark"]
type AccentName = Literal["cyan", "amber", "violet", "emerald", "rose", "slate"]
type IconName = Literal["lakehouse", "stream", "agents", "brackets", "sparkle", "briefcase"]
type Anchor = Literal["start", "middle", "end"]
type FontFamily = Literal["sans", "mono"]


@final
@dataclass(frozen=True, slots=True)
class Theme:
    name: ThemeName
    surface: str
    raised: str
    border: str
    edge: str
    text: str
    body: str
    muted: str
    grid: str
    accents: Mapping[AccentName, str]

    def accent(self, accent_name: AccentName) -> str:
        return self.accents[accent_name]


THEMES: Final[tuple[Theme, ...]] = (
    Theme(
        name="dark",
        surface="#0f141b",
        raised="#171d26",
        border="#2a313c",
        edge="#3a4350",
        text="#e6edf3",
        body="#c4ccd6",
        muted="#8b949e",
        grid="#26303b",
        accents={
            "cyan": "#22d3ee",
            "amber": "#fbbf24",
            "violet": "#a78bfa",
            "emerald": "#34d399",
            "rose": "#fb7185",
            "slate": "#94a3b8",
        },
    ),
    Theme(
        name="light",
        surface="#ffffff",
        raised="#f4f6f9",
        border="#d5dbe2",
        edge="#c2cad4",
        text="#1f2328",
        body="#3d4651",
        muted="#636c76",
        grid="#e3e8ee",
        accents={
            "cyan": "#0e7490",
            "amber": "#b45309",
            "violet": "#6d28d9",
            "emerald": "#047857",
            "rose": "#be123c",
            "slate": "#475569",
        },
    ),
)


@final
class Typography:
    SANS: Final[str] = (
        "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
    )
    MONO: Final[str] = (
        "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
    )
    MONO_ADVANCE: Final[float] = 0.62

    @classmethod
    def mono_width(cls, content: str, size: float) -> float:
        return len(content) * size * cls.MONO_ADVANCE


@final
class Markup:
    """Small builders for the SVG elements the assets share."""

    @staticmethod
    def text(
        x: float,
        y: float,
        content: str,
        *,
        size: float,
        fill: str,
        family: FontFamily = "sans",
        weight: int = 400,
        anchor: Anchor = "start",
        letter_spacing: float = 0.0,
    ) -> str:
        return (
            f'<text x="{x:g}" y="{y:g}" class="{family}" font-size="{size:g}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" '
            f'letter-spacing="{letter_spacing:g}">{escape(content)}</text>'
        )

    @staticmethod
    def rect(
        x: float,
        y: float,
        width: float,
        height: float,
        *,
        radius: float,
        fill: str,
        stroke: str = "none",
        opacity: float = 1.0,
    ) -> str:
        return (
            f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" rx="{radius:g}" '
            f'fill="{fill}" stroke="{stroke}" fill-opacity="{opacity:g}"/>'
        )

    @staticmethod
    def packet(path: str, *, fill: str, duration: float, offset: float, radius: float = 3.0) -> str:
        return (
            f'<circle r="{radius:g}" fill="{fill}">'
            f'<animateMotion dur="{duration:g}s" begin="-{offset:g}s" repeatCount="indefinite" '
            f'path="{path}"/></circle>'
        )


@final
@dataclass(frozen=True, slots=True)
class Chip:
    label: str
    size: float = 11.0
    height: float = 24.0
    padding: float = 9.0

    @property
    def width(self) -> float:
        return Typography.mono_width(self.label, self.size) + 2 * self.padding

    def render(self, x: float, y: float, theme: Theme, dot_color: str | None = None) -> str:
        dot_space = 10.0 if dot_color else 0.0
        parts = [
            Markup.rect(
                x, y, self.width + dot_space, self.height, radius=7, fill=theme.raised,
                stroke=theme.border,
            )
        ]
        if dot_color:
            parts.append(
                f'<circle cx="{x + self.padding + 2:g}" cy="{y + self.height / 2:g}" r="3" '
                f'fill="{dot_color}"/>'
            )
        parts.append(
            Markup.text(
                x + self.width / 2 + dot_space, y + self.height / 2 + self.size * 0.36,
                self.label, size=self.size, fill=theme.body, family="mono", anchor="middle",
            )
        )
        return "".join(parts)

    def rendered_width(self, has_dot: bool) -> float:
        return self.width + (10.0 if has_dot else 0.0)


@final
class SvgDocument:
    def __init__(self, width: int, height: int, title: str) -> None:
        self._width = width
        self._height = height
        self._title = title
        self._definitions: list[str] = []
        self._elements: list[str] = []

    def define(self, markup: str) -> None:
        self._definitions.append(markup)

    def add(self, markup: str) -> None:
        self._elements.append(markup)

    def render(self) -> str:
        style = (
            "<style>"
            f".sans{{font-family:{Typography.SANS};}}"
            f".mono{{font-family:{Typography.MONO};}}"
            "@keyframes pulse{0%,100%{opacity:1}50%{opacity:.3}}"
            ".pulse{animation:pulse 2.4s ease-in-out infinite;}"
            "@media (prefers-reduced-motion: reduce){.pulse{animation:none;}}"
            "</style>"
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self._width}" '
            f'height="{self._height}" viewBox="0 0 {self._width} {self._height}" role="img" '
            f'aria-label="{escape(self._title)}">'
            f"<title>{escape(self._title)}</title>"
            f"<defs>{style}{''.join(self._definitions)}</defs>"
            f"{''.join(self._elements)}</svg>\n"
        )


class Asset(Protocol):
    @property
    def name(self) -> str: ...

    def render(self, theme: Theme) -> str: ...


@final
@dataclass(frozen=True, slots=True)
class GraphNode:
    x: float
    y: float
    label: str
    accent: AccentName
    radius: float = 8.0


@final
class HeaderBanner:
    WIDTH: Final[int] = 900
    HEIGHT: Final[int] = 300

    NODES: Final[Mapping[str, GraphNode]] = {
        "api": GraphNode(590, 96, "api", "cyan"),
        "db": GraphNode(590, 154, "db", "cyan"),
        "docs": GraphNode(590, 212, "docs", "cyan"),
        "kafka": GraphNode(692, 154, "kafka", "amber", 11),
        "spark": GraphNode(782, 154, "spark", "amber", 11),
        "lake": GraphNode(856, 110, "lake", "emerald"),
        "llm": GraphNode(856, 198, "llm", "violet"),
    }
    EDGES: Final[tuple[tuple[str, str], ...]] = (
        ("api", "kafka"),
        ("db", "kafka"),
        ("docs", "kafka"),
        ("kafka", "spark"),
        ("spark", "lake"),
        ("spark", "llm"),
    )
    METRICS: Final[tuple[tuple[str, str, AccentName], ...]] = (
        ("17 yrs", "in data", "cyan"),
        ("4 yrs", "remote · UK & US teams", "violet"),
        ("−60%", "runtime at Elastacloud", "emerald"),
    )

    @property
    def name(self) -> str:
        return "header"

    def render(self, theme: Theme) -> str:
        document = SvgDocument(
            self.WIDTH, self.HEIGHT,
            "Daniel Santos. Senior Data Engineer, Data and AI. I build data platforms, streaming "
            "pipelines and the LLM systems that run on top of them.",
        )
        self._define_backdrop(document, theme)
        document.add(
            Markup.rect(0.5, 0.5, self.WIDTH - 1, self.HEIGHT - 1, radius=18, fill=theme.surface,
                        stroke=theme.border)
        )
        document.add(f'<rect x="1" y="1" width="{self.WIDTH - 2}" height="{self.HEIGHT - 2}" '
                     'rx="18" fill="url(#dots)" mask="url(#fade)"/>')
        document.add('<circle cx="724" cy="154" r="190" fill="url(#glow)"/>')
        document.add(self._identity(theme))
        document.add(self._metrics(theme))
        document.add(self._availability(theme))
        document.add(self._graph(theme))
        return document.render()

    def _define_backdrop(self, document: SvgDocument, theme: Theme) -> None:
        document.define(
            '<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
            f'<circle cx="2" cy="2" r="1.2" fill="{theme.grid}"/></pattern>'
            '<linearGradient id="fadeGradient" x1="0" x2="1">'
            '<stop offset="0.3" stop-color="#fff" stop-opacity="0"/>'
            '<stop offset="1" stop-color="#fff" stop-opacity="1"/></linearGradient>'
            f'<mask id="fade"><rect width="{self.WIDTH}" height="{self.HEIGHT}" '
            'fill="url(#fadeGradient)"/></mask>'
            '<radialGradient id="glow">'
            f'<stop offset="0" stop-color="{theme.accent("cyan")}" stop-opacity="0.16"/>'
            f'<stop offset="1" stop-color="{theme.accent("cyan")}" stop-opacity="0"/>'
            "</radialGradient>"
            '<linearGradient id="underline" x1="0" x2="1">'
            f'<stop offset="0" stop-color="{theme.accent("cyan")}"/>'
            f'<stop offset="1" stop-color="{theme.accent("violet")}"/></linearGradient>'
        )

    def _identity(self, theme: Theme) -> str:
        return "".join(
            (
                Markup.text(48, 58, "daniel-dqsdatalabs  ·  Recife, Brazil  ·  UTC−3", size=13,
                            fill=theme.muted, family="mono"),
                Markup.text(46, 114, "Daniel Santos", size=46, fill=theme.text, weight=700,
                            letter_spacing=-0.5),
                '<rect x="48" y="130" width="56" height="4" rx="2" fill="url(#underline)"/>',
                f'<text x="48" y="166" class="sans" font-size="21" font-weight="600" '
                f'fill="{theme.text}">Senior Data Engineer '
                f'<tspan fill="{theme.accent("violet")}">· Data &amp; AI</tspan></text>',
                Markup.text(48, 196, "Data platforms, streaming pipelines, and the", size=15,
                            fill=theme.body),
                Markup.text(48, 217, "LLM systems that run on top of them.", size=15,
                            fill=theme.body),
            )
        )

    def _metrics(self, theme: Theme) -> str:
        parts: list[str] = []
        positions = (48.0, 156.0, 330.0)
        for index, ((figure, caption, accent), x) in enumerate(zip(self.METRICS, positions)):
            if index:
                parts.append(f'<line x1="{x - 18:g}" y1="240" x2="{x - 18:g}" y2="278" '
                             f'stroke="{theme.border}"/>')
            parts.append(Markup.text(x, 258, figure, size=23, fill=theme.accent(accent),
                                     weight=700))
            parts.append(Markup.text(x, 277, caption, size=12, fill=theme.muted))
        return "".join(parts)

    def _availability(self, theme: Theme) -> str:
        emerald = theme.accent("emerald")
        return "".join(
            (
                Markup.rect(694, 30, 178, 28, radius=14, fill=emerald, opacity=0.12),
                f'<circle class="pulse" cx="712" cy="44" r="4" fill="{emerald}"/>',
                Markup.text(724, 48.5, "Open to remote roles", size=12.5, fill=emerald,
                            weight=600),
            )
        )

    def _graph(self, theme: Theme) -> str:
        parts: list[str] = []
        for index, (source_key, target_key) in enumerate(self.EDGES):
            path = self._edge_path(self.NODES[source_key], self.NODES[target_key])
            parts.append(f'<path d="{path}" fill="none" stroke="{theme.edge}" '
                         'stroke-width="1.6"/>')
            color = theme.accent(self.NODES[source_key].accent)
            parts.append(Markup.packet(path, fill=color, duration=2.8, offset=index * 0.45))
            parts.append(Markup.packet(path, fill=color, duration=2.8, offset=index * 0.45 + 1.4))
        for node in self.NODES.values():
            color = theme.accent(node.accent)
            parts.append(f'<circle cx="{node.x:g}" cy="{node.y:g}" r="{node.radius:g}" '
                         f'fill="{theme.surface}" stroke="{color}" stroke-width="2"/>')
            parts.append(f'<circle class="pulse" cx="{node.x:g}" cy="{node.y:g}" '
                         f'r="{node.radius / 2.6:g}" fill="{color}"/>')
            parts.append(Markup.text(node.x, node.y + node.radius + 15, node.label, size=10.5,
                                     fill=theme.muted, family="mono", anchor="middle"))
        return "".join(parts)

    @staticmethod
    def _edge_path(source: GraphNode, target: GraphNode) -> str:
        if source.y == target.y:
            return f"M{source.x:g},{source.y:g} L{target.x:g},{target.y:g}"
        middle = (source.x + target.x) / 2
        return (f"M{source.x:g},{source.y:g} C{middle:g},{source.y:g} {middle:g},{target.y:g} "
                f"{target.x:g},{target.y:g}")


@final
@dataclass(frozen=True, slots=True)
class PipelineStage:
    title: str
    accent: AccentName
    items: tuple[str, ...]


@final
class PipelineDiagram:
    WIDTH: Final[int] = 900
    HEIGHT: Final[int] = 236
    COLUMN_WIDTH: Final[int] = 156
    GAP: Final[int] = 30
    FLOW_Y: Final[int] = 128

    STAGES: Final[tuple[PipelineStage, ...]] = (
        PipelineStage("01  SOURCES", "slate", ("REST APIs", "Databases", "Event streams",
                                                "Documents")),
        PipelineStage("02  INGEST", "cyan", ("Kafka", "Debezium CDC", "Event Hubs", "Scrapers")),
        PipelineStage("03  PROCESS", "amber", ("Spark", "Databricks", "Flink", "DuckDB")),
        PipelineStage("04  STORE", "emerald", ("Delta Lake", "Iceberg", "PostgreSQL",
                                              "S3 · ADLS")),
        PipelineStage("05  SERVE", "violet", ("Power BI", "REST APIs", "LLM pipelines",
                                             "Agents · MCP")),
    )

    @property
    def name(self) -> str:
        return "pipeline"

    def render(self, theme: Theme) -> str:
        document = SvgDocument(
            self.WIDTH, self.HEIGHT,
            "What I build, end to end: sources, ingestion, processing, storage and serving, "
            "from Kafka and Spark to lakehouse tables, BI and LLM pipelines.",
        )
        document.add(self._flow(theme))
        for index, stage in enumerate(self.STAGES):
            document.add(self._stage(stage, index * (self.COLUMN_WIDTH + self.GAP), theme))
        return document.render()

    def _flow(self, theme: Theme) -> str:
        path = f"M0,{self.FLOW_Y} L{self.WIDTH},{self.FLOW_Y}"
        parts = [f'<path d="{path}" stroke="{theme.edge}" stroke-width="1.5" '
                 'stroke-dasharray="3 5" fill="none"/>']
        for index in range(4):
            parts.append(Markup.packet(path, fill=theme.accent("cyan"), duration=7.0,
                                       offset=index * 1.75))
        for index in range(1, len(self.STAGES)):
            center = index * (self.COLUMN_WIDTH + self.GAP) - self.GAP / 2
            parts.append(f'<path d="M{center - 3:g},{self.FLOW_Y - 6} l6,6 l-6,6" fill="none" '
                         f'stroke="{theme.muted}" stroke-width="1.8" stroke-linecap="round" '
                         'stroke-linejoin="round"/>')
        return "".join(parts)

    def _stage(self, stage: PipelineStage, x: float, theme: Theme) -> str:
        color = theme.accent(stage.accent)
        parts = [
            Markup.text(x + 2, 20, stage.title, size=11.5, fill=color, family="mono", weight=700,
                        letter_spacing=1.2),
            Markup.rect(x + 0.5, 34.5, self.COLUMN_WIDTH - 1, 186, radius=12, fill=theme.surface,
                        stroke=theme.border),
        ]
        for row, item in enumerate(stage.items):
            top = 52 + row * 40
            parts.append(Markup.rect(x + 12, top, self.COLUMN_WIDTH - 24, 30, radius=8,
                                     fill=theme.raised, stroke=theme.border))
            parts.append(f'<circle cx="{x + 25:g}" cy="{top + 15:g}" r="3" fill="{color}"/>')
            parts.append(Markup.text(x + 36, top + 19.5, item, size=11.5, fill=theme.body,
                                     family="mono"))
        return "".join(parts)


@final
@dataclass(frozen=True, slots=True)
class ProjectCard:
    slug: str
    title: str
    subtitle: str
    lines: tuple[str, str, str]
    chips: tuple[str, ...]
    accent: AccentName
    icon: IconName
    is_public: bool = True

    WIDTH: ClassVar[int] = 440
    HEIGHT: ClassVar[int] = 196
    CHIP_AREA: ClassVar[float] = 392.0
    CHIP_GAP: ClassVar[float] = 6.0

    @property
    def name(self) -> str:
        return f"card-{self.slug}"

    def render(self, theme: Theme) -> str:
        document = SvgDocument(self.WIDTH, self.HEIGHT,
                               f"{self.title}: {self.subtitle}. {' '.join(self.lines)}")
        color = theme.accent(self.accent)
        document.add(Markup.rect(0.5, 0.5, self.WIDTH - 1, self.HEIGHT - 1, radius=14,
                                 fill=theme.surface, stroke=theme.border))
        document.add(Markup.rect(24, 24, 38, 38, radius=10, fill=color, opacity=0.14))
        document.add(f'<g fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" '
                     f'stroke-linejoin="round">{IconLibrary.draw(self.icon)}</g>')
        document.add(Markup.text(76, 40, self.title, size=17, fill=theme.text, family="mono",
                                 weight=700))
        document.add(Markup.text(76, 58, self.subtitle, size=12, fill=theme.muted))
        document.add(self._corner(theme))
        for row, line in enumerate(self.lines):
            document.add(Markup.text(24, 96 + row * 20, line, size=13.5, fill=theme.body))
        document.add(self._chips(theme))
        return document.render()

    def _corner(self, theme: Theme) -> str:
        if self.is_public:
            return (f'<path d="M402,28 l10,0 l0,10 M412,28 l-12,12" fill="none" '
                    f'stroke="{theme.muted}" stroke-width="1.8" stroke-linecap="round" '
                    'stroke-linejoin="round"/>')
        return "".join(
            (
                Markup.rect(350, 24, 66, 22, radius=11, fill=theme.raised, stroke=theme.border),
                Markup.text(383, 39, "private", size=11, fill=theme.muted, family="mono",
                            anchor="middle"),
            )
        )

    def _chips(self, theme: Theme) -> str:
        chips = [Chip(label) for label in self.chips]
        total = sum(chip.width for chip in chips) + self.CHIP_GAP * (len(chips) - 1)
        if total > self.CHIP_AREA:
            raise ValueError(f"{self.slug}: chips need {total:.0f}px of {self.CHIP_AREA:.0f}px")
        parts: list[str] = []
        x = 24.0
        for chip in chips:
            parts.append(chip.render(x, 150, theme))
            x += chip.width + self.CHIP_GAP
        return "".join(parts)


@final
class IconLibrary:
    """Line icons drawn in a 38px box whose top-left corner is at (24, 24)."""

    PATHS: Final[Mapping[IconName, str]] = {
        "lakehouse": (
            '<ellipse cx="43" cy="35" rx="9" ry="3.5"/>'
            '<path d="M34,35 v14 a9,3.5 0 0 0 18,0 v-14"/>'
            '<path d="M34,42 a9,3.5 0 0 0 18,0"/>'
        ),
        "stream": (
            '<path d="M33,36 q2.5,-3 5,0 t5,0 t5,0 t5,0"/>'
            '<path d="M33,43 q2.5,-3 5,0 t5,0 t5,0 t5,0"/>'
            '<path d="M33,50 q2.5,-3 5,0 t5,0 t5,0 t5,0"/>'
        ),
        "agents": (
            '<path d="M43,36 L36,49 M43,36 L50,49 M36,49 L50,49"/>'
            '<circle cx="43" cy="34" r="3.2"/><circle cx="35" cy="50" r="3.2"/>'
            '<circle cx="51" cy="50" r="3.2"/>'
        ),
        "brackets": '<path d="M38,36 l-6,7 l6,7 M48,36 l6,7 l-6,7 M45,34 l-4,18"/>',
        "sparkle": (
            '<path d="M43,32 C44,39 46,41 53,43 C46,45 44,47 43,54 C42,47 40,45 33,43 '
            'C40,41 42,39 43,32 Z"/>'
        ),
        "briefcase": (
            '<rect x="33" y="37" width="20" height="14" rx="2.5"/>'
            '<path d="M39,37 v-3 h8 v3 M33,43 h20"/>'
        ),
    }

    @classmethod
    def draw(cls, icon: IconName) -> str:
        return cls.PATHS[icon]


@final
@dataclass(frozen=True, slots=True)
class CareerChapter:
    role: str
    period: str
    tags: str
    start_year: float
    end_year: float
    accent: AccentName


@final
class CareerTimeline:
    WIDTH: Final[int] = 900
    HEIGHT: Final[int] = 206
    BAR_Y: Final[int] = 62
    BAR_LEFT: Final[int] = 20
    BAR_RIGHT: Final[int] = 880
    FIRST_YEAR: Final[float] = 2006.5
    LAST_YEAR: Final[float] = 2027.0
    SLOT_TOP: Final[int] = 128

    CHAPTERS: Final[tuple[CareerChapter, ...]] = (
        CareerChapter("Software developer", "2006 – 2009", "C# · ASP.NET", 2006.5, 2009.3,
                      "slate"),
        CareerChapter("BI specialist", "2009 – 2014", "SQL Server · SSAS", 2009.3, 2014.0,
                      "amber"),
        CareerChapter("Data consultant", "2014 – 2021", "AWS · Azure · Spark", 2014.0, 2021.1,
                      "cyan"),
        CareerChapter("Elastacloud, UK", "2021 – 2023 · remote", "Databricks · Python", 2021.1,
                      2023.0, "violet"),
        CareerChapter("GSTi, US", "2023 – 2024 · remote", "AWS · Python · Django", 2023.0, 2025.0,
                      "rose"),
        CareerChapter("Data & AI engineer", "2025 – now", "LLMs · MCP · agents", 2025.0, 2027.0,
                      "emerald"),
    )
    REMOTE_SPAN: Final[tuple[float, float]] = (2021.1, 2025.0)

    @property
    def name(self) -> str:
        return "timeline"

    def render(self, theme: Theme) -> str:
        document = SvgDocument(
            self.WIDTH, self.HEIGHT,
            "Career timeline: software developer 2006 to 2009, BI specialist 2009 to 2014, data "
            "consultant 2014 to 2021, Elastacloud UK remote 2021 to 2023, GSTi US remote 2023 to "
            "2024, data and AI engineer since 2025.",
        )
        document.add(self._remote_bracket(theme))
        document.add(Markup.text(self.BAR_LEFT, self.BAR_Y - 14, "2006", size=11,
                                 fill=theme.muted, family="mono"))
        slot_width = self.WIDTH / len(self.CHAPTERS)
        for index, chapter in enumerate(self.CHAPTERS):
            document.add(self._chapter(chapter, slot_width * (index + 0.5), index, theme))
        end = self.BAR_RIGHT
        emerald = theme.accent("emerald")
        document.add(f'<circle class="pulse" cx="{end:g}" cy="{self.BAR_Y + 4}" r="7" '
                     f'fill="{emerald}" fill-opacity="0.35"/>')
        document.add(f'<circle cx="{end:g}" cy="{self.BAR_Y + 4}" r="3.5" fill="{emerald}"/>')
        return document.render()

    def _year_x(self, year: float) -> float:
        span = self.LAST_YEAR - self.FIRST_YEAR
        return self.BAR_LEFT + (year - self.FIRST_YEAR) / span * (self.BAR_RIGHT - self.BAR_LEFT)

    def _remote_bracket(self, theme: Theme) -> str:
        left, right = (self._year_x(year) for year in self.REMOTE_SPAN)
        top = self.BAR_Y - 20
        return "".join(
            (
                f'<path d="M{left:g},{top + 8} v-6 h{right - left:g} v6" fill="none" '
                f'stroke="{theme.muted}" stroke-width="1.2"/>',
                Markup.text((left + right) / 2, top - 8, "4 yrs remote · UK & US", size=11.5,
                            fill=theme.muted, family="mono", anchor="middle"),
            )
        )

    def _chapter(self, chapter: CareerChapter, slot_center: float, index: int,
                 theme: Theme) -> str:
        color = theme.accent(chapter.accent)
        left = self._year_x(chapter.start_year)
        right = self._year_x(chapter.end_year)
        segment_center = (left + right) / 2
        is_first = index == 0
        is_last = index == len(self.CHAPTERS) - 1
        radius = 4 if is_first or is_last else 0
        bar = Markup.rect(left + (0 if is_first else 1), self.BAR_Y, right - left - 2 + (1 if is_first else 0),
                          8, radius=radius, fill=color)
        bottom = self.BAR_Y + 8
        connector = (
            f'<path d="M{segment_center:g},{bottom + 4} C{segment_center:g},{bottom + 34} '
            f'{slot_center:g},{self.SLOT_TOP - 34} {slot_center:g},{self.SLOT_TOP - 8}" '
            f'fill="none" stroke="{color}" stroke-opacity="0.55" stroke-width="1.4"/>'
            f'<circle cx="{slot_center:g}" cy="{self.SLOT_TOP - 6}" r="3" fill="{color}"/>'
        )
        labels = "".join(
            (
                Markup.text(slot_center, self.SLOT_TOP + 16, chapter.role, size=13.5,
                            fill=theme.text, weight=700, anchor="middle"),
                Markup.text(slot_center, self.SLOT_TOP + 35, chapter.period, size=12,
                            fill=theme.muted, anchor="middle"),
                Markup.text(slot_center, self.SLOT_TOP + 55, chapter.tags, size=11,
                            fill=color, family="mono", anchor="middle"),
            )
        )
        return bar + connector + labels


@final
@dataclass(frozen=True, slots=True)
class StackGroup:
    title: str
    accent: AccentName
    items: tuple[str, ...]


@final
class StackPanel:
    WIDTH: Final[int] = 900
    LABEL_X: Final[int] = 28
    CHIPS_LEFT: Final[int] = 160
    CHIPS_RIGHT: Final[int] = 872
    CHIP_GAP: Final[int] = 8
    ROW_GAP: Final[int] = 8
    GROUP_PADDING: Final[int] = 16
    CHIP: Final[Chip] = Chip("", size=12, height=28, padding=11)

    GROUPS: Final[tuple[StackGroup, ...]] = (
        StackGroup("LANGUAGES", "cyan", ("Python", "SQL")),
        StackGroup("DATA", "amber", ("Apache Spark", "Databricks", "Delta Lake", "Apache Iceberg",
                                     "Kafka", "Debezium", "Flink", "DuckDB", "PostgreSQL")),
        StackGroup("CLOUD", "emerald", ("AWS Lambda", "DynamoDB", "S3", "Azure Data Factory",
                                        "Event Hubs", "Synapse", "ADLS")),
        StackGroup("AI", "violet", ("LLM APIs", "MCP", "Agents", "llama.cpp", "MLX", "Ollama",
                                      "Claude Code", "Grok Build", "OpenCode", "herdr", "RAG",
                                      "Local LLMs")),
        StackGroup("DELIVERY", "rose", ("Docker", "GitHub Actions", "Django", "Celery", "uv",
                                        "ruff", "pytest")),
    )

    @property
    def name(self) -> str:
        return "stack"

    def render(self, theme: Theme) -> str:
        rows = [self._layout(group) for group in self.GROUPS]
        heights = [self._group_height(len(row)) for row in rows]
        height = sum(heights) + 2
        document = SvgDocument(
            self.WIDTH, int(height),
            "Tech stack. " + " ".join(f"{group.title.title()}: {', '.join(group.items)}."
                                     for group in self.GROUPS),
        )
        document.add(Markup.rect(0.5, 0.5, self.WIDTH - 1, height - 1, radius=14,
                                 fill=theme.surface, stroke=theme.border))
        top = 1.0
        for index, (group, lines, group_height) in enumerate(zip(self.GROUPS, rows, heights)):
            if index:
                document.add(f'<line x1="20" y1="{top:g}" x2="{self.WIDTH - 20}" y2="{top:g}" '
                             f'stroke="{theme.border}"/>')
            document.add(self._group(group, lines, top, theme))
            top += group_height
        return document.render()

    def _group_height(self, line_count: int) -> float:
        return 2 * self.GROUP_PADDING + line_count * self.CHIP.height + (line_count - 1) * self.ROW_GAP

    def _layout(self, group: StackGroup) -> list[list[Chip]]:
        lines: list[list[Chip]] = [[]]
        cursor = float(self.CHIPS_LEFT)
        for item in group.items:
            chip = Chip(item, size=self.CHIP.size, height=self.CHIP.height, padding=self.CHIP.padding)
            needed = chip.rendered_width(has_dot=True)
            if cursor + needed > self.CHIPS_RIGHT and lines[-1]:
                lines.append([])
                cursor = float(self.CHIPS_LEFT)
            lines[-1].append(chip)
            cursor += needed + self.CHIP_GAP
        return lines

    def _group(self, group: StackGroup, lines: Sequence[Sequence[Chip]], top: float,
               theme: Theme) -> str:
        color = theme.accent(group.accent)
        parts = [Markup.text(self.LABEL_X, top + self.GROUP_PADDING + 18.5, group.title, size=11.5,
                             fill=color, family="mono", weight=700, letter_spacing=1.4)]
        for line_index, line in enumerate(lines):
            y = top + self.GROUP_PADDING + line_index * (self.CHIP.height + self.ROW_GAP)
            x = float(self.CHIPS_LEFT)
            for chip in line:
                parts.append(chip.render(x, y, theme, dot_color=color))
                x += chip.rendered_width(has_dot=True) + self.CHIP_GAP
        return "".join(parts)


@final
@dataclass(frozen=True, slots=True)
class PrivateProject:
    title: str
    summary: str
    chips: tuple[str, ...]
    accent: AccentName


@final
class PrivateWorkPanel:
    WIDTH: Final[int] = 900
    ROW_HEIGHT: Final[int] = 64
    PADDING: Final[int] = 10
    RIGHT_EDGE: Final[int] = 876
    CHIP_GAP: Final[int] = 6

    PROJECTS: Final[tuple[PrivateProject, ...]] = (
        PrivateProject(
            "Django SaaS in production",
            "LLM and OCR document extraction, Celery workers, versioned releases, pre-migration "
            "backups, auto-rollback.",
            ("Django", "Celery", "Docker", "GitHub Actions"),
            "emerald",
        ),
        PrivateProject(
            "Financial data warehouse on an Oracle ERP",
            "Star schema in PL/SQL, orchestrated ETL with per-step logs, cash flow reconciled to "
            "the cent with the bank.",
            ("Oracle", "PL/SQL", "Power BI"),
            "amber",
        ),
        PrivateProject(
            "Tax-credit recalculation and reconciliation",
            "DuckDB SQL over multi-sheet Excel dumps: recomputes credits by product code and "
            "period, audits every match.",
            ("DuckDB", "Polars", "pytest"),
            "cyan",
        ),
        PrivateProject(
            "Legal report automation",
            "Generates a 340-page report in a legal SaaS, parses 3,500+ case updates, builds the "
            "monthly Word report.",
            ("Playwright", "pypdf", "SQLite"),
            "violet",
        ),
        PrivateProject(
            "Government portal scrapers",
            "Debt registry and e-invoice XML downloads with checkpoints, desktop UIs, and a "
            "lead-generation pipeline.",
            ("Playwright", "Flet", "typer"),
            "rose",
        ),
        PrivateProject(
            "Public financing data explorer",
            "FastAPI over 2.5M+ records in PostgreSQL: async queries, Excel export, monthly "
            "refresh, deployed on Azure.",
            ("FastAPI", "PostgreSQL", "Azure"),
            "slate",
        ),
    )

    @property
    def name(self) -> str:
        return "private-work"

    def render(self, theme: Theme) -> str:
        height = 2 * self.PADDING + len(self.PROJECTS) * self.ROW_HEIGHT
        document = SvgDocument(
            self.WIDTH, height,
            "Private work since 2025. " + " ".join(f"{project.title}: {project.summary}"
                                                  for project in self.PROJECTS),
        )
        document.add(Markup.rect(0.5, 0.5, self.WIDTH - 1, height - 1, radius=14,
                                 fill=theme.surface, stroke=theme.border))
        for index, project in enumerate(self.PROJECTS):
            top = self.PADDING + index * self.ROW_HEIGHT
            if index:
                document.add(f'<line x1="20" y1="{top:g}" x2="{self.WIDTH - 20}" y2="{top:g}" '
                             f'stroke="{theme.border}"/>')
            document.add(self._row(project, top, theme))
        return document.render()

    def _row(self, project: PrivateProject, top: float, theme: Theme) -> str:
        color = theme.accent(project.accent)
        parts = [
            f'<circle cx="30" cy="{top + 24:g}" r="4.5" fill="{color}"/>',
            Markup.text(44, top + 29, project.title, size=14.5, fill=theme.text, weight=700),
            Markup.text(44, top + 50, project.summary, size=13, fill=theme.body),
        ]
        chips = [Chip(label, size=10.5, height=22, padding=8) for label in project.chips]
        x = self.RIGHT_EDGE - sum(chip.width for chip in chips) - self.CHIP_GAP * (len(chips) - 1)
        for chip in chips:
            parts.append(chip.render(x, top + 12, theme))
            x += chip.width + self.CHIP_GAP
        return "".join(parts)


PROJECT_CARDS: Final[tuple[ProjectCard, ...]] = (
    ProjectCard(
        slug="spark-playground",
        title="spark-playground",
        subtitle="lakehouse lab on a local Spark cluster",
        lines=("Six scenarios modeled on problems at scale:",
               "data skew, SCD Type 2 with Delta MERGE, streaming",
               "watermarks, late-data reconciliation. pytest suite."),
        chips=("Spark 4.1", "Delta Lake", "Iceberg", "Unity Catalog"),
        accent="cyan",
        icon="lakehouse",
    ),
    ProjectCard(
        slug="bigdata-stack",
        title="bigdata-stack",
        subtitle="data engineering sandbox",
        lines=("Batch, streaming, object storage and notebooks",
               "in one docker compose up, fed by a synthetic",
               "data producer. Kafka 4.0 running in KRaft mode."),
        chips=("Spark", "Flink", "Kafka 4.0", "MinIO", "Postgres"),
        accent="amber",
        icon="stream",
    ),
    ProjectCard(
        slug="agents",
        title="agents",
        subtitle="one LLM client, many agent frameworks",
        lines=("One client drives OpenAI Agents SDK, CrewAI,",
               "AutoGen, LangGraph, smolagents and MCP against",
               "the same local model (llama.cpp, LM Studio, vLLM)."),
        chips=("Python 3.13", "LangGraph", "MCP", "Pydantic"),
        accent="violet",
        icon="agents",
    ),
    ProjectCard(
        slug="ministack",
        title="ministack",
        subtitle="typed wrappers for a local AWS emulator",
        lines=("Develop data pipelines without an AWS account:",
               "390 operations across 10 services (S3, Glue,",
               "Kinesis, EMR, Step Functions), all unit-tested."),
        chips=("boto3", "S3", "Glue", "Kinesis", "pytest", "ruff"),
        accent="emerald",
        icon="brackets",
    ),
    ProjectCard(
        slug="tech-demos",
        title="tech-demos",
        subtitle="AI demos built with coding agents",
        lines=("A monorepo where coding agents ship small AI",
               "demos behind a strict quality gate: an MCP",
               "server and small-model training labs."),
        chips=("MCP", "Gemma 270M", "Unsloth", "ruff", "ty"),
        accent="rose",
        icon="sparkle",
    ),
)


@final
class AssetBuilder:
    def __init__(self, output_directory: Path, assets: Sequence[Asset]) -> None:
        self._output_directory = output_directory
        self._assets = assets

    def build(self) -> list[Path]:
        self._output_directory.mkdir(parents=True, exist_ok=True)
        written: list[Path] = []
        for asset in self._assets:
            for theme in THEMES:
                target = self._output_directory / f"{asset.name}-{theme.name}.svg"
                target.write_text(asset.render(theme), encoding="utf-8")
                written.append(target)
        return written


if __name__ == "__main__":
    repository_root = Path(__file__).resolve().parent.parent
    builder = AssetBuilder(
        repository_root / "assets",
        (HeaderBanner(), PipelineDiagram(), *PROJECT_CARDS, PrivateWorkPanel(), CareerTimeline(),
         StackPanel()),
    )
    for path in builder.build():
        print(path.relative_to(repository_root))

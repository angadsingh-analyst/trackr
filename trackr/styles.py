"""Shared design tokens for the Trackr UI."""

BG_PAGE = "#F6F7F9"
BG_SURFACE = "#FFFFFF"
BG_SECONDARY = "#F1F3F5"
TEXT_PRIMARY = "#1F2937"
TEXT_SECONDARY = "#6B7280"
TEXT_MUTED = "#64748B"
BORDER = "#E3E7EC"

ACCENT = "#5666D8"
ACCENT_HOVER = "#4654BC"
ACCENT_TINT = "#EEF0FF"

STATUS_OPEN_FG = "#3B6FB6"
STATUS_OPEN_BG = "#EDF4FC"
STATUS_IN_PROGRESS_FG = "#9A6214"
STATUS_IN_PROGRESS_BG = "#FFF6E7"
STATUS_RESOLVED_FG = "#3B7654"
STATUS_RESOLVED_BG = "#EDF7F1"

# Soft Pulse surfaces derived from the semantic status system.
PULSE_ATTENTION_FG = STATUS_IN_PROGRESS_FG
PULSE_ATTENTION_TINT = "#FFF7EE"
PULSE_CLEAR_FG = STATUS_RESOLVED_FG
PULSE_CLEAR_TINT = STATUS_RESOLVED_BG

PRIORITY_CRITICAL_FG = "#B04545"
PRIORITY_CRITICAL_BG = "#FCEEEE"
PRIORITY_HIGH_FG = "#9E5C1E"
PRIORITY_HIGH_BG = "#FFF2E7"
PRIORITY_MEDIUM_FG = "#596579"
PRIORITY_MEDIUM_BG = "#EEF1F5"
PRIORITY_LOW_FG = "#616E82"
PRIORITY_LOW_BG = "#F3F5F7"

ACCENT_CRITICAL = PRIORITY_CRITICAL_FG

SIDEBAR_WIDTH = "240px"
CONTENT_MAX_WIDTH = "72rem"
CONTENT_X_PADDING = "px-4 sm:px-6 lg:px-10"
TRANSITION = "background-color 150ms ease, color 150ms ease, border-color 150ms ease"
RADIUS_CONTROL = "6px"
RADIUS_PANEL = "8px"
PULSE_DOT_CSS = f"""
@keyframes trackr-pulse-dot {{
  0%, 100% {{
    transform: scale(1);
    opacity: 0.88;
    box-shadow: 0 0 0 0 var(--trackr-pulse-glow);
  }}
  50% {{
    transform: scale(1.16);
    opacity: 1;
    box-shadow: 0 0 0 4px var(--trackr-pulse-glow);
  }}
}}
.trackr-pulse-dot {{
  animation: trackr-pulse-dot 2.4s ease-in-out infinite;
  --trackr-pulse-glow: rgba(86, 102, 216, 0.16);
}}
.trackr-pulse-card-attention {{
  background-color: {PULSE_ATTENTION_TINT};
  border-left: 3px solid {PULSE_ATTENTION_FG};
  --trackr-pulse-glow: rgba(154, 98, 20, 0.16);
}}
.trackr-pulse-card-attention .trackr-pulse-title {{
  color: {PULSE_ATTENTION_FG};
}}
.trackr-pulse-card-attention .trackr-pulse-dot {{
  background-color: {PULSE_ATTENTION_FG};
}}
.trackr-pulse-card-monitoring {{
  background-color: {ACCENT_TINT};
  border-left: 3px solid {ACCENT};
  --trackr-pulse-glow: rgba(86, 102, 216, 0.16);
}}
.trackr-pulse-card-monitoring .trackr-pulse-title {{
  color: {ACCENT};
}}
.trackr-pulse-card-monitoring .trackr-pulse-dot {{
  background-color: {ACCENT};
}}
.trackr-pulse-card-clear {{
  background-color: {PULSE_CLEAR_TINT};
  border-left: 3px solid {PULSE_CLEAR_FG};
  --trackr-pulse-glow: rgba(59, 118, 84, 0.16);
}}
.trackr-pulse-card-clear .trackr-pulse-title {{
  color: {PULSE_CLEAR_FG};
}}
.trackr-pulse-card-clear .trackr-pulse-dot {{
  background-color: {PULSE_CLEAR_FG};
}}
@media (prefers-reduced-motion: reduce) {{
  .trackr-pulse-dot {{
    animation: none;
    opacity: 1;
    box-shadow: none;
  }}
}}
"""
PULSE_METRIC_CSS = f"""
.trackr-pulse-metrics {{
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  column-gap: 1.25rem;
  row-gap: 0.5rem;
  width: 100%;
}}
.trackr-pulse-metric-link {{
  display: inline-flex;
  flex-shrink: 0;
  cursor: pointer;
  text-decoration: none;
  border-radius: 6px;
  white-space: nowrap;
}}
.trackr-pulse-metric {{
  display: inline-flex;
  flex-direction: row;
  align-items: baseline;
  column-gap: 0.375rem;
  flex-shrink: 0;
  white-space: nowrap;
}}
.trackr-pulse-metric-value {{
  color: {TEXT_PRIMARY};
  font-weight: 500;
}}
.trackr-pulse-metric-label {{
  color: {TEXT_SECONDARY};
  font-weight: 400;
}}
.trackr-pulse-metric-link:hover .trackr-pulse-metric-value,
.trackr-pulse-metric-link:hover .trackr-pulse-metric-label {{
  text-decoration: underline;
  text-underline-offset: 3px;
}}
.trackr-pulse-card-attention .trackr-pulse-metric-link:hover .trackr-pulse-metric-value,
.trackr-pulse-card-attention .trackr-pulse-metric-link:hover .trackr-pulse-metric-label {{
  color: {PULSE_ATTENTION_FG};
}}
.trackr-pulse-card-monitoring .trackr-pulse-metric-link:hover .trackr-pulse-metric-value,
.trackr-pulse-card-monitoring .trackr-pulse-metric-link:hover .trackr-pulse-metric-label {{
  color: {ACCENT};
}}
.trackr-pulse-card-clear .trackr-pulse-metric-link:hover .trackr-pulse-metric-value,
.trackr-pulse-card-clear .trackr-pulse-metric-link:hover .trackr-pulse-metric-label {{
  color: {PULSE_CLEAR_FG};
}}
.trackr-pulse-metric-link:focus-visible {{
  outline: 2px solid {ACCENT};
  outline-offset: 2px;
}}
"""
CHART_GRID = "#EDF0F3"
CHART_TICK = TEXT_SECONDARY
CHART_TOOLTIP_CONTENT = {
    "background": BG_SURFACE,
    "border": f"1px solid {BORDER}",
    "borderRadius": RADIUS_CONTROL,
    "padding": "8px 10px",
    "boxShadow": "0 4px 12px rgba(31, 41, 55, 0.06)",
}
CHART_TOOLTIP_LABEL = {
    "color": TEXT_PRIMARY,
    "fontWeight": "500",
    "margin": "0 0 2px 0",
}
CHART_TOOLTIP_ITEM = {
    "color": TEXT_SECONDARY,
    "textTransform": "none",
    "padding": "0",
}

CONTENT_INNER = {
    "maxWidth": CONTENT_MAX_WIDTH,
    "width": "100%",
    "marginLeft": "auto",
    "marginRight": "auto",
}

FOCUS_VISIBLE = {
    "outline": f"2px solid {ACCENT}",
    "outlineOffset": "2px",
}

DISABLED_CONTROL = {
    "opacity": "0.65",
    "cursor": "not-allowed",
}

DIALOG_MAX_HEIGHT = "calc(100vh - 2rem)"
DIALOG_SURFACE = {
    "width": "100%",
    "maxWidth": "min(480px, calc(100vw - 2rem))",
    "maxHeight": DIALOG_MAX_HEIGHT,
    "overflowY": "auto",
}
DIALOG_DELETE_SURFACE = {
    **DIALOG_SURFACE,
    "maxWidth": "min(420px, calc(100vw - 2rem))",
}

LINK = {
    "color": ACCENT,
    "transition": TRANSITION,
    "_hover": {"color": ACCENT_HOVER},
    "_focus_visible": FOCUS_VISIBLE,
}

PANEL = {
    "backgroundColor": BG_SURFACE,
    "borderColor": BORDER,
    "borderRadius": RADIUS_PANEL,
}

TAG_CHIP = {
    "color": ACCENT,
    "borderColor": ACCENT_TINT,
    "backgroundColor": ACCENT_TINT,
}

TAG_OVERFLOW = {
    "color": TEXT_SECONDARY,
    "borderColor": BG_SECONDARY,
    "backgroundColor": BG_SECONDARY,
}

# Shared chrome around Radix size="2". Do not set height or padding here.
BUTTON_BASE = {
    "borderRadius": RADIUS_CONTROL,
    "borderWidth": "1px",
    "borderStyle": "solid",
    "fontWeight": "500",
    "transition": TRANSITION,
    "_focus_visible": FOCUS_VISIBLE,
    "_disabled": DISABLED_CONTROL,
}

PRIMARY_BUTTON = {
    **BUTTON_BASE,
    "backgroundColor": ACCENT,
    "color": BG_SURFACE,
    "borderColor": ACCENT,
    "_hover": {
        "backgroundColor": ACCENT_HOVER,
        "borderColor": ACCENT_HOVER,
        "color": BG_SURFACE,
    },
}

OUTLINE_BUTTON = {
    **BUTTON_BASE,
    "color": ACCENT,
    "borderColor": ACCENT,
    "backgroundColor": BG_SURFACE,
    "_hover": {
        "backgroundColor": ACCENT_TINT,
        "color": ACCENT_HOVER,
        "borderColor": ACCENT_HOVER,
    },
}

SECONDARY_BUTTON = {
    **BUTTON_BASE,
    "color": TEXT_PRIMARY,
    "borderColor": BORDER,
    "backgroundColor": BG_SURFACE,
    "_hover": {
        "backgroundColor": BG_SECONDARY,
        "color": TEXT_PRIMARY,
        "borderColor": BORDER,
    },
}

DESTRUCTIVE_BUTTON = {
    **BUTTON_BASE,
    "backgroundColor": ACCENT_CRITICAL,
    "color": BG_SURFACE,
    "borderColor": ACCENT_CRITICAL,
    "_hover": {
        "backgroundColor": ACCENT_CRITICAL,
        "color": BG_SURFACE,
        "opacity": "0.9",
    },
}

DESTRUCTIVE_OUTLINE_BUTTON = {
    **BUTTON_BASE,
    "color": ACCENT_CRITICAL,
    "borderColor": ACCENT_CRITICAL,
    "backgroundColor": BG_SURFACE,
    "_hover": {
        "backgroundColor": PRIORITY_CRITICAL_BG,
        "color": ACCENT_CRITICAL,
        "borderColor": ACCENT_CRITICAL,
    },
}

GHOST_BUTTON = {
    **BUTTON_BASE,
    "color": TEXT_PRIMARY,
    "backgroundColor": "transparent",
    "borderColor": "transparent",
    "_hover": {
        "backgroundColor": BG_SECONDARY,
        "color": TEXT_PRIMARY,
        "borderColor": "transparent",
    },
}

DESTRUCTIVE_GHOST_BUTTON = {
    **BUTTON_BASE,
    "color": ACCENT_CRITICAL,
    "backgroundColor": "transparent",
    "borderColor": "transparent",
    "_hover": {
        "backgroundColor": PRIORITY_CRITICAL_BG,
        "color": ACCENT_CRITICAL,
        "borderColor": "transparent",
    },
}

LIST_ROW_HOVER = {
    "transition": TRANSITION,
    "_hover": {"backgroundColor": BG_SECONDARY},
}

MUTATION_BUTTON = {
    "minWidth": "8.5rem",
}

FILTER_CONTROL = {
    "backgroundColor": BG_SURFACE,
    "borderColor": BORDER,
    "borderWidth": "1px",
    "borderStyle": "solid",
    "borderRadius": RADIUS_CONTROL,
    "color": TEXT_PRIMARY,
    "boxShadow": "none",
    "transition": TRANSITION,
    "_focus_visible": FOCUS_VISIBLE,
    "_disabled": DISABLED_CONTROL,
}

TABLE_HEADER = {
    "color": TEXT_MUTED,
    "fontWeight": "500",
    "fontSize": "12px",
}

TABLE_EDIT_BUTTON = {
    **BUTTON_BASE,
    "color": TEXT_PRIMARY,
    "borderColor": BORDER,
    "backgroundColor": BG_SURFACE,
    "_hover": {
        "backgroundColor": BG_SECONDARY,
        "color": TEXT_PRIMARY,
        "borderColor": BORDER,
    },
}

TABLE_DELETE_BUTTON = {
    **BUTTON_BASE,
    "color": ACCENT_CRITICAL,
    "borderColor": BORDER,
    "backgroundColor": BG_SURFACE,
    "_hover": {
        "backgroundColor": PRIORITY_CRITICAL_BG,
        "color": ACCENT_CRITICAL,
        "borderColor": BORDER,
    },
}

BOARD_SCROLL = {
    "overflowX": "auto",
}

BOARD_COLUMN = {
    "minWidth": "16.5rem",
    "flex": "1 1 16.5rem",
}

BOARD_CARD_STACK = {
    "maxWidth": "28rem",
    "width": "100%",
}

BOARD_CARD = {
    **PANEL,
    "borderWidth": "1px",
    "borderStyle": "solid",
}

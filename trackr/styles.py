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
TRANSITION = "background-color 150ms ease, color 150ms ease, border-color 150ms ease"

LINK = {
    "color": ACCENT,
    "transition": TRANSITION,
    "_hover": {"color": ACCENT_HOVER},
}

PRIMARY_BUTTON = {
    "backgroundColor": ACCENT,
    "color": BG_SURFACE,
    "borderColor": ACCENT,
    "transition": TRANSITION,
    "_hover": {
        "backgroundColor": ACCENT_HOVER,
        "borderColor": ACCENT_HOVER,
        "color": BG_SURFACE,
    },
}

OUTLINE_BUTTON = {
    "color": ACCENT,
    "borderColor": ACCENT,
    "backgroundColor": BG_SURFACE,
    "transition": TRANSITION,
    "_hover": {
        "backgroundColor": ACCENT_TINT,
        "color": ACCENT_HOVER,
        "borderColor": ACCENT_HOVER,
    },
}

LIST_ROW_HOVER = {
    "transition": TRANSITION,
    "_hover": {"backgroundColor": BG_SECONDARY},
}

SECONDARY_BUTTON = {
    "color": TEXT_PRIMARY,
    "borderColor": BORDER,
    "backgroundColor": BG_SURFACE,
    "transition": TRANSITION,
    "_hover": {
        "backgroundColor": BG_SECONDARY,
        "color": TEXT_PRIMARY,
        "borderColor": BORDER,
    },
}

DESTRUCTIVE_BUTTON = {
    "backgroundColor": ACCENT_CRITICAL,
    "color": BG_SURFACE,
    "borderColor": ACCENT_CRITICAL,
    "transition": TRANSITION,
    "_hover": {
        "backgroundColor": ACCENT_CRITICAL,
        "color": BG_SURFACE,
        "opacity": "0.9",
    },
}

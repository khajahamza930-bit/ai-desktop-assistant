import re

# All colors live here. Change a color once and the whole app updates.
COLORS = {
    "BG": "#0d1013",
    "SIDEBAR": "#11151a",
    "SURFACE": "#151a1f",
    "SURFACE_HOVER": "#1b2127",
    "BORDER": "#232a31",
    "TEXT": "#e6ebee",
    "TEXT_SOFT": "#a9b3bb",
    "MUTED": "#707c86",
    "GREEN": "#3ddc97",
    "GREEN_HOVER": "#5be8ab",
    "GREEN_DARK": "#0f2a20",
    "GREEN_BORDER": "#17513a",
    "ON_GREEN": "#06140d",
    "CYAN": "#22c7d6",
}

STYLE_TEMPLATE = """
QWidget {
    color: @TEXT;
    font-family: "Segoe UI";
    font-size: 10pt;
}

QMainWindow, QWidget#Root, QWidget#Workspace {
    background-color: @BG;
}

QLabel {
    background-color: transparent;
}

/* ---------- Sidebar ---------- */

QFrame#Sidebar {
    background-color: @SIDEBAR;
    border-right: 1px solid @BORDER;
}

QLabel#Logo {
    background-color: @GREEN;
    color: @ON_GREEN;
    border-radius: 9px;
    font-size: 15pt;
    font-weight: 800;
}

QLabel#Brand {
    color: @TEXT;
    font-size: 14pt;
    font-weight: 700;
}

QLabel#BrandSubtitle {
    color: @MUTED;
    font-size: 8pt;
}

QLabel#SectionLabel {
    color: @MUTED;
    font-size: 8pt;
    font-weight: 600;
    padding-left: 4px;
}

QPushButton#NavButton {
    background-color: transparent;
    color: @TEXT_SOFT;
    text-align: left;
    padding: 10px 14px;
    border: none;
    border-radius: 8px;
}

QPushButton#NavButton:hover {
    background-color: @SURFACE_HOVER;
    color: @TEXT;
}

QPushButton#NavButton:checked {
    background-color: @SURFACE_HOVER;
    color: @GREEN;
    font-weight: 600;
}

QListWidget#HistoryList {
    background-color: transparent;
    border: none;
    outline: none;
    padding: 2px 0;
}

QListWidget#HistoryList::item {
    color: @TEXT_SOFT;
    padding: 8px 10px;
    border: none;
    border-radius: 6px;
    margin: 1px 0;
}

QListWidget#HistoryList::item:hover {
    background-color: @SURFACE_HOVER;
    color: @TEXT;
}

QListWidget#HistoryList::item:selected {
    background-color: @SURFACE_HOVER;
    color: @GREEN;
}

QFrame#StatusCard {
    background-color: @SURFACE;
    border: 1px solid @BORDER;
    border-radius: 8px;
}

QLabel#StatusDot {
    color: @GREEN;
    font-size: 8pt;
}

QLabel#StatusText {
    color: @TEXT_SOFT;
    font-size: 9pt;
}

/* ---------- Buttons ---------- */

QPushButton#PrimaryButton {
    background-color: @GREEN;
    color: @ON_GREEN;
    border: none;
    border-radius: 8px;
    padding: 10px 18px;
    font-weight: 700;
}

QPushButton#PrimaryButton:hover {
    background-color: @GREEN_HOVER;
}

QPushButton#PrimaryButton:disabled {
    background-color: @SURFACE_HOVER;
    color: @MUTED;
}

/* ---------- Top bar ---------- */

QFrame#TopBar {
    background-color: @BG;
    border-bottom: 1px solid @BORDER;
}

QLabel#PageTitle {
    color: @TEXT;
    font-size: 15pt;
    font-weight: 600;
}

QLabel#PageSubtitle {
    color: @MUTED;
    font-size: 9pt;
}

QLabel#StatusPill {
    background-color: @SURFACE;
    border: 1px solid @BORDER;
    border-radius: 12px;
    padding: 5px 12px;
    color: @TEXT_SOFT;
    font-size: 9pt;
}

/* ---------- Welcome screen ---------- */

QLabel#WelcomeTitle {
    color: @TEXT;
    font-size: 24pt;
    font-weight: 600;
}

QLabel#WelcomeText {
    color: @MUTED;
    font-size: 10.5pt;
}

QPushButton#SuggestionCard {
    background-color: @SURFACE;
    color: @TEXT_SOFT;
    border: 1px solid @BORDER;
    border-radius: 10px;
    padding: 14px 16px;
    text-align: left;
}

QPushButton#SuggestionCard:hover {
    background-color: @SURFACE_HOVER;
    border: 1px solid @CYAN;
    color: @TEXT;
}

/* ---------- Messages ---------- */

QWidget#MessagesArea {
    background-color: @BG;
}

QFrame#UserBubble {
    background-color: @GREEN_DARK;
    border: 1px solid @GREEN_BORDER;
    border-radius: 12px;
}

QFrame#AssistantBubble {
    background-color: @SURFACE;
    border: 1px solid @BORDER;
    border-radius: 12px;
}

QLabel#SenderLabel {
    color: @GREEN;
    font-size: 8pt;
    font-weight: 700;
}

QLabel#MessageText {
    color: @TEXT;
    font-size: 10.5pt;
}

/* ---------- Composer ---------- */

QFrame#Composer {
    background-color: @SURFACE;
    border: 1px solid @BORDER;
    border-radius: 12px;
}

QPushButton#MicButton {
    background-color: @SURFACE_HOVER;
    color: @TEXT_SOFT;
    border: 1px solid @BORDER;
    border-radius: 8px;
    padding: 10px 14px;
    font-weight: 600;
}

QPushButton#MicButton:hover {
    border: 1px solid @CYAN;
    color: @TEXT;
}

QPushButton#MicButton:disabled {
    background-color: @SURFACE_HOVER;
    color: @MUTED;
}

QLineEdit#MessageInput {
    background-color: transparent;
    border: none;
    color: @TEXT;
    padding: 10px 12px;
    font-size: 10.5pt;
}

QLabel#MutedText {
    color: @MUTED;
    font-size: 8.5pt;
}

/* ---------- Scrolling ---------- */

QScrollArea {
    background-color: @BG;
    border: none;
}

QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background: @BORDER;
    border-radius: 4px;
    min-height: 25px;
}

QScrollBar::handle:vertical:hover {
    background: @MUTED;
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {
    height: 0;
}
"""

# Replace every @NAME in the template with its color
APP_STYLE = re.sub(
    r"@([A-Z_]+)",
    lambda match: COLORS[match.group(1)],
    STYLE_TEMPLATE,
)
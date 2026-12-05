import re

# All colors live here. Change a color once and the whole app updates.
COLORS = {'BG': '#111318', 'SIDEBAR': '#171A21', 'SURFACE': '#1C2028', 'SURFACE_ALT': '#232833', 'SURFACE_HOVER': '#2A303B', 'BORDER': '#303744', 'BORDER_STRONG': '#414B5A', 'TEXT': '#E8EBF0', 'TEXT_SOFT': '#B8C0CC', 'MUTED': '#8993A2', 'GREEN': '#7CBAA2', 'GREEN_HOVER': '#91C9B0', 'GREEN_DARK': '#20352F', 'GREEN_BORDER': '#385B4E', 'ON_GREEN': '#101A16', 'CYAN': '#8AA9C8', 'CYAN_DARK': '#202D3B', 'AMBER': '#D6B17A', 'AMBER_DARK': '#382E20', 'RED': '#D78383', 'RED_DARK': '#382426', 'RED_BORDER': '#684047'}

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

QToolTip {
    background-color: @SURFACE_ALT;
    color: @TEXT;
    border: 1px solid @BORDER_STRONG;
    border-radius: 6px;
    padding: 5px 8px;
    font-size: 9pt;
}

/* ---------- Sidebar ---------- */

QFrame#Sidebar {
    background-color: @SIDEBAR;
    border-right: 1px solid @BORDER;
}

QLabel#Logo {
    background-color: @GREEN;
    color: @ON_GREEN;
    border-radius: 10px;
    font-size: 15pt;
    font-weight: 800;
}

QLabel#Brand {
    color: @TEXT;
    font-size: 14pt;
    font-weight: 700;
    letter-spacing: 0.5px;
}

QLabel#BrandSubtitle {
    color: @MUTED;
    font-size: 8.5pt;
}

QLabel#SectionLabel {
    color: @MUTED;
    font-size: 8pt;
    font-weight: 700;
    letter-spacing: 0.8px;
    padding-left: 4px;
}

QPushButton#NavButton {
    background-color: transparent;
    color: @TEXT_SOFT;
    text-align: left;
    padding: 11px 15px;
    border: 1px solid transparent;
    border-radius: 9px;
    font-size: 13px;
    font-weight: 500;
}

QPushButton#NavButton:hover {
    background-color: @SURFACE_HOVER;
    color: @TEXT;
    border: 1px solid @BORDER;
}

QPushButton#NavButton:checked {
    background-color: @SURFACE_ALT;
    border: 1px solid @GREEN_BORDER;
    color: @GREEN;
    font-weight: 600;
}

QLineEdit#HistorySearch {
    background-color: @SURFACE;
    color: @TEXT;
    border: 1px solid @BORDER;
    border-radius: 9px;
    padding: 9px 11px;
    font-size: 9pt;
    selection-background-color: @GREEN_DARK;
}

QLineEdit#HistorySearch:focus {
    border: 1px solid @CYAN;
}

QListWidget#HistoryList {
    background-color: transparent;
    border: none;
    outline: none;
    padding: 2px 0;
}

QListWidget#HistoryList::item {
    color: @TEXT_SOFT;
    padding: 10px 11px;
    border: 1px solid transparent;
    border-radius: 8px;
    margin: 3px 0;
}

QListWidget#HistoryList::item:hover {
    background-color: @SURFACE_HOVER;
    color: @TEXT;
}

QListWidget#HistoryList::item:selected {
    background-color: @GREEN_DARK;
    border: 1px solid @GREEN_BORDER;
    color: @GREEN;
    font-weight: 600;
}

QFrame#StatusCard {
    background-color: @SURFACE;
    border: 1px solid @BORDER;
    border-radius: 10px;
}

QLabel#StatusDot {
    color: @GREEN;
    font-size: 9pt;
}

QLabel#StatusDot[status="busy"] {
    color: @AMBER;
}

QLabel#StatusDot[status="listening"] {
    color: @CYAN;
}

QLabel#StatusDot[status="error"] {
    color: @RED;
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
    border-radius: 10px;
    min-width: 88px;
    min-height: 42px;
    padding: 10px 20px;
    font-weight: 700;
}

QPushButton#PrimaryButton:hover {
    background-color: @GREEN_HOVER;
}

QPushButton#PrimaryButton:disabled {
    background-color: @SURFACE_HOVER;
    color: @MUTED;
}

QPushButton#SecondaryButton {
    background-color: @SURFACE_ALT;
    color: @TEXT_SOFT;
    border: 1px solid @BORDER_STRONG;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 600;
}

QPushButton#SecondaryButton:hover {
    background-color: @SURFACE_HOVER;
    border-color: @CYAN;
    color: @TEXT;
}

QPushButton#DangerButton {
    background-color: @RED_DARK;
    color: @RED;
    border: 1px solid @RED_BORDER;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 600;
}

QPushButton#DangerButton:hover {
    background-color: @RED;
    color: @ON_GREEN;
}

QPushButton#IconButton {
    background-color: @SURFACE;
    color: @TEXT_SOFT;
    border: 1px solid @BORDER;
    border-radius: 8px;
    padding: 6px 10px;
    font-weight: 600;
}

QPushButton#IconButton:hover {
    background-color: @SURFACE_HOVER;
    border-color: @BORDER_STRONG;
    color: @TEXT;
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
    border-radius: 11px;
    padding: 5px 10px;
    color: @TEXT_SOFT;
    font-size: 8.5pt;
    font-weight: 600;
}

QLabel#StatusPill[status="ready"] {
    background-color: @GREEN_DARK;
    border-color: @GREEN_BORDER;
    color: @GREEN;
}

QLabel#StatusPill[status="busy"] {
    background-color: @AMBER_DARK;
    border-color: @AMBER;
    color: @AMBER;
}

QLabel#StatusPill[status="listening"] {
    background-color: @CYAN_DARK;
    border-color: @CYAN;
    color: @CYAN;
}

QLabel#StatusPill[status="error"] {
    background-color: @RED_DARK;
    border-color: @RED_BORDER;
    color: @RED;
}

/* ---------- Welcome screen ---------- */

QLabel#WelcomeEmblem {
    background-color: @GREEN_DARK;
    color: @GREEN;
    border: 1px solid @GREEN_BORDER;
    border-radius: 28px;
    font-size: 22pt;
    font-weight: 800;
}

QLabel#WelcomeTitle {
    color: @TEXT;
    font-size: 23pt;
    font-weight: 700;
}

QLabel#WelcomeText {
    color: @MUTED;
    font-size: 10.5pt;
}

QPushButton#SuggestionCard {
    background-color: @SURFACE;
    color: @TEXT_SOFT;
    border: 1px solid @BORDER;
    border-radius: 12px;
    padding: 14px 16px;
    text-align: left;
}

QPushButton#SuggestionCard:hover {
    background-color: @SURFACE_HOVER;
    border: 1px solid @CYAN;
    color: @TEXT;
}

QLabel#SuggestionTag {
    color: @CYAN;
    font-size: 8pt;
    font-weight: 700;
    letter-spacing: 0.6px;
}

QLabel#SuggestionTitle {
    color: @TEXT;
    font-size: 10.5pt;
    font-weight: 600;
}

QLabel#SuggestionDesc {
    color: @MUTED;
    font-size: 9pt;
}

/* ---------- Messages ---------- */

QWidget#MessagesArea {
    background-color: @BG;
}

QFrame#UserBubble {
    background-color: @GREEN_DARK;
    border: 1px solid @GREEN_BORDER;
    border-radius: 14px;
}

QFrame#AssistantBubble {
    background-color: @SURFACE;
    border: 1px solid @BORDER;
    border-radius: 14px;
}

QLabel#AvatarBadgeUser {
    background-color: @GREEN;
    color: @ON_GREEN;
    border-radius: 14px;
    font-size: 9pt;
    font-weight: 800;
}

QLabel#AvatarBadgeAssistant {
    background-color: @SURFACE_ALT;
    color: @CYAN;
    border: 1px solid @BORDER_STRONG;
    border-radius: 14px;
    font-size: 9pt;
    font-weight: 800;
}

QLabel#SenderLabel {
    color: @CYAN;
    font-size: 8.5pt;
    font-weight: 700;
}

QLabel#SenderLabelUser {
    color: @GREEN;
    font-size: 8.5pt;
    font-weight: 700;
}

QLabel#MessageTime {
    color: @MUTED;
    font-size: 8pt;
}

QLabel#MessageText {
    color: @TEXT;
    font-size: 10.5pt;
}

QPushButton#CopyButton {
    background-color: transparent;
    color: @MUTED;
    border: 1px solid transparent;
    border-radius: 5px;
    padding: 2px 8px;
    font-size: 8pt;
    font-weight: 600;
}

QPushButton#CopyButton:hover {
    background-color: @SURFACE_HOVER;
    border-color: @BORDER_STRONG;
    color: @TEXT;
}

/* ---------- Quick actions ---------- */

QFrame#QuickActionsPanel {
    background-color: @SIDEBAR;
    border: 1px solid @BORDER;
    border-radius: 14px;
}

QLabel#QuickActionsHeading {
    color: @TEXT;
    font-size: 8.5pt;
    font-weight: 700;
    letter-spacing: 1px;
}

QLabel#QuickActionsLabel {
    color: @TEXT_SOFT;
    font-size: 8pt;
    font-weight: 700;
    letter-spacing: 0.5px;
}

QPushButton#QuickToggleButton {
    background-color: transparent;
    color: @TEXT_SOFT;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 3px 8px;
    font-size: 8.5pt;
    font-weight: 600;
}

QPushButton#QuickToggleButton:hover {
    background-color: @SURFACE_HOVER;
    color: @TEXT;
}

QPushButton#QuickActionButton {
    background-color: @SURFACE_ALT;
    color: @TEXT;
    border: 1px solid @BORDER_STRONG;
    border-radius: 9px;
    padding: 7px 13px;
    font-size: 9pt;
    font-weight: 600;
    min-height: 30px;
}

QPushButton#QuickActionButton:hover {
    background-color: @GREEN_DARK;
    color: @GREEN;
    border: 1px solid @GREEN_BORDER;
}

QPushButton#QuickManageButton {
    background-color: @GREEN_DARK;
    color: @GREEN;
    border: 1px solid @GREEN_BORDER;
    border-radius: 8px;
    padding: 6px 13px;
    font-size: 8.5pt;
    font-weight: 600;
    min-height: 28px;
}

QPushButton#QuickManageButton:hover {
    background-color: @GREEN_BORDER;
    color: @TEXT;
}

/* ---------- Composer ---------- */

QFrame#Composer {
    background-color: @SURFACE;
    border: 1px solid @BORDER_STRONG;
    border-radius: 16px;
}

QFrame#Composer[focused="true"] {
    background-color: @SURFACE_ALT;
    border: 1px solid @GREEN_BORDER;
}

QPushButton#MicButton {
    background-color: @SURFACE_ALT;
    color: @TEXT_SOFT;
    border: 1px solid @BORDER_STRONG;
    border-radius: 10px;
    min-width: 64px;
    min-height: 42px;
    padding: 9px 15px;
    font-weight: 600;
}

QPushButton#MicButton:hover {
    border: 1px solid @CYAN;
    color: @TEXT;
}

QPushButton#MicButton[recording="true"] {
    background-color: @RED_DARK;
    border: 1px solid @RED;
    color: @RED;
}

QPushButton#MicButton:disabled {
    background-color: @SURFACE_HOVER;
    color: @MUTED;
    border-color: @BORDER;
}

QPlainTextEdit#MessageInput {
    background-color: transparent;
    border: none;
    color: @TEXT;
    padding: 8px 10px;
    font-size: 10.5pt;
    selection-background-color: @GREEN_BORDER;
}

QLabel#MutedText {
    color: @MUTED;
    font-size: 8.5pt;
}

/* ---------- Info cards (Tasks / Settings) ---------- */

QFrame#InfoCard {
    background-color: @SURFACE;
    border: 1px solid @BORDER;
    border-radius: 14px;
}

QLabel#InfoCardTitle {
    color: @TEXT;
    font-size: 12pt;
    font-weight: 700;
}

QLabel#InfoCardSubtitle {
    color: @TEXT_SOFT;
    font-size: 9.5pt;
}

/* ---------- Menus & Dialogs ---------- */

QMenu {
    background-color: @SURFACE_ALT;
    color: @TEXT;
    border: 1px solid @BORDER_STRONG;
    border-radius: 8px;
    padding: 4px;
}

QMenu::item {
    padding: 7px 18px;
    border-radius: 5px;
}

QMenu::item:selected {
    background-color: @SURFACE_HOVER;
    color: @GREEN;
}

QDialog, QMessageBox {
    background-color: @SIDEBAR;
    color: @TEXT;
}

QDialog QLabel, QMessageBox QLabel {
    color: @TEXT_SOFT;
}

QLabel#DialogHeading {
    color: @TEXT;
    font-size: 16pt;
    font-weight: 700;
}

QLabel#DialogDescription {
    color: @MUTED;
    font-size: 9.5pt;
}

QDialog QLineEdit,
QDialog QComboBox,
QDialog QPlainTextEdit,
QDialog QListWidget {
    background-color: @SURFACE;
    color: @TEXT;
    border: 1px solid @BORDER_STRONG;
    border-radius: 8px;
    padding: 8px;
    selection-background-color: @GREEN_BORDER;
}

QDialog QLineEdit:focus,
QDialog QComboBox:focus,
QDialog QPlainTextEdit:focus {
    border: 1px solid @CYAN;
}

QComboBox QAbstractItemView {
    background-color: @SURFACE;
    color: @TEXT;
    border: 1px solid @BORDER_STRONG;
    selection-background-color: @GREEN_DARK;
    selection-color: @GREEN;
}

QDialog QListWidget::item {
    padding: 10px 12px;
    border-radius: 6px;
}

QDialog QListWidget::item:hover {
    background-color: @SURFACE_HOVER;
}

QDialog QListWidget::item:selected {
    background-color: @GREEN_DARK;
    color: @GREEN;
}

QDialog QPushButton, QMessageBox QPushButton {
    background-color: @SURFACE_ALT;
    color: @TEXT;
    border: 1px solid @BORDER_STRONG;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 600;
}

QDialog QPushButton:hover, QMessageBox QPushButton:hover {
    border-color: @CYAN;
}

/* ---------- Scrolling ---------- */

QScrollArea {
    background-color: @BG;
    border: none;
}

QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 2px 0;
}

QScrollBar::handle:vertical {
    background: @BORDER_STRONG;
    border-radius: 4px;
    min-height: 28px;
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

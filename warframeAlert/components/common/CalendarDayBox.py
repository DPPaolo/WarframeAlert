# coding=utf-8
from typing import List

from PyQt6 import QtWidgets, QtGui, QtCore

from warframeAlert.constants.warframeTypes import CalendarSeasonDayEvent
from warframeAlert.utils.commonUtils import get_last_item_with_backslash
from warframeAlert.utils.gameTranslationUtils import get_1999_day_event_type, get_1999_day_todo, \
    get_1999_day_upgrade, get_1999_day_birthday


def get_event_text(event: CalendarSeasonDayEvent, reward_names: dict[str, str]) -> str:
    parts = []
    if ('challenge' in event):
        parts.append(get_1999_day_todo(event['challenge']))
    if ('upgrade' in event):
        parts.append(get_1999_day_upgrade(event['upgrade']))
    if ('reward' in event):
        parts.append(reward_names.get(event['reward'], get_last_item_with_backslash(event['reward'])))
    if ('dialogueName' in event):
        parts.append(get_last_item_with_backslash(event['dialogueName']))
    if ('dialogueConvo' in event):
        parts.append(get_1999_day_birthday(event['dialogueConvo']))
    return " - ".join(parts).replace("\n", " ")


class CalendarDayBox():

    def __init__(self, day: int) -> None:
        self.day = day

        font = QtGui.QFont()
        font.setBold(True)

        self.DayLabel = QtWidgets.QLabel(str(day))
        self.DayLabel.setMinimumWidth(30)
        self.EventName = QtWidgets.QLabel("")
        self.EventName.setFont(font)
        self.EventName.setMinimumWidth(110)

        self.EventLabels: List[QtWidgets.QLabel] = []
        self.DayEventBox = QtWidgets.QVBoxLayout()

        self.DayFrame = QtWidgets.QFrame()
        self.DayFrame.setObjectName("calendarDay")
        self.DayFrame.setStyleSheet("QFrame#calendarDay { border: 1px solid #6b6b6b; border-radius: 6px; }")
        self.DayBox = QtWidgets.QHBoxLayout(self.DayFrame)
        self.DayBox.setContentsMargins(8, 6, 8, 6)

        self.DayBox.addWidget(self.DayLabel)
        self.DayBox.addWidget(self.EventName)
        self.DayBox.addLayout(self.DayEventBox, 1)

    def set_events(self, events: List[CalendarSeasonDayEvent], reward_names: dict[str, str]) -> None:
        types = []
        for event in events:
            event_type = event.get('type', "")
            if (event_type != "" and event_type not in types):
                types.append(event_type)
        self.EventName.setText(", ".join(get_1999_day_event_type(event_type) for event_type in types))
        for event in events:
            label = QtWidgets.QLabel(get_event_text(event, reward_names))
            label.setWordWrap(True)
            label.setTextFormat(QtCore.Qt.TextFormat.PlainText)
            self.DayEventBox.addWidget(label)
            self.EventLabels.append(label)

    def remove(self) -> None:
        self.DayFrame.hide()
        self.DayFrame.setParent(None)

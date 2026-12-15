# coding=utf-8
import json

from PyQt6 import QtWidgets, QtCore

from warframeAlert.components.common.HubEvent import create_hub_event, HubEvent
from warframeAlert.constants.warframeTypes import HubEvents
from warframeAlert.services.translationService import translate
from warframeAlert.utils.commonUtils import print_traceback
from warframeAlert.utils.logUtils import LogHandler


class HubWidget:
    hubWidget = None

    def __init__(self) -> None:
        self.data = {'HubEvents': []}

        self.hubWidget = QtWidgets.QWidget()

        self.gridHub = QtWidgets.QGridLayout(self.hubWidget)

        self.NoHubLab = QtWidgets.QLabel(translate("hubWidget", "no_hub_event"))

        self.gridHub.addWidget(self.NoHubLab, 0, 0)

        self.NoHubLab.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.gridHub.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)

        self.hubWidget.setLayout(self.gridHub)

    def get_widget(self) -> QtWidgets.QWidget:
        return self.hubWidget

    def parse_hub_event(self, json_data: HubEvents) -> None:
        known = {hub_event.key: hub_event for hub_event in self.data['HubEvents']}
        hub_events = []
        seen = set()
        for hub in json_data or []:
            try:
                key = json.dumps(hub, sort_keys=True)
                if (key in seen):
                    continue
                hub_event = known.get(key)
                if (hub_event is None):
                    hub_event = create_hub_event(hub)
                    hub_event.key = key
                    hub_event.enable_border()
                    hub_event.HubEnd.TimeOut.connect(self.remove_expired_hub_events)
                if (hub_event.is_expired()):
                    continue
                seen.add(key)
                hub_events.append(hub_event)
            except Exception as er:
                LogHandler.err(translate("hubEvent", "hubEventError") + ": " + repr(er))
                print_traceback(translate("hubEvent", "hubEventError") + ": " + repr(er))

        self.show_hub_events(hub_events)

    def show_hub_events(self, hub_events: list[HubEvent]) -> None:
        for hub_event in self.data['HubEvents']:
            self.gridHub.removeWidget(hub_event.HubFrame)
            if (hub_event not in hub_events):
                hub_event.remove()
        hub_events = sorted(hub_events, key=lambda item: int(item.HubEnd.get_time()))
        self.data['HubEvents'] = hub_events
        for i in range(0, len(hub_events)):
            self.gridHub.addWidget(hub_events[i].HubFrame, i + 1, 0)
        self.NoHubLab.setVisible(len(hub_events) == 0)

    def remove_expired_hub_events(self) -> None:
        self.show_hub_events([hub_event for hub_event in self.data['HubEvents'] if not hub_event.is_expired()])

    def reset_hub_event(self) -> None:
        self.show_hub_events([])

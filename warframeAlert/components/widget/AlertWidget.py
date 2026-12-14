# coding=utf-8
from PyQt6 import QtWidgets, QtCore

from warframeAlert.components.common.Alert import Alert
from warframeAlert.components.common.SpecialAlert import create_alert
from warframeAlert.constants.warframeTypes import Alerts, AlertData
from warframeAlert.services.notificationService import NotificationService
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils
from warframeAlert.utils.commonUtils import bool_to_yes_no, print_traceback, get_last_item_with_backslash
from warframeAlert.utils.fileUtils import check_assets_file
from warframeAlert.utils.gameTranslationUtils import get_item_name
from warframeAlert.utils.logUtils import LogHandler


class AlertWidget():
    AlertsWidget = None

    def __init__(self) -> None:

        self.alerts = {'Alerts': []}

        self.AlertsWidget = QtWidgets.QWidget()

        self.NoAlert = QtWidgets.QLabel(translate("alertWidget", "noAlert"))
        self.NoAlert.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)

        self.alertGrid = QtWidgets.QGridLayout(self.AlertsWidget)
        self.alertGrid.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        self.alertGrid.addWidget(self.NoAlert, 0, 0)
        self.AlertsWidget.setLayout(self.alertGrid)

    def get_widget(self) -> QtWidgets.QWidget:
        return self.AlertsWidget

    def get_length(self) -> int:
        return len(self.alerts['Alerts'])

    def parse_alert_data(self, data: Alerts) -> None:
        parsed = []
        new_alerts = []
        for alert in data:
            try:
                alert_id = alert['_id']['$oid']
                init = alert['Activation']['$date']['$numberLong']
                end = alert['Expiry']['$date']['$numberLong']
                if (int(end[:10]) - int(timeUtils.get_local_time()) <= 0):
                    continue

                old_alert = next((a for a in self.alerts['Alerts'] if a.get_alert_id() == alert_id), None)
                if (old_alert is not None):
                    if (not old_alert.is_hidden()):
                        parsed.append(old_alert)
                    continue

                temp = self.create_alert_box(alert, alert_id, init, end)
                if (temp is not None and not temp.is_hidden()):
                    parsed.append(temp)
                    new_alerts.append(temp)
            except Exception as er:
                LogHandler.err(translate("eventsWidget", "alertError") + ": " + repr(er))
                print_traceback(translate("eventsWidget", "alertError") + ": " + repr(er))

        self.show_alerts(parsed)
        self.notify_alerts(new_alerts)

    def create_alert_box(self, alert: AlertData, alert_id: str, init: str, end: str) -> Alert | None:
        temp = create_alert(alert['MissionInfo'], alert_id, alert.get('Tag', ""))
        if (temp is None):
            return None
        temp.set_alert_time_name(translate("alertWidget", "end") + ": ")
        temp.set_alert_time(end, init)

        if ('ForceUnlock' in alert):
            temp.set_alert_unlock(bool_to_yes_no(alert['ForceUnlock']))

        reward = alert['MissionInfo']['missionReward']
        icon = alert.get('Icon') or alert['MissionInfo'].get('icon')
        if (icon and check_assets_file(get_last_item_with_backslash(icon))):
            temp.set_alert_image("", icon)
        elif (reward and reward.get('items')):
            url_item = str(reward['items'][0])
            temp.set_alert_image(url_item, get_item_name(url_item))
        elif (reward and reward.get('countedItems')):
            url_item = reward['countedItems'][0]['ItemType']
            temp.set_alert_image(url_item, get_item_name(url_item))
        else:
            temp.set_default_alert_image()

        temp.create_frame()
        temp.AlertTime.TimeOut.connect(self.remove_finished)
        temp.AlertHide.clicked.connect(self.remove_finished)
        return temp

    def show_alerts(self, alerts: list) -> None:
        for old_alert in self.alerts['Alerts']:
            self.alertGrid.removeWidget(old_alert.AlertFrame)
            if (old_alert not in alerts):
                old_alert.remove()
        for i in range(0, len(alerts)):
            self.alertGrid.addWidget(alerts[i].AlertFrame, i + 1, 0)
        self.alerts['Alerts'] = alerts
        self.NoAlert.setHidden(len(alerts) > 0)

    def notify_alerts(self, new_alerts: list) -> None:
        for alert in new_alerts:
            NotificationService.send_notification(alert.get_title(), alert.to_string(), alert.get_image())

    def remove_finished(self) -> None:
        self.show_alerts([a for a in self.alerts['Alerts'] if not a.is_expired() and not a.is_hidden()])

    def reset_alerts(self) -> None:
        self.show_alerts([])

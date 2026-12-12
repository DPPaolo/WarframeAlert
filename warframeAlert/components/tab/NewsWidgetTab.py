# coding=utf-8
from PyQt6 import QtWidgets, QtCore, QtGui

from warframeAlert.components.common.CommonImageButton import CommonImageButton
from warframeAlert.components.common.GlobalUpgrade import GlobalUpgrade
from warframeAlert.constants.warframeTypes import GlobalUpgrades, Events
from warframeAlert.services.notificationService import NotificationService
from warframeAlert.services.optionHandlerService import OptionsHandler
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils, commonUtils
from warframeAlert.utils.commonUtils import remove_widget, bool_to_yes_no, get_last_item_with_backslash
from warframeAlert.utils.fileUtils import get_separator, get_cur_dir
from warframeAlert.utils.gameTranslationUtils import get_node, get_upgrade_type, get_item_name_en
from warframeAlert.utils.logUtils import LogHandler
from warframeAlert.utils.stringUtils import divide_message
from warframeAlert.utils.warframeUtils import get_operation_type


def get_localized_text(entries: list, field: str, language: str) -> str:
    texts = {entry['LanguageCode']: entry[field] for entry in entries if entry.get(field)}
    for code in (language, "it", "en"):
        if (code in texts):
            return texts[code]
    return ""


def clean_image_url(url: str) -> str:
    return url.replace(" ", "").split("?")[0]


def get_news_tooltip(news: dict) -> str:
    def get_date(key: str) -> str:
        try:
            return timeUtils.get_time(news[key]['$date']['$numberLong'])
        except KeyError:
            return "???"

    lines = [translate("newsWidgetTab", "newsInit") + " " + get_date('Date')]
    if ('EventStartDate' in news):
        lines.append(translate("newsWidgetTab", "eventInit") + " " + get_date('EventStartDate'))
    if ('EventEndDate' in news):
        lines.append(translate("newsWidgetTab", "eventEnd") + " " + get_date('EventEndDate'))
    if ('EventLiveUrl' in news):
        lines.append(translate("newsWidgetTab", "newsSite") + ": " + news['EventLiveUrl'])
    lines.append(translate("newsWidgetTab", "priority") + ": " + bool_to_yes_no(news.get('Priority', False)))
    lines.append(translate("newsWidgetTab", "onlyMobile") + ": " + bool_to_yes_no(news.get('MobileOnly', False)))
    return "\n".join(lines)


def get_news_type(message: str, url: str) -> int:
    url = url.lower().replace("\n", "")
    if (url == ""):  # No URL available
        return 2
    elif ("www.youtube.com" in url):  # YouTube
        return 2
    elif ("prime" in url and "access" in url):  # Prime Access
        return 1
    elif ("tennocon" in url):  # Tennocon
        return 1
    elif ("contest" in url or "contest" in message):  # Contest
        return 2
    elif ("forums.warframe.com" in url):  # Hotfix and in Game Events
        return 1
    elif ("update" in url):
        return 1
    else:
        return 2


class NewsWidgetTab():
    def __init__(self) -> None:
        self.NewsWidgetTab = QtWidgets.QWidget()
        self.alerts = {'Events': {}, 'GlobalUpgrades': []}
        self.alerts['Events']['News'] = []
        self.alerts['Events']['Contest'] = []
        self.DEFAULT_IMAGE_PATH = "assets" + get_separator() + "image" + get_separator() + "default_news_image.jpg"

        self.NewsWidget = QtWidgets.QWidget()
        self.ContestWidget = QtWidgets.QWidget()

        self.NewsTabber = QtWidgets.QTabWidget()

        self.grid = QtWidgets.QGridLayout(self.NewsWidget)
        self.gridC = QtWidgets.QGridLayout(self.ContestWidget)

        self.NewsScrollBar = QtWidgets.QScrollArea()
        self.NewsScrollBarC = QtWidgets.QScrollArea()

        self.NewsScrollBar.setWidgetResizable(True)
        self.NewsScrollBarC.setWidgetResizable(True)

        self.NewsScrollBar.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.NewsScrollBarC.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.NewsScrollBar.setBackgroundRole(QtGui.QPalette.ColorRole.NoRole)
        self.NewsScrollBarC.setBackgroundRole(QtGui.QPalette.ColorRole.NoRole)

        self.NewsWidget.setLayout(self.grid)
        self.ContestWidget.setLayout(self.gridC)

        self.NewsScrollBar.setWidget(self.NewsWidget)
        self.NewsScrollBarC.setWidget(self.ContestWidget)

        self.NewsTabber.insertTab(0, self.NewsScrollBar, translate("newsWidgetTab", "newsLabel"))
        self.NewsTabber.insertTab(1, self.NewsScrollBarC, translate("newsWidgetTab", "communityLabel"))

        self.NewsLabel = QtWidgets.QLabel("")

        self.NoNewsLabel = QtWidgets.QLabel(translate("newsWidgetTab", "noNews"))
        self.NoNewsOtherLabel = QtWidgets.QLabel(translate("newsWidgetTab", "noContest"))

        self.NoNewsLabel.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        self.NoNewsOtherLabel.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)

        self.grid.addWidget(self.NoNewsLabel, 0, 0)
        self.gridC.addWidget(self.NoNewsOtherLabel, 0, 0)

        self.upgradeGrid = QtWidgets.QGridLayout()

        self.gridNews = QtWidgets.QGridLayout(self.NewsWidgetTab)
        self.gridNews.addLayout(self.upgradeGrid, 0, 0, 1, 3)
        self.gridNews.addWidget(self.NewsLabel, 1, 0, 1, 3)
        self.gridNews.addWidget(self.NewsTabber, 2, 0, 1, 3)
        self.gridNews.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)

        self.NewsWidgetTab.setLayout(self.gridNews)

    def get_widget(self) -> QtWidgets.QWidget:
        return self.NewsWidgetTab

    def update_news(self, data: Events) -> None:
        try:
            self.parse_news(data)
        except Exception as er:
            LogHandler.err(translate("newsWidgetTab", "newsError") + ": " + str(er))
            commonUtils.print_traceback(translate("newsWidgetTab", "newsError") + ": " + str(er))
            self.reset_news()

    def parse_news(self, data: Events) -> None:
        current_ids = {news['_id']['$oid'] for news in data if '_id' in news}
        self.remove_old_news(current_ids)

        n_news = len(self.alerts['Events']['News'])
        n_contest = len(self.alerts['Events']['Contest'])
        for news in data:
            try:
                self.parse_single_news(news)
            except Exception as er:
                LogHandler.err(translate("newsWidgetTab", "newsError") + ": " + str(er))
                commonUtils.print_traceback(translate("newsWidgetTab", "newsError") + ": " + str(er))

        self.add_news(n_news, n_contest)
        self.reset_news()

    def parse_single_news(self, news: dict) -> None:
        news_id = news['_id']['$oid']
        for old_news in self.alerts['Events']['News'] + self.alerts['Events']['Contest']:
            if (old_news.get_news_id() == news_id):
                old_news.update_image_news_button()
                return

        language = OptionsHandler.get_option("Language", str)
        message = get_localized_text(news['Messages'], 'Message', language)
        if (not message):
            return
        if (message.startswith("/Lotus/")):
            message = get_item_name_en(message)

        forum_url = news.get('Prop', "")
        if (forum_url == "" and 'Links' in news):
            forum_url = get_localized_text(news['Links'], 'Link', language)
            if (not forum_url):
                return

        news_type = 2 if news.get('Community') else get_news_type(message, forum_url)

        if ('ImageUrl' in news):
            url = clean_image_url(news['ImageUrl'])
        elif ('Icon' in news):
            url = clean_image_url(news['Icon'])
        else:
            url = get_cur_dir() + get_separator() + self.DEFAULT_IMAGE_PATH

        temp = CommonImageButton(news_id)
        temp.set_text_news_button(divide_message(message))
        temp.set_news_url(forum_url)
        temp.set_tooltip(get_news_tooltip(news))
        temp.set_image_news(get_last_item_with_backslash(url), url)

        self.alerts['Events']['News' if news_type == 1 else 'Contest'].append(temp)

    def remove_old_news(self, current_ids: set) -> None:
        for key, grid in (('News', self.grid), ('Contest', self.gridC)):
            old_news = self.alerts['Events'][key]
            removed = [news for news in old_news if news.get_news_id() not in current_ids]
            if (not removed):
                continue
            for news in old_news:
                grid.removeItem(news.NewsBox)
                news.NewsBox.setParent(None)
            for news in removed:
                remove_widget(news.NewsBox)
                old_news.remove(news)
            for i in range(0, len(old_news)):
                grid.addLayout(old_news[i].NewsBox, 1 + int(i / 2), i % 2)

    def update_news_info(self, build_label: str, game_time: int) -> None:
        translated_time = timeUtils.get_time(str(game_time * 1000))
        console = "PC"

        news_text = translate("newsWidgetTab", "version") + " " + console + "\t"
        news_text += translate("newsWidgetTab", "build") + ": " + build_label + "\t"
        news_text += translate("newsWidgetTab", "time") + ": " + translated_time
        self.NewsLabel.setText(news_text)

    def add_news(self, n_news: int, n_contest: int) -> None:
        for i in range(n_news, len(self.alerts['Events']['News'])):
            self.grid.addLayout(self.alerts['Events']['News'][i].NewsBox, 1 + int(n_news / 2), n_news % 2)
            self.alerts['Events']['News'][i].show()
            NotificationService.send_notification(
                translate("newsWidgetTab", "newNews!"),
                self.alerts['Events']['News'][i].get_title(),
                None)
            n_news += 1
        for i in range(n_contest, len(self.alerts['Events']['Contest'])):
            self.gridC.addLayout(self.alerts['Events']['Contest'][i].NewsBox, 1 + int(n_contest / 2), n_contest % 2)
            self.alerts['Events']['Contest'][i].show()
            NotificationService.send_notification(
                translate("newsWidgetTab", "newNews!"),
                self.alerts['Events']['Contest'][i].get_title(),
                None)
            n_contest += 1

    def update_global_upgrades(self, data: GlobalUpgrades) -> None:
        try:
            self.parse_global_upgrade(data)
        except Exception as er:
            LogHandler.err(translate("newsWidgetTab", "globalUpgradeError") + ": " + str(er))
            commonUtils.print_traceback(translate("newsWidgetTab", "globalUpgradeError") + ": " + str(er))
            self.reset_global_upgrades()

    def parse_global_upgrade(self, data: GlobalUpgrades) -> None:
        self.reset_global_upgrades()
        if (data):
            n_upgrade = len(self.alerts['GlobalUpgrades'])
            for upgrade in data:
                init = timeUtils.get_time(upgrade['Activation']['$date']['$numberLong'])
                end = upgrade['ExpiryDate']['$date']['$numberLong']
                upgrade_id = upgrade['_id']['$oid']

                remaining_time = int(end[:10]) - int(timeUtils.get_local_time())
                if (remaining_time > 0):
                    found = 0

                    for upgrades in self.alerts['GlobalUpgrades']:
                        if (upgrades.get_id() == upgrade_id):
                            found = 1

                    if (found == 0):
                        upgrade_type = upgrade['UpgradeType']
                        operation = get_operation_type(upgrade['OperationType'])
                        value = upgrade['Value']
                        if ('LocalizeTag' in upgrade):
                            tag = get_last_item_with_backslash(upgrade['LocalizeTag'])
                        else:
                            tag = ""
                        if ('LocalizeDescTag' in upgrade):
                            desc = get_last_item_with_backslash(upgrade['LocalizeDescTag'])
                        else:
                            desc = ""
                        if ('Nodes' in upgrade):
                            node = []
                            for nodes in upgrade['Nodes']:
                                node.append(get_node(nodes))
                        else:
                            node = []
                        if ('ValidType' in upgrade):
                            valid_type = get_upgrade_type(upgrade['ValidType'])
                        else:
                            valid_type = ""
                        temp = GlobalUpgrade(upgrade_id)
                        temp.set_upgrade_data(init, end, upgrade_type, operation, value, node)
                        temp.set_other_data(tag, desc, valid_type)

                        self.alerts['GlobalUpgrades'].append(temp)
                        del temp

            self.add_global_upgrades(n_upgrade)

    def add_global_upgrades(self, n_upgrade: int) -> None:
        for i in range(n_upgrade, len(self.alerts['GlobalUpgrades'])):
            upgrade = self.alerts['GlobalUpgrades'][i]
            self.upgradeGrid.addLayout(upgrade.UpgradeBox, int(i / 3), i % 3)
            NotificationService.send_notification(
                translate("newsWidgetTab", "newBooster!"),
                upgrade.to_string(),
                upgrade.get_image())

    def reset_news(self) -> None:
        self.NoNewsLabel.hide()
        self.NoNewsOtherLabel.hide()
        len_n = len(self.alerts['Events']['News'])
        len_no = len(self.alerts['Events']['Contest'])
        if (len_n == 0):
            self.NoNewsLabel.show()
        if (len_no == 0):
            self.NoNewsOtherLabel.show()

    def reset_global_upgrades(self) -> None:
        upgrades = self.alerts['GlobalUpgrades']
        expired = [upgrade for upgrade in upgrades if upgrade.is_expired()]
        if (not expired):
            return
        for upgrade in upgrades:
            self.upgradeGrid.removeItem(upgrade.UpgradeBox)
            upgrade.UpgradeBox.setParent(None)
        for upgrade in expired:
            upgrade.hide()
            remove_widget(upgrade.UpgradeBox)
            upgrades.remove(upgrade)
        for i in range(0, len(upgrades)):
            self.upgradeGrid.addLayout(upgrades[i].UpgradeBox, int(i / 3), i % 3)

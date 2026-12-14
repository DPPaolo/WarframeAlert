# coding=utf-8
from PyQt6 import QtCore, QtWidgets

from warframeAlert.components.common.EmptySpace import EmptySpace
from warframeAlert.components.common.SimarisTarget import SimarisTarget
from warframeAlert.components.common.DailyDeals import DailyDeals
from warframeAlert.constants.warframeTypes import DailyDealsData, LibraryInfo, NodeOverrides
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils
from warframeAlert.utils.commonUtils import print_traceback
from warframeAlert.utils.gameTranslationUtils import get_deal_item_name, get_node
from warframeAlert.utils.logUtils import LogHandler


class RelayStationWidget:
    def __init__(self) -> None:
        self.data = {'DailyDeals': [], 'LibraryInfo': []}

        self.simarisTarget = SimarisTarget()
        self.data['LibraryInfo'].append(self.simarisTarget)

        self.relayStationWidget = QtWidgets.QWidget()

        self.gridRelay = QtWidgets.QGridLayout(self.relayStationWidget)

        self.RelayLabelDesc = QtWidgets.QLabel(translate("relayStationWidget", "destroyedStation") + ": ")
        self.RelayOtherLabelDesc = QtWidgets.QLabel(translate("relayStationWidget", "specialNode") + ": ")
        self.RelayLabel = QtWidgets.QLabel("")
        self.RelayOtherLabel = QtWidgets.QLabel(translate("relayStationWidget", "None"))

        self.dealsBox = QtWidgets.QVBoxLayout()
        self.gridRelay.addLayout(self.dealsBox, 0, 0)
        self.NoDeals = QtWidgets.QLabel(translate("dailyDeals", "noDeals"))
        self.dealsBox.addWidget(self.NoDeals)
        self.gridRelay.addLayout(EmptySpace().SpaceBox, 1, 0)
        self.gridRelay.addLayout(self.simarisTarget.SimarisBox, 2, 0)
        self.gridRelay.addLayout(EmptySpace().SpaceBox, 3, 0)
        self.gridRelay.addWidget(self.RelayLabelDesc, 4, 0)
        self.gridRelay.addWidget(self.RelayLabel, 5, 0)
        self.gridRelay.addLayout(EmptySpace().SpaceBox, 6, 0)
        self.gridRelay.addWidget(self.RelayOtherLabelDesc, 7, 0)
        self.gridRelay.addWidget(self.RelayOtherLabel, 8, 0)

        self.gridRelay.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)

        self.relayStationWidget.setLayout(self.gridRelay)

    def get_widget(self) -> QtWidgets.QWidget:
        return self.relayStationWidget

    def parse_simaris_target(self, simaris_data: LibraryInfo) -> None:
        self.data['LibraryInfo'][0].set_simaris_target(simaris_data['LastCompletedTargetType'])

    def parse_daily_deals(self, daily_deals_data: DailyDealsData) -> None:
        deals = []
        for deal in daily_deals_data:
            try:
                init = deal['Activation']['$date']['$numberLong']
                end = deal['Expiry']['$date']['$numberLong']
                if (int(end[:10]) - int(timeUtils.get_local_time()) < 0):
                    continue

                box = DailyDeals()
                box.set_deals_data(init, end, get_deal_item_name(deal['StoreItem']), deal['AmountSold'],
                                   deal['AmountTotal'], deal['OriginalPrice'], deal['Discount'], deal['SalePrice'])
                box.DealsEnd.TimeOut.connect(self.remove_expired_deals)
                deals.append(box)
            except Exception as er:
                LogHandler.err(translate("otherWidgetTab", "dailyDealsUpdateError") + ": " + repr(er))
                print_traceback(translate("otherWidgetTab", "dailyDealsUpdateError") + ": " + repr(er))

        self.show_deals(deals)

    def show_deals(self, deals: list) -> None:
        for old_deal in self.data['DailyDeals']:
            self.dealsBox.removeWidget(old_deal.DealsFrame)
            if (old_deal not in deals):
                old_deal.remove()
        for box in deals:
            self.dealsBox.addWidget(box.DealsFrame)
        self.data['DailyDeals'] = deals
        self.NoDeals.setHidden(len(deals) > 0)

    def remove_expired_deals(self) -> None:
        self.show_deals([d for d in self.data['DailyDeals']
                         if int(d.DealsEnd.get_time()) >= int(timeUtils.get_local_time())])

    def parse_relay_station(self, data: NodeOverrides) -> None:
        self.reset_relay_node()
        spec = 0
        for nod in data:
            node = get_node(nod['Node'])
            if ('Hide' in nod):
                if (nod['Hide'] and 'Activation' not in nod):
                    self.set_relay_text(self.get_relay_text() + node[0] + " " + node[1] + "\n")
            elif ('CustomNpcEncounters' in nod):
                self.set_other_text(self.get_other_text() + translate("hubEvent", "event") +
                                    " " + node[0] + " " + node[1] + "\n")
                spec = 1
            elif ('Seed' in nod):
                self.set_other_text(self.get_other_text() + node[0] + " " + node[1] + "\n")
                spec = 1

        if (spec == 0):
            self.set_other_text(translate("hubEvent", "none"))

    def set_relay_text(self, text: str) -> None:
        self.RelayLabel.setText(text)

    def get_relay_text(self) -> str:
        return self.RelayLabel.text()

    def set_other_text(self, text: str) -> None:
        self.RelayOtherLabel.setText(text)

    def get_other_text(self) -> str:
        return self.RelayOtherLabel.text()

    def reset_relay_node(self) -> None:
        self.RelayLabel.setText("")
        self.RelayOtherLabel.setText("")

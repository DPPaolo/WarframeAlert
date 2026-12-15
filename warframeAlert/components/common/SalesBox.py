# coding=utf-8
from PyQt6 import QtWidgets, QtGui, QtCore

from warframeAlert.components.common.CommonLabelWithImage import CommonLabelWithImage
from warframeAlert.components.common.Countdown import Countdown
from warframeAlert.constants.warframeTypes import FlashSale
from warframeAlert.services.translationService import translate
from warframeAlert.utils import timeUtils
from warframeAlert.utils.commonUtils import bool_to_yes_no
from warframeAlert.utils.fileUtils import get_separator


class SalesBox():

    def __init__(self) -> None:
        self.data = None
        self.SaleName = QtWidgets.QLabel("N/D")
        platinum_image = "assets" + get_separator() + "icon" + get_separator() + "platinum.png"
        self.SalePricePlatinum = CommonLabelWithImage(platinum_image, "N/D")
        credit_image = "assets" + get_separator() + "icon" + get_separator() + "credit.png"
        self.SalePriceCredit = CommonLabelWithImage(credit_image, "N/D")
        self.SaleDiscount = QtWidgets.QLabel(translate("salesBox", "discount") + ": N/D")
        self.SaleTime = Countdown(translate("salesBox", "end"))

        self.Font = QtGui.QFont()
        self.Font.setBold(True)
        self.SaleName.setFont(self.Font)
        self.SaleName.setWordWrap(True)
        self.SaleName.setTextFormat(QtCore.Qt.TextFormat.PlainText)
        self.SaleDiscount.setFont(self.Font)

        self.SalesFrame = QtWidgets.QFrame()
        self.SalesFrame.setObjectName("saleCard")
        self.SalesFrame.setStyleSheet("QFrame#saleCard { border: 1px solid #6b6b6b; border-radius: 6px; }")
        self.MerBox = QtWidgets.QVBoxLayout(self.SalesFrame)

        self.SalesBox2 = QtWidgets.QHBoxLayout()
        self.SalesBox2.addLayout(self.SalePricePlatinum.LabelWithImage)
        self.SalesBox2.addLayout(self.SalePriceCredit.LabelWithImage)
        self.SalesBox2.addStretch(1)
        self.SalesBox2.addWidget(self.SaleDiscount)

        self.MerBox.addWidget(self.SaleName)
        self.MerBox.addLayout(self.SalesBox2)
        self.MerBox.addWidget(self.SaleTime.TimeLab)

        self.SaleTime.TimeOut.connect(self.hide)

    def set_sales_data(self, name: str, credit: int, plat: int, discount: int, end: int) -> None:
        self.SaleName.setText(name)
        self.SaleDiscount.setText(translate("salesBox", "discount") + ": " + str(discount) + "%")
        if (discount == 0):
            self.hide_discount()

        self.SaleTime.set_countdown(end[:10])
        self.SaleTime.start()

        if (credit != 0):
            self.SalePriceCredit.set_before_text(str(credit) + " " + translate("salesBox", "credits"))
        else:
            self.SalePriceCredit.hide()
        if (plat != 0):
            self.SalePricePlatinum.set_before_text(str(plat) + " " + translate("salesBox", "platinum"))
        else:
            self.SalePricePlatinum.hide()

    def set_other_sales_data(self, sales: FlashSale, init: str) -> None:
        self.SaleTime.set_tooltip(translate("salesBox", "start") + ": " + init)
        lines = []
        for field, label in (('Featured', "featured"), ('Popular', "popular"),
                             ('ShowWithRecommended', "showWithRecommended"), ('SupporterPack', "isSupporterPack")):
            if (field in sales):
                lines.append(translate("salesBox", label) + ": " + bool_to_yes_no(sales[field]))
        for field, label in (('BogoBuy', "bogobuy"), ('BogoGet', "bogoget")):
            if (field in sales):
                lines.append(translate("salesBox", label) + ": " + str(sales[field]))
        for experiment in sales.get('ExperimentFeatured', []):
            lines.append(translate("salesBox", "experimentFeatured") + ": " + str(experiment.get('ExperimentGroup'))
                         + " (" + str(experiment.get('FeaturedIndex')) + ")")
        self.SalesFrame.setToolTip("\n".join(lines))

    def get_item_name(self) -> str:
        return self.SaleName.text()

    def is_expired(self) -> bool:
        return (int(self.SaleTime.get_time()) - int(timeUtils.get_local_time())) < 0

    def hide_discount(self) -> None:
        self.SaleDiscount.hide()

    def remove(self) -> None:
        self.SaleTime.stop_timer()
        self.SalesFrame.hide()
        self.SalesFrame.setParent(None)

    def hide(self) -> None:
        self.SalesFrame.hide()
        self.SaleName.hide()
        self.SalePriceCredit.hide()
        self.SalePricePlatinum.hide()
        self.hide_discount()
        self.SaleTime.hide()

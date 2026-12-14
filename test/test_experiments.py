# coding=utf-8
import json
import sys
from unittest.mock import patch

from PyQt6 import QtWidgets

from warframeAlert.components.tab.OtherWidgetTab import OtherWidgetTab

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)


class TestExperiments():

    def test_empty_data_is_hidden(self) -> None:
        tab = OtherWidgetTab()
        with patch("builtins.print") as console:
            tab.update_experiment_recommended([])
        console.assert_not_called()
        assert tab.generalWidget.Experiments.isHidden()
        assert tab.generalWidget.ExperimentsLab.isHidden()

    def test_data_is_shown_as_json_and_printed(self) -> None:
        tab = OtherWidgetTab()
        data = [{'ExperimentGroup': "Città", 'FeaturedIndex': 1}]
        with patch("builtins.print") as console:
            tab.update_experiment_recommended(data)
        console.assert_called_once_with(data)
        assert not tab.generalWidget.Experiments.isHidden()
        assert json.loads(tab.generalWidget.Experiments.toPlainText()) == data
        assert "Città" in tab.generalWidget.Experiments.toPlainText()

    def test_old_data_is_cleared(self) -> None:
        tab = OtherWidgetTab()
        tab.update_experiment_recommended({'key': "value"})
        tab.update_experiment_recommended([])
        assert tab.generalWidget.Experiments.isHidden()
        assert tab.generalWidget.Experiments.toPlainText() == ""

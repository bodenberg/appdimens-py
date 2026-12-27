"""PySide6: sizes follow the window, also to another monitor."""
import sys

from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

import appdimens as ad
from appdimens.integrations import follow


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.scope = ad.Dimens()
        self.label = QLabel("Hello, AppDimens")
        layout = QVBoxLayout(self)
        layout.addWidget(self.label)
        self.scope.add_listener(self.relayout)
        self.resize(360, 640)
        follow(self, self.scope)              # from here on, relayout runs at every change of the window

    def relayout(self, _metrics):
        s = self.scope  # Qt works in logical pixels, so no Px here
        self.layout().setContentsMargins(*[int(s.sdp(16))] * 4)
        self.label.setStyleSheet("font-size: %dpx;" % round(s.assp(18)))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Window()
    window.show()
    sys.exit(app.exec())

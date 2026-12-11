from PySide6.QtWidgets import QDialog, QInputDialog, QWidget


def ask_text(parent: QWidget, title: str, label: str, text: str = "") -> tuple[str, bool]:
    """Single-line text prompt, wide enough to show a whole save name.

    Like QInputDialog.getText, but that one opens narrow, so long names are cut off.
    """
    dlg = QInputDialog(parent)
    dlg.setInputMode(QInputDialog.InputMode.TextInput)
    dlg.setWindowTitle(title)
    dlg.setLabelText(label)
    dlg.setTextValue(text)
    dlg.setMinimumWidth(520)
    dlg.resize(560, dlg.sizeHint().height())
    ok = dlg.exec() == QDialog.DialogCode.Accepted
    return dlg.textValue(), ok

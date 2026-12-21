from aqt.qt import (
    QDialog,
    QWidget,
    QLineEdit,
    QVBoxLayout,
    QLabel,
    QDialogButtonBox,
    QHBoxLayout,
    QRadioButton,
    QButtonGroup,
)
from ..application.dto.ImageProvider import ImageProvider

# This class represents a dialog window that prompts the user to enter API keys.
class ApiKeyDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        
        self.setWindowTitle("API Keys")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)

        # Label
        layout.addWidget(QLabel("<h3>AI API Keys</h3>"))
        layout.addWidget(QLabel("Google Gemini"))

        # API key input
        self.api_key_input = QLineEdit()
        
        # Hide the API key characters
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)

        layout.addWidget(self.api_key_input)

        layout.addWidget(QLabel("<h3>Image bank API keys</h3>"))
        self.provider_buttons = QButtonGroup(self)
        self.provider_buttons.setExclusive(True)
        self.pixabay_radio, self.pixabay_api_key_input = self._add_image_provider(
            layout, "Pixabay"
        )
        self.pexels_radio, self.pexels_api_key_input = self._add_image_provider(
            layout, "Pexels"
        )
        self.pixabay_radio.setChecked(True)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def _add_image_provider(
        self, layout: QVBoxLayout, label: str
    ) -> tuple[QRadioButton, QLineEdit]:
        field_layout = QVBoxLayout()
        field_layout.setSpacing(4)
        field_layout.addWidget(QLabel(label))
        row = QHBoxLayout()
        radio = QRadioButton()
        radio.setAccessibleName(f"Use {label.removesuffix(' API key')}")
        self.provider_buttons.addButton(radio)
        field = QLineEdit()
        field.setEchoMode(QLineEdit.EchoMode.Password)
        row.addWidget(radio)
        row.addWidget(field)
        field_layout.addLayout(row)
        layout.addLayout(field_layout)
        return radio, field

    def set_key_status(
        self, gemini: bool | None, pixabay: bool | None, pexels: bool | None
    ) -> None:
        for field, saved in ((self.api_key_input, gemini),
                             (self.pixabay_api_key_input, pixabay),
                             (self.pexels_api_key_input, pexels)):
            if saved is None:
                field.setPlaceholderText("Could not read credential store")
            elif saved:
                field.setPlaceholderText("Saved – leave blank to keep current key")
            else:
                field.setPlaceholderText("No key saved")

    def get_api_key(self) -> str:
        return self.api_key_input.text().strip()

    def get_pixabay_api_key(self) -> str:
        return self.pixabay_api_key_input.text().strip()

    def get_pexels_api_key(self) -> str:
        return self.pexels_api_key_input.text().strip()

    def set_image_provider(self, provider: ImageProvider) -> None:
        if provider == ImageProvider.PEXELS:
            self.pexels_radio.setChecked(True)
        else:
            self.pixabay_radio.setChecked(True)

    def get_image_provider(self) -> ImageProvider:
        if self.pexels_radio.isChecked():
            return ImageProvider.PEXELS
        return ImageProvider.PIXABAY

from aqt.qt import (
    QDialog,
    QWidget,
    QLineEdit,
    QVBoxLayout,
    QLabel,
    QDialogButtonBox,
)

# This class represents a dialog window that prompts the user to enter API keys.
class ApiKeyDialog(QDialog):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        
        self.setWindowTitle("API Keys")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)

        # Label
        layout.addWidget(QLabel("Enter your Google Gemini API key:"))

        # API key input
        self.api_key_input = QLineEdit()
        
        # Hide the API key characters
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)

        layout.addWidget(self.api_key_input)

        layout.addWidget(QLabel("Enter your image bank Pexels API key:"))

        self.image_bank_api_key_input = QLineEdit()
        self.image_bank_api_key_input.setEchoMode(QLineEdit.EchoMode.Password)

        layout.addWidget(self.image_bank_api_key_input)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def set_key_status(self, gemini: bool | None, pexels: bool | None) -> None:
        for field, saved in ((self.api_key_input, gemini),
                             (self.image_bank_api_key_input, pexels)):
            if saved is None:
                field.setPlaceholderText("Could not read credential store")
            elif saved:
                field.setPlaceholderText("Saved – leave blank to keep current key")
            else:
                field.setPlaceholderText("No key saved")

    def get_api_key(self) -> str:
        return self.api_key_input.text().strip()

    def get_image_bank_api_key(self) -> str:
        return self.image_bank_api_key_input.text().strip()

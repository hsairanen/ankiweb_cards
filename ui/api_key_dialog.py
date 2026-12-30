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

from ..application.credentials.CredentialType import CredentialType
from ..application.dto.ImageProvider import ImageProvider
from ..application.dto.AIProvider import AIProvider


class ApiKeyDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        
        self.setWindowTitle("API Keys")
        self.setMinimumWidth(400)

        self.inputs: dict[CredentialType, QLineEdit] = {}
        self.radios: dict[AIProvider | ImageProvider, QRadioButton] = {}

        layout = QVBoxLayout(self)
        self._add_provider_group(layout, "AI API keys", AIProvider)
        self._add_provider_group(layout, "Image bank API keys", ImageProvider)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def _add_provider_group(
        self,
        layout: QVBoxLayout,
        heading: str,
        providers: type[AIProvider] | type[ImageProvider],
    ) -> None:
        layout.addWidget(QLabel(f"<h3>{heading}</h3>"))
        group = QButtonGroup(self)
        group.setExclusive(True)

        for index, provider in enumerate(providers):
            radio, field = self._add_provider(layout, provider.value.capitalize(), group)
            self.radios[provider] = radio
            self.inputs[CredentialType(provider.value)] = field
            if index == 0:
                radio.setChecked(True)

    def _add_provider(
        self, layout: QVBoxLayout, label: str, group: QButtonGroup
    ) -> tuple[QRadioButton, QLineEdit]:
        field_layout = QVBoxLayout()
        field_layout.setSpacing(4)
        field_layout.addWidget(QLabel(label))
        row = QHBoxLayout()
        radio = QRadioButton()
        radio.setAccessibleName(f"Use {label}")
        group.addButton(radio)
        field = QLineEdit()
        field.setEchoMode(QLineEdit.EchoMode.Password)
        row.addWidget(radio)
        row.addWidget(field)
        field_layout.addLayout(row)
        layout.addLayout(field_layout)
        return radio, field

    def set_key_status(
        self, statuses: dict[CredentialType, bool | None],
    ) -> None:
        for credential_type, field in self.inputs.items():
            saved = statuses.get(credential_type)
            if saved is None:
                field.setPlaceholderText("Could not read credential store")
            elif saved:
                field.setPlaceholderText("Saved – leave blank to keep current key")
            else:
                field.setPlaceholderText("No key saved")

    def get_api_keys(self) -> dict[CredentialType, str]:
        return {
            credential_type: key
            for credential_type, field in self.inputs.items()
            if (key := field.text().strip())
        }

    def set_provider(self, provider: AIProvider | ImageProvider) -> None:
        self.radios[provider].setChecked(True)

    def get_ai_provider(self) -> AIProvider:
        return next(provider for provider in AIProvider if self.radios[provider].isChecked())

    def get_image_provider(self) -> ImageProvider:
        return next(provider for provider in ImageProvider if self.radios[provider].isChecked())

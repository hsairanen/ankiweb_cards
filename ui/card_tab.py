from aqt import mw
from aqt.qt import (
    QDialog,
    QWidget,
    QLineEdit,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QComboBox,
)
from ..controller.request.CreateCardRequest import CreateCardRequest
from ..controller.request.SaveApiKeyRequest import SaveApiKeyRequest
from ..controller.cardController import CardController
from ..controller.CredentialController import CredentialController
from ..controller.AIModelController import AIModelController
from ..application.credentials.CredentialType import CredentialType

from ..application.dto.AIProvider import AIProvider
from .api_key_dialog import ApiKeyDialog
from ..application.exceptions.credential_exceptions import CredentialStoreError
from ..application.exceptions.settings_exceptions import ImageProviderSettingsError
from ..application.services.ImageProviderService import ImageProviderService
from ..application.exceptions.settings_exceptions import AIProviderSettingsError
from ..application.services.AIProviderService import AIProviderService
from ..application.exceptions.settings_exceptions import LanguageSettingsError
from ..application.services.LanguageService import (
    DEFAULT_LANGUAGE,
    SUPPORTED_LANGUAGES,
    LanguageService,
)

from ..application.exceptions.ai_exceptions import (
    AIServiceError,
    AIFailureReason,
    NoAIKeysError,
)

# This class represents the card tab in the Anki interface. It contains a text input for the user to enter a word and a button to generate cards based on that word.
class CardTab(QWidget):
    def __init__(self, 
                 card_controller: CardController | None, 
                 credential_controller: CredentialController,
                 ai_model_controller: AIModelController,
                 language_service: LanguageService):
        super().__init__()
    
        self.card_controller = card_controller
        self.credential_controller = credential_controller
        self.ai_model_controller = ai_model_controller
        self.language_service = language_service

        # Creates a vertical layout - places components on top of each other
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)
        
        # ------- WELCOME SECTION -------

        self.welcome_label = QLabel(
            "<h2>Welcome to Anki Vocabulary Cards!</h2>"
            "<p>Generate vocabulary flashcards with AI.</p>"
            "<p>To get started, enter your "
            "<b>Google Gemini API key</b>.</p>"
            "<p>Optionally, add a Pexels API key "
            "to include images in your cards.</p>"
        )

        self.welcome_label.setWordWrap(True)
        self.welcome_label.setVisible(False)

        layout.addWidget(self.welcome_label)

        # ------- MANAGE API KEYS SECTION -------
        
        # Create API button, connect the button click and add the button to the layout
        self.api_button = QPushButton("Manage API Keys")
        self.api_button.clicked.connect(self._handle_api_clicked)
        layout.addWidget(self.api_button)  
        
        # ------- AVAILABLE AI MODELS SECTION -------
        
        model_layout = QVBoxLayout()
        model_layout.setSpacing(4)
        
        model_layout.addWidget(QLabel("Available AI models:"))
        self.model_dropdown = QComboBox()
        model_layout.addWidget(self.model_dropdown)

        layout.addLayout(model_layout)
        
        # ------- CARD GENERATION SECTION -------
        
        deck_layout = QVBoxLayout()
        deck_layout.setSpacing(4)
        
        # Add a label
        deck_layout.addWidget(QLabel("Select deck:"))
                
        # Create a dropdown for deck selection and add it to the layout
        self.deck_dropdown = QComboBox()

        # Fetch all deck names from Anki and populate the dropdown
        self.deck_dropdown.addItems(
            sorted(mw.col.decks.all_names())
        )

        deck_layout.addWidget(self.deck_dropdown)
        
        layout.addLayout(deck_layout)

        language_layout = QVBoxLayout()
        language_layout.setSpacing(4)
        language_layout.addWidget(QLabel("Select the language you want to learn:"))
        self.language_dropdown = QComboBox()
        self.language_dropdown.addItems(SUPPORTED_LANGUAGES)
        language_failures = []
        try:
            language = self.language_service.get_language()
        except LanguageSettingsError as exc:
            language = DEFAULT_LANGUAGE
            language_failures.append(str(exc))
        self.language_dropdown.setCurrentText(language)
        self.language_dropdown.currentTextChanged.connect(self._handle_language_changed)
        language_layout.addWidget(self.language_dropdown)
        layout.addLayout(language_layout)
        
        # --------- WORD ---------------------------------
        
        word_layout = QVBoxLayout()
        word_layout.setSpacing(4)
        
        # Add a label
        word_layout.addWidget(QLabel("Enter a word in the language you want to learn:"))

        # Create text input and add it to the layout
        self.word_input = QLineEdit()
        self.word_input.setPlaceholderText("Type a word...")
        word_layout.addWidget(self.word_input)

        layout.addLayout(word_layout)
        
        # ----------- STATUS ----------------------------- 

        # Create error label, set its style and visibility, 
        # and add it to the layout
        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: red;")
        self.error_label.setWordWrap(True)
        self.error_label.setVisible(False)
        layout.addWidget(self.error_label)
        
        # Create result label, set its style and visibility, 
        # and add it to the layout
        self.result_label = QLabel("")
        self.result_label.setStyleSheet("color: green;")
        self.result_label.setWordWrap(True)
        self.result_label.setVisible(False)
        layout.addWidget(self.result_label)

        # ------------- GENERATE ---------------------------

        # Create generate button, connect the button click and add the button to the layout
        self.generate_button = QPushButton("Generate")
        self.generate_button.clicked.connect(self._handle_generate_clicked)
        layout.addWidget(self.generate_button)
        
        # Push everything upward instead of spreading it over the whole tab
        layout.addStretch()
        
        self._load_models(language_failures)

    def _handle_language_changed(self, language: str) -> None:
        try:
            self.language_service.save_language(language)
        except LanguageSettingsError as exc:
            self.error_label.setText(str(exc))
            self.error_label.setVisible(True)

    def _set_generation_enabled(self, enabled: bool) -> None:
        self.model_dropdown.setEnabled(enabled)
        self.deck_dropdown.setEnabled(enabled)
        self.language_dropdown.setEnabled(enabled)
        self.word_input.setEnabled(enabled)
        self.generate_button.setEnabled(enabled)

    def _show_welcome_state(self) -> None:
        self.welcome_label.setVisible(True)

        self.api_button.setText("Set up API key")

        self.model_dropdown.clear()
        self.model_dropdown.addItem("API key required")

        self.error_label.setVisible(False)
        self.result_label.setVisible(False)

        self._set_generation_enabled(False)

    def _show_model_error(self, message: str) -> None:
        self.welcome_label.setVisible(False)

        self.api_button.setText("Manage API Keys")

        self.model_dropdown.clear()
        self.model_dropdown.addItem("Models unavailable")

        self.result_label.setVisible(False)

        self.error_label.setText(message)
        self.error_label.setVisible(True)

        self._set_generation_enabled(False)

    def _handle_generate_clicked(self) -> None:
        
        self.result_label.setVisible(False)
        selected_deck = self.deck_dropdown.currentText()
        request = CreateCardRequest(
            deck_name=selected_deck,
            word=self.word_input.text(),
            model_id=self.model_dropdown.currentData(),
            source_language=self.language_dropdown.currentText(),
        )
        
        self._set_generation_enabled(False)
        self.api_button.setEnabled(False)
        self.generate_button.setText("Generating...")
        self.error_label.setVisible(False)

        mw.taskman.run_in_background(
            lambda: self.card_controller.on_generate_clicked(request),
            self._on_generation_finished,
        )

    def _on_generation_finished(self, future) -> None:
        self._set_generation_enabled(True)
        self.api_button.setEnabled(True)
        self.generate_button.setText("Generate")

        try:
            result = future.result()
        except CredentialStoreError as exc:
            self.error_label.setText(str(exc))
            self.error_label.setVisible(True)
            return
        
        if not result.success:
            self.error_label.setText(result.error)
            self.error_label.setVisible(True)
            return

        self.error_label.setVisible(False)

        message = (
            f"A card generated successfully for "
            f"the word '{result.card.word_trans}'!"
        )
        if result.image_message:
            message = f"{message} {result.image_message}"
        self.result_label.setText(message)
        self.result_label.setVisible(True)
        

    def _handle_api_clicked(self) -> None:
        dialog = ApiKeyDialog(self)

        def saved(provider: CredentialType) -> bool | None:
            try:
                return self.credential_controller.has_api_key(provider)
            except CredentialStoreError:
                return None

        statuses = {credential: saved(credential) for credential in CredentialType}
        dialog.set_key_status(statuses)
        ai_statuses = {
            provider: statuses[CredentialType(provider.value)] for provider in AIProvider
        }
        read_failures = []
        try:
            ai_provider = self.credential_controller.get_ai_provider(ai_statuses)
        except AIProviderSettingsError as exc:
            read_failures.append(str(exc))
            ai_provider = AIProviderService.default_provider(ai_statuses)
        dialog.set_provider(ai_provider)

        pixabay = statuses[CredentialType.PIXABAY]
        pexels = statuses[CredentialType.PEXELS]
        try:
            provider = self.credential_controller.get_image_provider(pixabay, pexels)
        except ImageProviderSettingsError as exc:
            read_failures.append(str(exc))
            provider = ImageProviderService.default_provider(pixabay, pexels)
        dialog.set_provider(provider)
        if read_failures:
            self.error_label.setText(" ".join(read_failures))
            self.error_label.setVisible(True)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        failures = []
        for credential, key in dialog.get_api_keys().items():
            try:
                self.credential_controller.on_save_clicked(
                    SaveApiKeyRequest(credential_type=credential, api_key=key)
                )
            except CredentialStoreError as exc:
                failures.append(str(exc))

        try:
            self.credential_controller.save_ai_provider(dialog.get_ai_provider())
        except AIProviderSettingsError as exc:
            failures.append(str(exc))

        try:
            self.credential_controller.save_image_provider(dialog.get_image_provider())
        except ImageProviderSettingsError as exc:
            failures.append(str(exc))

        self._load_models(failures)

    def _load_models(self, failures=()) -> None:
        self._set_generation_enabled(False)
        self.api_button.setEnabled(False)
        self.model_dropdown.clear()
        self.model_dropdown.addItem("Loading models...")
        self.error_label.setVisible(False)
        self.result_label.setVisible(False)

        mw.taskman.run_in_background(
            self.ai_model_controller.get_available_models,
            lambda future: self._on_models_loaded(future, failures),
            uses_collection=False,
        )

    def _on_models_loaded(self, future, failures) -> None:
        self.api_button.setEnabled(True)
        self._apply_model_result(future)
        if failures:
            if not self.error_label.isHidden():
                failures.append(self.error_label.text())
            self.error_label.setText(" ".join(failures))
            self.error_label.setVisible(True)

    def _apply_model_result(self, future) -> None:
        try:
            models = future.result()

        except AIServiceError as exc:
            if isinstance(exc, NoAIKeysError):
                self._show_welcome_state()
                return

            self._show_model_error(exc.reason.value)
            return
        
        if not models:
            self._show_model_error("No compatible AI models are available.")
            return

        # Models loaded successfully
        self.welcome_label.setVisible(False)
        self.api_button.setText("Manage API Keys")

        self.model_dropdown.clear()

        for model in models:
            self.model_dropdown.addItem(
                model.display_name,
                model.id,
            )

        self._set_generation_enabled(True)

"""Feature 02 acceptance checks with controlled Anki, Qt, and keyring fakes."""

import importlib
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "provider_feature_test_addon"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package


def load(name):
    return importlib.import_module(f"{PACKAGE}.{name}")


ImageProvider = load("application.dto.ImageProvider").ImageProvider
CredentialType = load("application.credentials.CredentialType").CredentialType
SettingsError = load("application.exceptions.settings_exceptions").ImageProviderSettingsError
CredentialStoreError = load("application.exceptions.credential_exceptions").CredentialStoreError
ImageProviderService = load("application.services.ImageProviderService").ImageProviderService
CredentialService = load("application.services.CredentialService").CredentialService
CredentialController = load("controller.CredentialController").CredentialController
credential_module = load("infrastructure.CredentialAdapter")


class ImageProviderSettingsTests(unittest.TestCase):
    def setUp(self):
        self.config = {"model_name": "Existing model", "unrelated": {"value": 7}}
        self.service = self.new_service()

    def new_service(self):
        return ImageProviderService(lambda: dict(self.config), self.config.update)

    def test_default_matrix_including_unknown_key_status(self):
        for pixabay in (False, True, None):
            for pexels in (False, True, None):
                with self.subTest(pixabay=pixabay, pexels=pexels):
                    expected = ImageProvider.PEXELS if pexels is True and pixabay is not True else ImageProvider.PIXABAY
                    self.assertEqual(self.service.get_provider(pixabay, pexels), expected)

    def test_saved_preference_overrides_all_key_statuses_after_restart(self):
        for provider in ImageProvider:
            self.service.save_provider(provider)
            restarted = self.new_service()
            for pixabay in (False, True, None):
                for pexels in (False, True, None):
                    with self.subTest(provider=provider, pixabay=pixabay, pexels=pexels):
                        self.assertEqual(restarted.get_provider(pixabay, pexels), provider)
            self.assertEqual(self.config["model_name"], "Existing model")
            self.assertEqual(self.config["unrelated"], {"value": 7})
            self.assertEqual(set(self.config), {"image_provider", "model_name", "unrelated"})

    def test_invalid_or_missing_config_uses_defaults(self):
        for value in ("invalid", None, {}, 123):
            self.config["image_provider"] = value
            self.assertEqual(self.service.get_provider(False, True), ImageProvider.PEXELS)
        service = ImageProviderService(lambda: None, Mock())
        self.assertEqual(service.get_provider(False, False), ImageProvider.PIXABAY)

    def test_read_and_save_failures_hide_raw_details(self):
        for read, write, operation, message in (
            (Mock(side_effect=RuntimeError("SECRET")), Mock(), "get", "Could not read"),
            (Mock(side_effect=RuntimeError("SECRET")), Mock(), "save", "could not be saved"),
            (lambda: {}, Mock(side_effect=RuntimeError("SECRET")), "save", "could not be saved"),
            (lambda: {}, Mock(), "save", "could not be saved"),
        ):
            with self.subTest(operation=operation, message=message):
                service = ImageProviderService(read, write)
                with self.assertRaises(SettingsError) as caught:
                    if operation == "get":
                        service.get_provider(False, False)
                    else:
                        service.save_provider(ImageProvider.PEXELS)
                self.assertIn(message, str(caught.exception))
                self.assertNotIn("SECRET", str(caught.exception))

    def test_real_credential_adapter_keeps_provider_accounts_independent(self):
        store = {("ankiweb_cards", "pexels"): "existing-pexels"}
        adapter = credential_module.CredentialAdapter()
        controller = CredentialController(CredentialService(adapter), self.service)
        Request = load("controller.request.SaveApiKeyRequest").SaveApiKeyRequest
        with patch.object(credential_module.keyring, "get_password", side_effect=lambda service, account: store.get((service, account))), patch.object(
            credential_module.keyring, "set_password", side_effect=lambda service, account, key: store.update({(service, account): key})
        ):
            controller.on_save_clicked(Request(credential_type=CredentialType.PIXABAY, api_key="pixabay-key"))
            self.assertEqual(adapter.get_api_key(CredentialType.PEXELS), "existing-pexels")
            self.assertEqual(adapter.get_api_key(CredentialType.PIXABAY), "pixabay-key")
            controller.on_save_clicked(Request(credential_type=CredentialType.PEXELS, api_key="replacement-pexels"))
            self.assertEqual(adapter.get_api_key(CredentialType.PIXABAY), "pixabay-key")
            self.assertEqual(adapter.get_api_key(CredentialType.PEXELS), "replacement-pexels")
            self.assertTrue(controller.has_api_key(CredentialType.PIXABAY))


class DialogBase:
    DialogCode = types.SimpleNamespace(Accepted=1, Rejected=0)

    def __init__(self, parent=None):
        self.setWindowTitle = Mock()
        self.setMinimumWidth = Mock()
        self.accept = Mock()
        self.reject = Mock()


class Radio:
    def __init__(self):
        self.group = None
        self.checked = False
        self.setAccessibleName = Mock()

    def setChecked(self, checked):
        if checked and self.group.exclusive:
            for button in self.group.buttons:
                button.checked = False
        self.checked = checked

    def isChecked(self):
        return self.checked


class ButtonGroup:
    def __init__(self, parent):
        self.buttons = []
        self.exclusive = False

    def setExclusive(self, exclusive):
        self.exclusive = exclusive

    def addButton(self, button):
        self.buttons.append(button)
        button.group = self


class ImageProviderDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        aqt = types.ModuleType("aqt")
        aqt.mw = Mock()
        qt = types.ModuleType("aqt.qt")
        qt.QDialog = DialogBase
        qt.QWidget = object
        qt.QRadioButton = Radio
        qt.QButtonGroup = ButtonGroup
        for name in ("QLineEdit", "QVBoxLayout", "QHBoxLayout", "QLabel", "QPushButton", "QComboBox", "QDialogButtonBox"):
            setattr(qt, name, Mock())
        qt.QLineEdit.EchoMode.Password = "password"
        qt.QLineEdit.side_effect = lambda: Mock(text=Mock(return_value=""))
        qt.QDialogButtonBox.StandardButton.Save = 1
        qt.QDialogButtonBox.StandardButton.Cancel = 2
        with patch.dict(sys.modules, {"aqt": aqt, "aqt.qt": qt}):
            cls.dialog_module = load("ui.api_key_dialog")
            cls.panel_module = load("ui.card_tab")
        cls.qt = qt
        cls.aqt = aqt

    def test_factory_uses_anki_configuration_and_routes_generation(self):
        notes = types.ModuleType("anki.notes")
        notes.Note = Mock()
        config = {"model_name": "Existing model"}
        manager = self.aqt.mw.addonManager
        manager.reset_mock()
        manager.getConfig.side_effect = lambda module: dict(config)
        manager.writeConfig.side_effect = lambda module, data: config.update(data)
        with patch.dict(sys.modules, {"aqt": self.aqt, "aqt.qt": self.qt, "anki.notes": notes}):
            factory = load("app_factory")
        with patch.object(factory, "CardTab", side_effect=lambda **controllers: controllers):
            panel = factory.build_card_tab()
            controller = panel["credential_controller"]
            self.assertEqual(controller.get_image_provider(False, True), ImageProvider.PEXELS)
            controller.save_image_provider(ImageProvider.PIXABAY)
            restarted = factory.build_card_tab()
            self.assertEqual(restarted["credential_controller"].get_image_provider(False, True), ImageProvider.PIXABAY)
        manager.writeConfig.assert_called_once_with(PACKAGE, {"model_name": "Existing model", "image_provider": "pixabay"})
        self.assertTrue(all(call.args == (PACKAGE,) for call in manager.getConfig.call_args_list))
        service = panel["card_controller"].card_service.image_service
        self.assertIsInstance(service._adapters[ImageProvider.PEXELS], factory.PexelImageAdapter)
        self.assertIsInstance(service._adapters[ImageProvider.PIXABAY], factory.PixabayImageAdapter)
        with patch.object(service._credential_repository, "get_api_key", return_value="key"), patch.object(
            service._adapters[ImageProvider.PIXABAY], "fetch_image", return_value=b"pixabay"
        ) as pixabay, patch.object(service._adapters[ImageProvider.PEXELS], "fetch_image", return_value=b"pexels") as pexels:
            self.assertEqual(service.fetch_image("cat"), b"pixabay")
            controller.save_image_provider(ImageProvider.PEXELS)
            self.assertEqual(service.fetch_image("cat"), b"pexels")
        pixabay.assert_called_once_with("cat")
        pexels.assert_called_once_with("cat")

    def test_dialog_fields_order_masks_exclusivity_and_status(self):
        self.qt.QLabel.reset_mock()
        dialog = self.dialog_module.ApiKeyDialog()
        self.assertEqual([call.args[0] for call in self.qt.QLabel.call_args_list], [
            "Enter your Google Gemini API key:", "<h3>Image bank API keys</h3>",
            "Pixabay API key", "Pexels API key",
        ])
        self.assertTrue(dialog.provider_buttons.exclusive)
        self.assertEqual(len(dialog.provider_buttons.buttons), 2)
        for field in (dialog.api_key_input, dialog.pixabay_api_key_input, dialog.pexels_api_key_input):
            field.setEchoMode.assert_called_once_with("password")
        for provider in (ImageProvider.PEXELS, ImageProvider.PIXABAY):
            dialog.set_image_provider(provider)
            self.assertEqual(dialog.get_image_provider(), provider)
            self.assertEqual(sum(button.isChecked() for button in dialog.provider_buttons.buttons), 1)
        for statuses in ((True, False, None), (None, True, False), (False, None, True)):
            dialog.set_key_status(*statuses)
            for field, status in zip((dialog.api_key_input, dialog.pixabay_api_key_input, dialog.pexels_api_key_input), statuses):
                placeholder = field.setPlaceholderText.call_args.args[0]
                self.assertEqual(placeholder, "Could not read credential store" if status is None else "Saved – leave blank to keep current key" if status else "No key saved")
        dialog.pixabay_api_key_input.text.return_value = " new-pixabay "
        dialog.pexels_api_key_input.text.return_value = "  "
        self.assertEqual(dialog.get_pixabay_api_key(), "new-pixabay")
        self.assertEqual(dialog.get_pexels_api_key(), "")

    def panel_and_dialog(self, accepted=True):
        panel = Mock()
        panel.credential_controller.has_api_key.side_effect = lambda provider: provider == CredentialType.PEXELS
        panel.credential_controller.get_image_provider.return_value = ImageProvider.PEXELS
        dialog = Mock()
        dialog.exec.return_value = DialogBase.DialogCode.Accepted if accepted else DialogBase.DialogCode.Rejected
        dialog.get_api_key.return_value = ""
        dialog.get_pixabay_api_key.return_value = ""
        dialog.get_pexels_api_key.return_value = ""
        dialog.get_image_provider.return_value = ImageProvider.PIXABAY
        return panel, dialog

    def handle(self, panel, dialog):
        with patch.object(self.panel_module, "ApiKeyDialog", return_value=dialog):
            self.panel_module.CardTab._handle_api_clicked(panel)

    def test_cancel_saves_neither_keys_nor_provider(self):
        panel, dialog = self.panel_and_dialog(accepted=False)
        dialog.get_pixabay_api_key.return_value = "unsaved-key"
        self.handle(panel, dialog)
        panel.credential_controller.on_save_clicked.assert_not_called()
        panel.credential_controller.save_image_provider.assert_not_called()
        panel._load_models.assert_not_called()
        dialog.set_key_status.assert_called_once_with(False, False, True)
        dialog.set_image_provider.assert_called_once_with(ImageProvider.PEXELS)

    def test_selection_only_save_preserves_all_keys(self):
        panel, dialog = self.panel_and_dialog()
        self.handle(panel, dialog)
        panel.credential_controller.on_save_clicked.assert_not_called()
        panel.credential_controller.save_image_provider.assert_called_once_with(ImageProvider.PIXABAY)
        panel._load_models.assert_called_once_with([])

    def test_each_nonempty_key_saved_independently_and_errors_collected(self):
        panel, dialog = self.panel_and_dialog()
        dialog.get_api_key.return_value = "gemini"
        dialog.get_pixabay_api_key.return_value = "pixabay"
        dialog.get_pexels_api_key.return_value = "pexels"
        panel.credential_controller.on_save_clicked.side_effect = [None, CredentialStoreError("Could not save Pixabay key."), None]
        panel.credential_controller.save_image_provider.side_effect = SettingsError("The selected image provider could not be saved. Please try again.")
        self.handle(panel, dialog)
        requests = [call.args[0] for call in panel.credential_controller.on_save_clicked.call_args_list]
        self.assertEqual([(request.credential_type, request.api_key) for request in requests], [
            (CredentialType.GEMINI, "gemini"), (CredentialType.PIXABAY, "pixabay"), (CredentialType.PEXELS, "pexels"),
        ])
        failures = panel._load_models.call_args.args[0]
        self.assertEqual(len(failures), 2)
        self.assertIn("could not be saved", failures[1])

    def test_unreadable_credential_status_is_independent(self):
        panel, dialog = self.panel_and_dialog()
        panel.credential_controller.has_api_key.side_effect = [True, CredentialStoreError("Unreadable"), True]
        self.handle(panel, dialog)
        dialog.set_key_status.assert_called_once_with(True, None, True)
        panel.credential_controller.get_image_provider.assert_called_once_with(None, True)

    def test_config_read_error_shows_safe_feedback_and_default(self):
        panel, dialog = self.panel_and_dialog(accepted=False)
        panel.credential_controller.get_image_provider.side_effect = SettingsError("Could not read the selected image provider. Please try again.")
        self.handle(panel, dialog)
        panel.error_label.setText.assert_called_once_with("Could not read the selected image provider. Please try again.")
        panel.error_label.setVisible.assert_called_once_with(True)
        dialog.set_image_provider.assert_called_once_with(ImageProvider.PEXELS)

    def test_save_error_is_visible_after_model_reload(self):
        panel = Mock()
        panel.error_label.isHidden.return_value = True
        failures = ["The selected image provider could not be saved. Please try again."]
        self.panel_module.CardTab._on_models_loaded(panel, Mock(), failures)
        panel.error_label.setText.assert_called_once_with(failures[0])
        panel.error_label.setVisible.assert_called_once_with(True)


if __name__ == "__main__":
    unittest.main()

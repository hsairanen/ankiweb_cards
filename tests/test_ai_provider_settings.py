"""Feature 05 acceptance checks with controlled configuration, Qt, and keyring."""

from itertools import product
import sys
import types
import unittest
from unittest.mock import Mock, patch

import test_image_provider_settings as existing


load = existing.load
AIProvider = load("application.dto.AIProvider").AIProvider
AIProviderService = load("application.services.AIProviderService").AIProviderService
SettingsError = load("application.exceptions.settings_exceptions").AIProviderSettingsError
CredentialType = existing.CredentialType


class AIProviderSettingsTests(unittest.TestCase):
    def test_default_matrix_including_unknown_status_and_invalid_preferences(self):
        for value in (None, "invalid", "chatgpt", "claude", {}, 123):
            for statuses in product((False, True, None), repeat=len(AIProvider)):
                with self.subTest(value=value, statuses=statuses):
                    known = [provider for provider, status in zip(AIProvider, statuses) if status is True]
                    expected = known[0] if len(known) == 1 else AIProvider.GEMINI
                    service = AIProviderService(lambda: {"ai_provider": value}, Mock())
                    self.assertEqual(service.get_provider(dict(zip(AIProvider, statuses))), expected)
        self.assertEqual(AIProviderService(lambda: None, Mock()).get_provider({}), AIProvider.GEMINI)

    def test_saved_preference_survives_restart_and_preserves_settings(self):
        config = {"image_provider": "pexels", "source_language": "Finnish", "templates": {"front": "existing"}}
        for provider in AIProvider:
            AIProviderService(lambda: dict(config), config.update).save_provider(provider)
            restarted = AIProviderService(lambda: dict(config), config.update)
            for statuses in product((False, True, None), repeat=len(AIProvider)):
                self.assertEqual(restarted.get_provider(dict(zip(AIProvider, statuses))), provider)
            self.assertEqual(config, {"image_provider": "pexels", "source_language": "Finnish", "templates": {"front": "existing"}, "ai_provider": provider.value})

    def test_failures_hide_raw_details_and_verify_readback(self):
        for read, write in (
            (Mock(side_effect=RuntimeError("SECRET")), Mock()),
            (lambda: {}, Mock(side_effect=RuntimeError("SECRET"))),
            (lambda: {}, Mock()),
            (Mock(side_effect=[{}, RuntimeError("SECRET")]), Mock()),
        ):
            with self.assertRaises(SettingsError) as caught:
                AIProviderService(read, write).save_provider(AIProvider.GROQ)
            self.assertEqual(str(caught.exception), "The selected AI provider could not be saved. Please try again.")
        with self.assertRaises(SettingsError) as caught:
            AIProviderService(Mock(side_effect=RuntimeError("SECRET")), Mock()).get_provider({})
        self.assertEqual(str(caught.exception), "Could not read the selected AI provider. Please try again.")

    def test_independent_credentials_and_legacy_gemini_access(self):
        store = {("ankiweb_cards", "api_key"): "legacy-gemini", ("ankiweb_cards", "pexels"): "image-key"}
        module = existing.credential_module
        adapter = module.CredentialAdapter()
        controller = existing.CredentialController(
            existing.CredentialService(adapter), Mock(), AIProviderService(lambda: {}, Mock())
        )
        Request = load("controller.request.SaveApiKeyRequest").SaveApiKeyRequest
        with patch.object(module.keyring, "get_password", side_effect=lambda service, account: store.get((service, account))), patch.object(
            module.keyring, "set_password", side_effect=lambda service, account, key: store.update({(service, account): key})
        ):
            self.assertEqual(adapter.get_api_key(CredentialType.GEMINI), "legacy-gemini")
            for provider in (CredentialType.GROQ, CredentialType.GEMINI):
                controller.on_save_clicked(Request(credential_type=provider, api_key=f"{provider.value}-key"))
            for provider in (CredentialType.GEMINI, CredentialType.GROQ):
                self.assertEqual(adapter.get_api_key(provider), f"{provider.value}-key")
            self.assertEqual(adapter.get_api_key(CredentialType.PEXELS), "image-key")
            self.assertEqual(store[("ankiweb_cards", "api_key")], "legacy-gemini")


class AIProviderDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        existing.ImageProviderDialogTests.setUpClass()
        cls.fixture = existing.ImageProviderDialogTests()
        cls.panel_module = cls.fixture.panel_module
        cls.dialog_module = cls.fixture.dialog_module

    def panel_and_dialog(self, accepted=True):
        panel, dialog = self.fixture.panel_and_dialog(accepted)
        panel.credential_controller.get_ai_provider.return_value = AIProvider.GEMINI
        dialog.get_ai_provider.return_value = AIProvider.GROQ
        return panel, dialog

    def handle(self, panel, dialog):
        self.fixture.handle(panel, dialog)

    def test_masked_fields_independent_groups_and_per_field_status(self):
        qt = self.fixture.qt
        qt.QLabel.reset_mock()
        dialog = self.dialog_module.ApiKeyDialog()
        self.assertEqual([call.args[0] for call in qt.QLabel.call_args_list], [
            "<h3>AI API keys</h3>", "Gemini", "Groq",
            "<h3>Image bank API keys</h3>", "Pixabay", "Pexels",
        ])
        self.assertEqual(dialog.get_ai_provider(), AIProvider.GEMINI)
        self.assertEqual(set(dialog.inputs), set(CredentialType))
        for field in dialog.inputs.values():
            field.setEchoMode.assert_called_once_with("password")
        for values in product((False, True, None), repeat=len(CredentialType)):
            statuses = dict(zip(CredentialType, values))
            dialog.set_key_status(statuses)
            for credential, status in statuses.items():
                field = dialog.inputs[credential]
                placeholder = field.setPlaceholderText.call_args.args[0]
                self.assertEqual(placeholder, "Could not read credential store" if status is None else
                                 "Saved – leave blank to keep current key" if status else "No key saved")
        for image in existing.ImageProvider:
            dialog.set_provider(image)
            for ai in AIProvider:
                dialog.set_provider(ai)
                self.assertEqual(dialog.get_ai_provider(), ai)
                self.assertEqual(dialog.get_image_provider(), image)
                self.assertEqual(sum(dialog.radios[p].isChecked() for p in AIProvider), 1)
                self.assertEqual(sum(dialog.radios[p].isChecked() for p in existing.ImageProvider), 1)
        dialog.inputs[CredentialType.GROQ].text.return_value = " new-groq "
        dialog.inputs[CredentialType.GEMINI].text.return_value = "   "
        self.assertEqual(dialog.get_api_keys(), {CredentialType.GROQ: "new-groq"})

    def test_groq_dialog_save_and_reopen_preserves_other_accounts(self):
        config = {"ai_provider": "chatgpt"}
        store = {"gemini": "existing", "chatgpt": "old"}
        module = existing.credential_module
        panel = Mock()
        panel.credential_controller = existing.CredentialController(
            existing.CredentialService(module.CredentialAdapter()),
            existing.ImageProviderService(lambda: dict(config), config.update),
            AIProviderService(lambda: dict(config), config.update),
        )
        dialog = self.dialog_module.ApiKeyDialog()

        def select_groq():
            self.assertEqual(dialog.get_ai_provider(), AIProvider.GEMINI)
            dialog.set_provider(AIProvider.GROQ)
            dialog.inputs[CredentialType.GROQ].text.return_value = " new-key "
            return existing.DialogBase.DialogCode.Accepted

        dialog.exec = select_groq
        with patch.object(module.keyring, "get_password", side_effect=lambda _, name: store.get(name)), patch.object(
            module.keyring, "set_password", side_effect=lambda _, name, key: store.update({name: key})
        ):
            self.handle(panel, dialog)
            reopened = self.dialog_module.ApiKeyDialog()
            reopened.exec = Mock(return_value=existing.DialogBase.DialogCode.Rejected)
            self.handle(panel, reopened)
        self.assertEqual(store, {"gemini": "existing", "chatgpt": "old", "groq": "new-key"})
        self.assertEqual(config["ai_provider"], "groq")
        self.assertEqual(reopened.get_ai_provider(), AIProvider.GROQ)
        reopened.inputs[CredentialType.GROQ].setPlaceholderText.assert_called_once_with(
            "Saved – leave blank to keep current key"
        )

    def test_cancel_discards_all_keys_and_both_preferences(self):
        panel, dialog = self.panel_and_dialog(False)
        dialog.get_api_keys.return_value = {CredentialType.GROQ: "unsaved"}
        self.handle(panel, dialog)
        panel.credential_controller.on_save_clicked.assert_not_called()
        panel.credential_controller.save_ai_provider.assert_not_called()
        panel.credential_controller.save_image_provider.assert_not_called()
        panel._load_models.assert_not_called()
        dialog.set_provider.assert_any_call(AIProvider.GEMINI)

    def test_selection_only_save_preserves_all_keys(self):
        for provider in AIProvider:
            panel, dialog = self.panel_and_dialog()
            dialog.get_ai_provider.return_value = provider
            self.handle(panel, dialog)
            panel.credential_controller.on_save_clicked.assert_not_called()
            panel.credential_controller.save_ai_provider.assert_called_once_with(provider)
            panel.credential_controller.save_image_provider.assert_called_once()
            panel._load_models.assert_called_once_with([])

    def test_all_keys_save_independently_despite_key_and_settings_failures(self):
        panel, dialog = self.panel_and_dialog()
        dialog.get_api_keys.return_value = {
            CredentialType.GEMINI: "api_key",
            CredentialType.GROQ: "groq_api_key",
            CredentialType.PIXABAY: "pixabay_api_key",
            CredentialType.PEXELS: "pexels_api_key",
        }
        panel.credential_controller.on_save_clicked.side_effect = [
            existing.CredentialStoreError("Could not save Gemini key."), None, None, None,
        ]
        panel.credential_controller.save_ai_provider.side_effect = SettingsError(
            "The selected AI provider could not be saved. Please try again."
        )
        panel.credential_controller.save_image_provider.side_effect = existing.SettingsError(
            "The selected image provider could not be saved. Please try again."
        )
        self.handle(panel, dialog)
        requests = [call.args[0] for call in panel.credential_controller.on_save_clicked.call_args_list]
        self.assertEqual([(r.credential_type, r.api_key) for r in requests], [
            (CredentialType.GEMINI, "api_key"), (CredentialType.GROQ, "groq_api_key"),
            (CredentialType.PIXABAY, "pixabay_api_key"),
            (CredentialType.PEXELS, "pexels_api_key"),
        ])
        failures = panel._load_models.call_args.args[0]
        self.assertEqual(len(failures), 3)
        self.assertIn("selected AI provider could not be saved", failures[1])
        # Exercise the real reload completion path with a missing Gemini key.
        panel._apply_model_result.side_effect = lambda future: self.panel_module.CardTab._apply_model_result(panel, future)
        future = Mock()
        future.result.side_effect = self.panel_module.AIServiceError(self.panel_module.AIFailureReason.MISSING_API_KEY)
        panel.error_label.isHidden.return_value = True
        self.panel_module.CardTab._on_models_loaded(panel, future, failures)
        self.assertIn(failures[1], panel.error_label.setText.call_args.args[0])
        panel.error_label.setVisible.assert_called_with(True)

    def test_unreadable_statuses_and_config_reads_have_independent_fallbacks(self):
        panel, dialog = self.panel_and_dialog(False)
        panel.credential_controller.has_api_key.side_effect = [
            existing.CredentialStoreError("unreadable"), True, False, True,
        ]
        panel.credential_controller.get_ai_provider.side_effect = SettingsError("Could not read the selected AI provider. Please try again.")
        panel.credential_controller.get_image_provider.side_effect = existing.SettingsError("Could not read the selected image provider. Please try again.")
        self.handle(panel, dialog)
        dialog.set_key_status.assert_called_once_with({
            CredentialType.GEMINI: None, CredentialType.GROQ: True,
            CredentialType.PEXELS: False, CredentialType.PIXABAY: True,
        })
        panel.credential_controller.get_ai_provider.assert_called_once_with({
            AIProvider.GEMINI: None, AIProvider.GROQ: True,
        })
        dialog.set_provider.assert_any_call(AIProvider.GROQ)
        dialog.set_provider.assert_any_call(existing.ImageProvider.PIXABAY)
        self.assertIn("selected AI provider", panel.error_label.setText.call_args.args[0])
        self.assertIn("selected image provider", panel.error_label.setText.call_args.args[0])

    def test_factory_restores_selection_and_wires_both_ai_providers(self):
        notes = types.ModuleType("anki.notes")
        notes.Note = Mock()
        config = {"image_provider": "pexels", "model_name": "Existing model"}
        manager = self.fixture.aqt.mw.addonManager
        manager.getConfig.side_effect = lambda module: dict(config)
        manager.writeConfig.side_effect = lambda module, data: config.update(data)
        with patch.dict(sys.modules, {"aqt": self.fixture.aqt, "aqt.qt": self.fixture.qt, "anki.notes": notes}):
            factory = load("app_factory")
        with patch.object(factory, "CardTab", side_effect=lambda **controllers: controllers):
            panel = factory.build_card_tab()
            controller = panel["credential_controller"]
            for provider in AIProvider:
                controller.save_ai_provider(provider)
                restarted = factory.build_card_tab()
                self.assertEqual(restarted["credential_controller"].get_ai_provider({}), provider)
            self.assertEqual(controller.get_image_provider(False, False), existing.ImageProvider.PEXELS)
            self.assertEqual(factory.mw.addonManager.getConfig(existing.PACKAGE)["model_name"], "Existing model")
            service = panel["card_controller"].card_service.ai_service
            self.assertIsInstance(service.adapter, factory.ProviderAIService)
            self.assertIsInstance(service.adapter._adapters[AIProvider.GEMINI], factory.GeminiPromptAdapter)
            self.assertIsInstance(service.adapter._adapters[AIProvider.GROQ], factory.GroqAIAdapter)
            for adapter in service.adapter._adapters.values():
                self.assertIs(adapter._credential_repository, controller.credential_service.repository)


if __name__ == "__main__":
    unittest.main()

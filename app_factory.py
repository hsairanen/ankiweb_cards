from aqt import mw 
from pathlib import Path

from .ui.card_tab import CardTab

from .controller.CredentialController import CredentialController
from .application.services.CredentialService import CredentialService
from .application.services.ImageProviderService import ImageProviderService
from .application.services.AIProviderService import AIProviderService
from .application.services.LanguageService import LanguageService
from .infrastructure.CredentialAdapter import CredentialAdapter

from .application.config import load_addon_config
from .application.services.AIService import AIService
from .application.services.ProviderAIService import ProviderAIService
from .application.dto.AIProvider import AIProvider
from .application.services.ProviderImageService import ProviderImageService
from .application.dto.ImageProvider import ImageProvider
from .application.services.CardService import CardService
from .controller.cardController import CardController
from .infrastructure.AnkiCollectionAdapter import AnkiCollectionAdapter
from .infrastructure.GeminiAIAdapter import GeminiPromptAdapter
from .infrastructure.GroqAIAdapter import GroqAIAdapter
from .infrastructure.PexelImageAdapter import PexelImageAdapter
from .infrastructure.PixabayImageAdapter import PixabayImageAdapter
from .infrastructure.PixabaySearchCache import PixabaySearchCache

from .controller.AIModelController import AIModelController

# This function is used to wire things together and build the card tab for the UI.
def build_card_tab() -> CardTab:
    
    credential_repository = CredentialAdapter()
    credential_service = CredentialService(credential_repository)
    addon_module = __package__
    image_provider_service = ImageProviderService(
        read_config=lambda: mw.addonManager.getConfig(addon_module),
        write_config=lambda data: mw.addonManager.writeConfig(addon_module, data),
    )
    ai_provider_service = AIProviderService(
        read_config=lambda: mw.addonManager.getConfig(addon_module),
        write_config=lambda data: mw.addonManager.writeConfig(addon_module, data),
    )
    credential_controller = CredentialController(
        credential_service, image_provider_service, ai_provider_service
    )
    language_service = LanguageService(
        read_config=lambda: mw.addonManager.getConfig(addon_module),
        write_config=lambda data: mw.addonManager.writeConfig(addon_module, data),
    )
    
    config = load_addon_config()
    anki_repository = AnkiCollectionAdapter(collection=mw.col, addon_config=config)
    
    ai_service = AIService(ProviderAIService(
        adapters={
            AIProvider.GEMINI: GeminiPromptAdapter(credential_repository),
            AIProvider.GROQ: GroqAIAdapter(credential_repository),
        },
        provider_service=ai_provider_service,
        credential_repository=credential_repository,
    ))
    
    cache = PixabaySearchCache(Path(__file__).resolve().parent / "user_files" / "pixabay_search_cache.json")
    image_service = ProviderImageService(
        adapters={
            ImageProvider.PEXELS: PexelImageAdapter(credential_repository),
            ImageProvider.PIXABAY: PixabayImageAdapter(credential_repository, cache),
        },
        provider_service=image_provider_service,
        credential_repository=credential_repository,
    )
    
    card_service = CardService(ai_service, image_service, anki_repository)
    card_controller = CardController(card_service)
    
    ai_model_controller = AIModelController(ai_service)
    
    return CardTab(card_controller=card_controller,
                   credential_controller=credential_controller,
                   ai_model_controller=ai_model_controller,
                   language_service=language_service)

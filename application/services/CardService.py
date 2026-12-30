from ...controller.request import CreateCardRequest

from ..dto import AnkiCardCommand
from ..dto.VocabResult import VocabResult
from ..exceptions.ai_exceptions import (
    AIFailureReason,
    AIServiceError,
)
from ..exceptions.image_exceptions import (
    ImageFailureReason,
    ImageServiceError,
)

from ..dto.AnkiCardCommand import AnkiCardCommand
from ..port.CardRepository import CardRepository

from .AIService import AIService
from .ImageService import ImageService

# This class serves as a service layer for card-related operations.
# CardService is responsible for handling the business logic related to card generation.
class CardService:
    def __init__(self, ai_service: AIService, image_service: ImageService, repository: CardRepository):
        self.ai_service = ai_service
        self.image_service = image_service
        self.repository = repository

    # This method processes the input word, calls the AI service 
    # to get information about the word, and then creates Anki cards 
    # based on that information.            
    def process_word(self, request: CreateCardRequest) -> VocabResult:

        # Get the AI-generated card information for the given word.
        try:
            card = self.ai_service.run_prompt(
                request.word, request.model_id, source_language=request.source_language
            )
        except AIServiceError as exc:
            return VocabResult(
                success=False,
                error=exc.reason.value
            )
        except Exception:
            return VocabResult(
                            success=False,
                            error=AIFailureReason.UNEXPECTED.value
                        )
        
        image_data = None
        image_message = None
        try:
            image_data = self.image_service.fetch_image(card.word_trans)
            if image_data is None:
                image_message = ImageFailureReason.NO_MATCH.value
        except ImageServiceError as exc:
            image_message = exc.reason.value
        except Exception:
            image_message = ImageFailureReason.UNEXPECTED.value
            
        # Create an Anki card using the information returned by the AI service.
        try:
            to_front = f"{card.definition} ({card.word_trans})"
            to_back = f"{card.word_orig} ({card.example})"
                    
            command = AnkiCardCommand(
                        deck_name=request.deck_name,
                        front=to_front,
                        back=to_back,
                        image_data=image_data,
                        image_filename=f"{card.word_orig}.jpg"
            )
                    
            self.repository.add_card(command)

        except Exception as e:
            return VocabResult(
                success=False,
                error="Failed to create Anki card."
            )

        return VocabResult(
            success=True,
            card=card,
            image_message=image_message,
        )

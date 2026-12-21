Read 'AGENTS.md' before starting.

# Feature 01 — Image Retrieval Error Handling

## Objective
When image retrieval fails, the flashcard is successfully created without an image. The success message explains why the image was not attached and suggests an appropriate corrective action when applicable.

## User Flow
1. The user clicks Generate.
2. The system successfully generates vocabulary content.
3. Image retrieval fails.
4. The system saves the flashcard without an image.
5. The system displays a success message that includes information about the image retrieval failure.

# Functional Requirements

- If image retrieval fails, the system must create the flashcard without an image and include the applicable message within the successful flashcard creation message.
The system must distinguish between the following scenarios:

| Scenario | Trigger | Message |
|---|---|---|
| Missing API key | No image bank API key is stored. | No image was attached to the flashcard because no API key is stored. |
| Invalid API key | The image bank rejects the API key as invalid or incorrectly formatted. | No image was attached to the flashcard because the API key is invalid or incorrectly formatted. |
| Request limit exceeded | The image bank reports that the request limit has been exceeded (HTTP 429). | No image was attached to the flashcard because the request limit has been exceeded. Try again later. |
| Temporary technical problems | Connection failure, timeout, temporary server error, or image download failure. | No image was attached to the flashcard because of temporary technical problems. Try again later. |
| No matching images | The search succeeds but returns no images. | No image was attached to the flashcard because no matching image was found. |
| Access denied | The image bank denies access without confirming that the API key is invalid. | No image was attached to the flashcard because access to the image bank was denied. Check your API permissions. |
| Credential storage failure | The system cannot retrieve the API key from Windows Credential Manager. | No image was attached to the flashcard because the stored API key could not be accessed. Check Windows Credential Manager. |

- If the cause of the image retrieval failure cannot be determined, the system must display a generic message: "No image was attached to the flashcard because of an unexpected error."
- If an image is successfully attached, the system must display only the standard flashcard creation success message.
- The system must never expose API keys, raw API responses, or technical exception details in user-facing messages.
- Error handling must support different image bank providers.

## Scope Constraints

- Limit error handling changes to image retrieval.
- Failures when saving images to Anki's media collection
  are outside the scope of this feature.

## Acceptance Criteria

- A flashcard is successfully created without an image if image retrieval fails or no image bank API key is stored.
- The flashcard creation success message includes the message specified in the functional requirements for the corresponding scenario.
- Successful image retrieval displays only the standard flashcard creation success message.
- Image retrieval failures do not trigger a separate error message.
- User-facing messages never expose API keys, raw API responses, or technical exception details.

# Refactoring and code-quality record

## Before and after

| Code smell / risk | Applied technique | Improvement |
|---|---|---|
| Validation and orchestration in the same module | Extract Module | validation.py owns input and prediction checks; chatbot.py focuses on coordinating the models. |
| Several responsibilities in respond() | Extract Method | _predict() validates model results; compose_answer() selects and adjusts the FAQ guidance. |
| Repeated intent/sentiment formatting | Extract Function | format_prediction() formats both UI fields through one reusable routine. |
| Repeated error response construction | Extract Factory Method | Reply.error() creates consistent error responses. |
| Unexplained limits and status strings | Replace Magic Literals with Named Constants | MAX_HISTORY_MESSAGES, MIN_LANGUAGE_WORDS, INVALID_INPUT and others describe the intent. |
| Loose input and prediction types | Type Hints and Defensive Validation | Rejects boolean scores, invalid confidence ranges and control characters. |
| Broad language-detection exception handling | Narrow Exception Handling | The language adapter handles LangDetectException; the service boundary handles unexpected failures without exposing private details. |

## Verification

The original 22 deterministic tests passed before refactoring. After refactoring, all 27 tests passed using the standard-library unittest runner. Python syntax compilation and git diff --check also passed.

The PyTest-compatible CI workflow is included, but its remote result and actual model inference must be verified after publication. The external inference boundary intentionally catches unexpected exceptions so users get a safe retry message. No claim is made that all possible code smells or defects have been eliminated.

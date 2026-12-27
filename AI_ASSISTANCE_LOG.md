# AI assistance log

Date: 27 December 2026

| Task | AI assistance | Verification status |
|---|---|---|
| Project design | Suggested a student helpdesk with intent classification and sentiment analysis. | Compared design with Option B requirements in the OEL handout. |
| Model selection | Selected two pre-trained English Hugging Face models. | Model cards checked; live inference not yet verified. |
| Implementation | Generated modular Python backend, FAQ guidance, Gradio UI, validation and error handling. | Python syntax compilation and deterministic backend tests completed. UI execution pending. |
| Unit tests | Generated 22 offline unit tests and a PyTest-compatible CI workflow. | All 22 passed using Python's unittest runner. PyTest itself is not installed in this environment; CI run pending. |
| Git | Created incremental local commits for design, logic, UI and tests. | Local history verified. Remote publication pending. |

## Student verification to complete

- Read and understand the generated Python files.
- Review the FAQ guidance for correctness and suitability.
- Deploy to Hugging Face Spaces and test the actual two AI models.
- Check input limits, unsupported language, sentiment and classification with real messages.
- Verify the GitHub Actions results, capture actual screenshots, and update this log with the student's own verification and any changes.
- Do not claim live inference, deployment, or student review until actually performed.

## Refactoring update

The AI assistant extracted a validation module and helper methods, removed duplicate UI formatting, introduced named constants and type hints, and improved defensive checks. The before-and-after record is in REFACTORING.md. All 27 updated offline unit tests passed with unittest; syntax compilation and whitespace checks passed. Live testing and CI remain pending.

## Deployment adaptation and live verification

GitHub upload was performed by the student. GitHub Actions run #1 succeeded (27 PyTest tests passed). After verifying the account's paid-only Gradio restriction, the student approved a free static adaptation. The AI assistant created the browser variant, separated UI, validation/logic and model adapters, ran 18 deterministic Node tests, and deployed it to the student's Hugging Face Space. The live app was tested on example questions and empty input. An initial embedded model-loading attempt failed, then direct and embedded tests succeeded. A statement about scholarship opportunities was classified as greeting; an explicit financial-aid question produced the correct category. Scores are model estimates, not measured accuracy. No claim is made that the deployed browser version runs Python or that the Python model inference was tested live.

## Greeting regression fix

The student reported that "Hello what are u doing" incorrectly returned examinations guidance. The assistant added an exact-match social-message rule before model inference in both implementations. It deliberately leaves mixed greetings with substantive questions to the classifiers and returns no fabricated confidence scores. Two new regression tests per implementation passed: 29 Python tests and 20 browser logic tests.

## Generalized false-input handling

The student identified a second conversational problem ("What are u"). Rather than add only a sentence-specific patch, the assistant separated normalization, whole-message social routing, university-topic evidence checks and prediction acceptance into small functions in both implementations. Unsupported and unclear input receives bounded help; a model topic that conflicts with a single clear topic cue cannot override it. Any rule-selected topic has no invented model confidence. The two suites passed locally (35 Python unittest cases and 36 Node.js cases), covering identity variants, off-topic questions, gibberish, mixed greetings, conflicting predictions and ambiguity. Rules cannot guarantee correct handling of every possible text.

## Context-aware conversation upgrade

The student reported that broad FAQ responses repeated portal instructions and failed to understand follow-up questions. The assistant extracted a shared knowledge file and conversation module, added per-session context, semantic routing for unclear messages, question-specific guidance and honest off-topic redirects. Nine regression tests were added to each implementation. Local verification: 44 Python and 45 Node tests passed. The bot cannot guarantee understanding every input or provide verified live dates.

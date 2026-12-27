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

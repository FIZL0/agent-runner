# F830a Needs-you reviewer core

Added agent_runner/need_review.py: review_item/review_new ask a cheap model (`[models] feed`, Haiku) once per item,
parse a JSON verdict (close/keep/rewrite), apply it (close with reason; rewrite question, options with exactly one
recommended, missing option added) and log each verdict to notes/need-review.jsonl; logged ids are not reviewed again.
plan_question.py gained question_options/with_options (split/join the [A / B] bracket).
Tests: tests/test_need_review.py with a stubbed model (needless closed, jargon rewritten, option added, bad answer kept).

Nothing calls it yet: wiring into Needs you and other projects is F830b.

**Not verified**: model_ask against the real Haiku (a live model call costs and its answers vary; the tests stub it).

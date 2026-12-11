# T78: live check of a control chat writing its question file

Ran a real Claude Code chat (`claude -p --model haiku --allowedTools Write`, in /tmp/t78, cost about $0.005) with the
control guide's option-tasks rule and a request to ask a question. It wrote `.runner/option-tasks/dark-mode-settings.json`
with a Write call and ended its reply with a DECIDE line. Its real session transcript, fed to `chat_question.file_asks`,
gave one question with the file's question and both options, id the Write entry's uuid. Passes.

Kept the transcript's user/assistant entries (thinking and usage cut) as `tests/fixtures/chat_question_live_t78.jsonl`
and added `test_live_transcript_t78`, so the real format stays checked without a live chat.

No code change needed in chat_question.py or control_ask.py.

**Not verified**: a full control chat started by the runner (tmux, the run page's card) with the default model; the
check used a one-shot `claude -p` chat with the same rule, which exercises the transcript format and the file.

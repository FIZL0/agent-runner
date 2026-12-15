# T147 Lab screenshot of a Needs you question card tied to K53

Ran F805's skipped check. make_fixture.py adds one chat question naming "(K53)" to a copy of
tests/fixtures/lab/busy.json, with Needs you otherwise empty; tools/lab.py served it and `run shot ... --width 390` took card-390.png.
Result: the card shows "Open concept" and "Preview" under the question, above the Cards / Table options; no sideways overflow.
The lab's first-run tour panel covers the bottom of the card (the answer box), which this check does not need.
No code changed.

**Not verified**
- Preview expanded (iframe of /concept/K53): the lab has no K53 concept page to serve, so the frame would show an error; the button is covered by tests/test_control_ask.py.

# F646 Goals tab section header

Added "Goals · N" sec + rule line and a + Goal button row above the goal cards in goalsHTML, as watchersHTML does. The button reuses data-goal="open", which opens the tab form.

**Not verified**: the drawn page in a browser (no headless check run); the gate covers syntax.

Tried: run done failed the gate 3 times; test_goal_web "no big Goal button in the list" sliced from goalHTML to the end of the file, so it caught the new tab button. Narrowed it to goalHTML (Home) only.

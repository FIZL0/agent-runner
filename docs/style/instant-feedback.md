# Style: Instant feedback

Part of [the style rules](../STYLE.md).

## Instant feedback

Every action the person takes goes through `outbox()`: the page draws the result at once as a stand-in, keeps the
action until the run answers, and sends it again after a lost connection. A card that was answered folds away at
once; its stand-in shows in the same place. A failure brings Retry, Edit or Discard. A message to a chat still starting stays pending, and the Outbox says it waits for the chat to start. `act()` is only for what has
nothing to draw (an interrupt, an order kept) and for Talk, which draws the person's words itself.

Home's own actions (start, pause, slots, stop) go through `homeAct()`, an outbox of their own shared by every page of
that Home, so one started before a switch to another project is still followed there. Home runs each one once, and a
failure brings Retry there too. A press on a device (`devPost()`) does not go through `outbox()` or `homeAct()`, as a resend could run it twice; its button is `.busy` and a failure leaves it there to press again.

A pressed run control (Pause, Go on, Force, Caps back on, Stop, Take the stop back, the slot ones) shows its result in
the same frame: its button turns into the other one, and the Run card's words, the state pill and Home's chip follow,
with a quiet mark (`Pausing…`). `ctlHold()` lays it over every older snapshot until one agrees or 15 s pass, then
the page shows what the run says with a plain error; a failure puts it back at once, with Retry on its card.

The Run card's buttons never move under a press (B1301): each control has a fixed place and box (Pause and Go on
share one, Stop and Take the stop back share one, Force stop keeps its width as Force stop now; a button holds its
twin's words unseen). A press shows on the button itself (`.busy`, no size change) and in the card's one state line,
which stays one line high (`Going on…`, `5 to 2 slots…`); the slot count changes at once. No outbox card is drawn on
the Run card: a failure is one line under the buttons with Retry and Discard, and the `N sending` pill leaves run
controls out unless one has waited over 5 s.

A secret never goes through `outbox()`, which the browser keeps: a device's change goes straight to the run
(`toolPost()`; its secret's field is emptied when sent), a tool button's press does too (`toolPress()`, never through `outbox()`, as a resend could run its command twice), and an input goes straight to the run too (`giveSend()`), a text or link as well. A refusal or a
question keeps what was typed, the secret too, while the sheet is open; a secret is forgotten when the sheet closes
(`giveForget()`), a text or link is kept. Once sent, all its fields and words go. No value goes in the markup, and a
saved secret is shown only as `set, changed <date>`.


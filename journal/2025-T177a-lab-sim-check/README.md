# T177a lab chat on iOS simulator (rest of T177)

First tries: the iFizBox simulator (omarchy-desktop, tools/ui-sim.sh) was locked by other tasks (owl-T4, then T221), so I waited with `run wait-for`.

Then: I served `tools/lab_chat.py --bind 0.0.0.0` here and opened `http://<this machine's tailnet IP>:8791/lab/chat#chat` in Safari on the
simulator (an iPhone 18 Pro running iOS 27.2).
- open.png: `#chat` opens the sidebar over the whole phone width, in the dark theme, with the Lab chat title, Keep it, ✕, and a
  composer with Tap, the mic and Send. Looks right.
- closed.png: ✕ closes it; the lab (phone 390, the run page's Home) shows, with the round accent Chat button at the bottom right. OK.
- Tapping the Chat button opens the sidebar again. Focusing the text box scrolls the header up out of view because of the keyboard bar (iOS's usual behaviour).
- mic.png / mic2.png: the mic is greyed out (disabled). Safari gives a plain-http page no SpeechRecognition, so the page falls back
  as it was built to (the title says why). Over HTTPS, or on a real phone, dictation would be offered.

Afterwards I shut down the simulator and freed its lock. The server stops by itself after a time limit.

**Not verified**: dictation itself (speech into the text box). The simulator has no mic input, and the page was served over plain http, where
Safari gives no speech recognition. Checking it needs a person on a real phone or desktop browser over HTTPS.

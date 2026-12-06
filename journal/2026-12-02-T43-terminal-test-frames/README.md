# T43: terminal test waits for the decoded shell output

The test already retyped the line until its answer showed (B964), but it searched the raw socket bytes.
Under load ttyd sends the answer in several WebSocket frames, and a frame header inside
`xterm-256color 42` hid it until the 60 s deadline. Now the test joins the output frames' payloads and searches those.

Tried: nothing else.

**Not verified**: the failure under load was not reproduced on purpose (it is timing-dependent); the suite passes alone.

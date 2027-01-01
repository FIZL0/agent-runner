# F922: agent-runner as a Paseo add-on

Paseo 0.23.2 (installed here, `/usr/bin/paseo`, daemon at 127.0.0.1:6767) was studied through its CLI,
its plugin SDK (`@getpaseo/plugin` 0.23.2 type files) and a trial plugin, `paseo-plugin/`, run in a daemon
of its own (`--home /tmp/...`, port 6799) so the person's own Paseo was not changed.

## What the trial plugin is

- `paseo-plugin/` (Paseo plugin, id `agent-runner`): a **Needs you** sidebar row and screen, and a server
  side that sends a Paseo notification (desktop and phone push) for every new Needs you item, opening that
  screen on tap.
- The server side calls `python3 -m agent_runner.paseo_bridge` (new module, `tests/test_paseo_bridge.py`):
  it reads each Runner Home project's run page `/snapshot` and posts answers to its `/act` `answer`
  action. So the rules for what a button does stay in agent-runner, one copy.
- Decision cards in Paseo read top-down: kind and project, the topic, the question, then the answers with
  the recommended one first, filled and labelled "Recommended", each with its plus and minus line; a
  concept card lists its options in full (recommended one open, others one line, tap to open), so it can be
  decided without opening the page; "Or reply in your own words"; "Open the full page" for the rest.

Checked: typecheck (`tsc --noEmit`), the plugin loads and runs in a Paseo daemon (status running, its
seen-list held every project's items), the bridge against the live run page (16 cards, one project down
listed). Not seen: the screen itself in Paseo's web app (see the journal).

## What Paseo replaces, what stays as the plugin

| agent-runner part | Paseo has | Verdict |
|---|---|---|
| Sessions in tmux, terminal views, chat with a session (`web_session`, ttyd, chat pages) | agents, attach, send, terminals, desktop and phone apps | **Paseo replaces** |
| Phone access, HTTPS offer, passkeys, push (`web_push`, `access`, `passkey`, tailscale bits) | relay pairing, access control, push notifications, tailscale and cloudflared plugins | **Paseo replaces** |
| Worktree per task (`gitops` worktree part) | worktree per workspace, `registerWorktreeManager` | Paseo replaces the mechanics; the plugin keeps the branch naming |
| Provider wrappers, usage meters (`account_usage`, harness) | providers and usage-source plugins | **Paseo replaces** |
| Recurring checks | `paseo schedule`, heartbeats | Paseo replaces the timer; what it runs stays ours |
| Plan (TODO.md, kinds, after, files, priority), picking and slots (`plan*`, `sched`, `slots`, `loop*`) | none | **stays**: plugin server starts tasks as Paseo agents (`paseo run`) |
| Test gate, merge queue, landing, releases (`merge*`, `land`, `done`, `join`) | PR merge from diff review, no gate | **stays** |
| Needs you, asks, DECIDE options, pick sheets, concepts (`asks`, `need_detail`, `sheet`, concept pages) | permission prompts only | **stays, as plugin screens** (this trial) |
| Brief, glossary, journal, pitches, review (`brief*`, `review`) | none | **stays** |
| Run app and Runner Home pages (`web*`, `home*`, `page/`) | its own app | **retired** step by step below |

## Retirement path

1. **Now (this trial):** Needs you, decision cards and concepts inside Paseo, beside the run app. Nothing
   removed. The plugin is installed by hand (`paseo plugin install <repo>/paseo-plugin`, with plugins on:
   `paseo daemon config set pluginsEnabled true`; they are off on this machine's Paseo).
2. **Agents in Paseo:** a session launcher that starts each slot's agent with `paseo run` in the task's
   worktree instead of tmux, so the person watches and talks to agents in Paseo. The run loop, gate and
   merges stay in agent-runner.
3. **Status in Paseo:** a plugin screen for the queue, slots and merges (same bridge, more of `/snapshot`);
   the run app becomes optional.
4. **Retire:** drop the run app's chat, terminal, phone and push parts once 2 and 3 have run a while;
   keep `agent-runner` as the CLI plus the Paseo plugin. Runner Home's project list moves to Paseo projects.

## Not verified

- Settled by F933: the "Needs you" row does show in Paseo's web app, at desk width (sidebar, under the
  top bar) and at phone width (390 px: open the menu, under "Plugins"), and its screen lists the real
  Needs you cards. F922's headless run never really pressed Allow: on a fresh app the "Welcome to Paseo"
  setup sheet lies over the "Allow plugin in this app?" prompt, and the plugin's app code loads only after
  Allow. Skip (or finish) the setup, then press Allow. The daemon did send the client bundle all along.
- Second cause seen then: an installed agent-runner older than the plugin has no `agent_runner.paseo_bridge`,
  so the screen showed Python's "No module named" error. It now says to update agent-runner or to start the
  daemon with `AGENT_RUNNER_REPO` set to a checkout.
- Paseo's native phone app (not the web build at phone width): not tried; needs the person's phone paired
  to a daemon with the plugin and plugins on.
- Notifications reaching the phone: the trial daemon had no relay; nothing new arrived during the trial.
- Answering from Paseo end to end: the bridge's answer was tested against a fake run page only, so no real
  Needs you item was answered by this trial.

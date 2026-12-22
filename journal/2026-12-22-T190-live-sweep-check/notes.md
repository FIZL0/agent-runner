# T190: live check of the Needs-you review sweep (F831/F830b)

Needs-you asks per project before (ask files): agent-lab 3, agent-runner 5, openmx 5, openmx-mods 1, sa-local-runner 10.
I restarted Runner Home (it had been up since Dec 15, before the sweep code). The first sweep ran on every project, but every
item failed with "no usable verdict ('NoneType' object has no attribute 'raw')": `need_review.model_ask` reads the
runner's config (state.C), and Runner Home never sets it. So the live sweep could never close or reword anything.

Fix: `need_review_sweep.sweep` calls `state.init(root)` when it uses the real model. A dry run against openmx-mods with
the real model (with a fake plan command, a separate log) got a real verdict (a rewording of T14a). I added a test that
the sweep points the config at its project.

**Not verified**: the live count comparison after a sweep. Runner Home runs the installed copy, which gets this fix only
with the next release, so its sweeps still fail until then.

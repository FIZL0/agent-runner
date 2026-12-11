# F732a: the run loop runs each lane's queue

- `loop.lane_pick`: when the main queue picks nothing, each lane named on the main plan is picked with
  `sched.pick(..., 'lane/NAME')`; a lane with no branch yet is made from the main branch first, so its plan copy
  holds the task. A run that is itself on a lane picks no other lane. Called in `Run.fill` after the main pick.
- `slot_prep.lane_base` in `task_checkout`: a task whose line (on the base branch's plan) targets a lane starts
  its task/ID branch from lane/NAME; asked/, waiting/, task/, wip/ bases and commits are kept.
- Decision: the session still runs with the run's branch (main); merge already lands it on the lane (F732).
- tests/test_lanes_loop.py.

**Not verified**: a whole live run with a lane task (needs an agent session); covered piecewise by the suite.
Known gap: a lane branch made earlier lacks tasks added to the main plan later, so pick on lane/NAME does not see
them (sched reads the lane's own plan copy).

# T325: check F903 on a red batch
Added to tests/test_merge_fixable.py a red batch on a real git repo (temp dir): task/A changes a file
mapped to test_merge_fixable, task/B only a journal file; red_out with the real gate output, real
`git diff`, and this repo's tools/test_since.py puts out only A. Passes. No code change needed.

**Not verified**: a red batch in the live merge queue of a running runner (merge.batch_test around
red_out); a real red batch cannot be produced on demand without breaking main. The call site is
covered by reading it (merge.py ~1415): it passes the same arguments used here.

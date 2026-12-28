# T234: robust test_web_chat_see_through

- The test paced itself with fixed sleeps (1.5 s after each drag, 1 s after the bars return, 3 s, 0.6 s, 1.5 s). Under load the glide/transitions outlast them, so geometry was read mid-motion.
- Replaced them with `settle()`: polls the view line, the bars, the frame, slim box, dock rects and the count of running finite animations until unchanged three polls running (cap 30 s), and `until()` on the typed value / placeholder.
- First try counted all running animations: never settled (infinite spinners). Now only finite ones.
- The gate's failure output was not kept, so which step failed is unknown; all fixed sleeps that paced a read were removed.
- Checked: alone (14 s), and four copies at once: all pass.

**Not verified**: the exact load of the merge gate that failed (not reproducible here).

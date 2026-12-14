# H12 (structured failure capture): decisions and rules for the agents

Owner, word for word (2026-12-14), after reading the advisor's review: "Okay, I agree with the advisor. Do a separate throwaway branch.
Fix the draft. Then do as much on CI as possible. Ask general purpose agents (not our ck agents) to write as much shit as possible and
then verify what it wrote. Commit and push onto new branch."
The owner agreed with the advisor's review (REVIEWER_NOTES.md), so these are [OWNER, adopting the reviewer's recommendation]:
- D1 when the data file is missing or does not match a failure: fall back to today's text parsing for that failure, and record which
  path each failure took (coordinator-only: in the run folder's record, never in agent-visible output).
- D2 the goal is the accidental-leakage model: message text must never become a frame or a cause. A test that is hostile on purpose is out of scope.
- D3 no silent cuts: record `frames_total` per node and add the cut frames to the omitted count; do not truncate a message in a way that makes it
  fail to match (store length and a hash).
- D4 install route: the listener must be pasteable into `redirect-build.init.gradle` as one block, with no `import` lines (use fully
  qualified names), AND it must also stand alone as a file. The sandbox init file needs it too before the A3/H3 cut-over (note it).
- D5 the FAIL line message keeps coming from the XML.
Everything else in the agents' briefs is the coordinator's proposal, not an owner decision.

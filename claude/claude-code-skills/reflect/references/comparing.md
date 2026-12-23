# Comparing two versions of the plugin

Read before deciding that a change to the plugin made runs cheaper, faster or better. One run of each version
proves little: two runs of the same plan on the same version already differ in spend and in returns, so a single
pair can measure the noise instead of the change. The method below is the one Ponytail's authors used for their benchmark (585 sessions), cut to
what a maintainer can run.

## The method

1. **The same input.** A fixed task the change touches — a plan of a fixture project for `work`, an SRS for
   `plan`, frames for `screen-spec` — in a fresh `git clone` of the fixture for every run, so no run starts from
   another's leftovers. Not a `git worktree` and not the fixture itself: worktrees share the repository's `.git`, with
   the pipeline's working files in it, and measuring the fixture takes in the sessions of its worktrees.
2. **Several runs per version.** At least 3, better 5, for the base (the plugin before the change) and for the
   variant (after). Fewer than 3 and the interval below is not worth reading.
3. **Measure each run alone.** After each run:
   `python3 "${CLAUDE_SKILL_DIR}/scripts/measure.py" <run folder> --alone --input <fixture>@<commit> --progress <its progress.md> --json <runs>/<variant>-<task>-<n>.json`.
   `--alone` leaves out other working trees; `--input` names what the run was given, and is the same for every run of
   a task. The file also records the token weights and whether the journals were read whole, and `compare.py` checks
   all three: an incomplete run is left out, and runs with other inputs or weights are refused («сравнивать нельзя») —
   measure them again with one `measure.py`, its weights follow the price list. Runs of different dates compare.
4. **Compare by median and ratio, with an interval.**

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/compare.py" --metric total --metric session --metric per_accepted_unit \
     --metric first_review_share --task <name> --base <runs>/base-<task>-*.json --variant <runs>/new-<task>-*.json
   ```

   Per task: the median of each version and their ratio; over the tasks: the geometric mean of the ratios with a
   95% interval from a bootstrap over the runs. «Лучше» / «хуже» only when the interval stays on one side of
   1.00; otherwise «разницы не видно» — run more, or accept that the change does not matter. `first_review_share` is
   the exception: a share is often 0, which has no ratio, so it is compared by the difference of the medians in
   percentage points, and the interval has to stay on one side of 0. Another metric with a median of 0 is shown as
   numbers, without a ratio.
5. **Quality first.** A cheaper variant counts only when quality held: `first_review_share` (units accepted at the
   first review, of those whose outcome the progress file records — git alone gives no share) and the task's own
   checks — the tests green, the review's verdict, the eval's assertions — are not worse. A saving bought with more returns is not a saving.

## What to report

The table and the summary `compare.py` prints, the number of runs per version and task, and what the input was.
Say what was not measured (the input tokens of a stage that reads no logs, a task with one run).

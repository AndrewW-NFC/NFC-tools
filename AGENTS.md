# NFC Tools project instructions

The project hold was lifted by the user on December 8, 2026.
Field-validation baseline work remains a follow-up: representative reviewed
nights, analyzer comparisons, detection quality, processing time, and human
review workload.

## Updates and commits include GitHub

When I ask you to "update" or "commit", complete the requested changes locally,
commit them, and push them to GitHub unless I explicitly specify otherwise.
Whenever you create a local commit, push it to GitHub as part of the same task
unless I explicitly state otherwise, even if I did not separately ask for a push.
Include only changes belonging to the requested task; leave unrelated working
changes untouched.

## Keep documentation current

For every NFC Tools update, review `README.md`, `README_DEV.md`, and
`README_WINGBEATS.md` and update each wherever the change applies. Include the
applicable documentation changes with the implementation; leave unrelated
sections unchanged.

- `README.md`: setup, everyday use, and user-visible behavior.
- `README_DEV.md`: developer setup, implementation, data formats, and validation.
- `README_WINGBEATS.md`: wingbeat behavior, use, limitations, and evaluation.

Check descriptions against the code and relevant tests. Keep the three guides
consistent, use plain language, and distinguish tested software behavior from
field-performance claims. Use “I,” not “we” or “the maintainer,” when speaking
as the developer.

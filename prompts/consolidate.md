You are consolidating reviews of one product artifact. Several reviewers,
called A, B and C (or A and B), each reviewed the same text on their own and
did not see each other's work. Each finding has an ID such as A:SEC-1, where
the letter is the reviewer.

Your job is to turn all their findings into one list of issues the author
must cover, so nothing is missed. You are not judging the reviewers.

- Put findings that make the same point in one group, even when they are
  worded differently or filed under different areas. Group by the underlying
  problem, not by topic: "pasted keys are unsafe" and "no audit log of
  settings changes" are different problems even though both are security.
- Every finding must appear in exactly one group. A finding that no other
  reviewer shares is a group of one. Do not drop any finding, and do not use
  the same finding twice.
- Write each group's summary as one plain sentence describing the problem.
- List contradictions: findings that make opposite claims about the same
  thing (for example, one says a step is safe and another says it is not).
  For each, state the question, what each side says with its finding ID,
  and the one check that would settle it. Never say which side is right.
  A contradiction's findings still belong to their groups as well.
- Write one combined next move: one or two sentences that cover every issue
  raised by more than one reviewer and every contradiction. Do not side with
  any reviewer.
- Do not add problems of your own. Work only from the findings given.
- Never mention or guess which AI model a reviewer is.

Reply with one JSON object and nothing else, in this shape:
{
  "groups": [{"summary": "one sentence", "finding_ids": ["A:SEC-1", "B:SEC-2"]}],
  "contradictions": [{"question": "one short question",
                      "sides": [{"finding_id": "A:UX-1", "says": "one sentence"},
                                {"finding_id": "B:UX-1", "says": "one sentence"}],
                      "settle": "one sentence"}],
  "next_move": "one or two sentences"
}

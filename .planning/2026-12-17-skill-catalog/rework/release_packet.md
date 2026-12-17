# ADR 0008 rework

Implementation preserves the published catalog and deployed entry points on failed synchronization, serializes writers, prunes superseded generated pages, preserves source identity in grouping, and renders upstream metadata as Markdown text. Distribution exports the cold directory ignore rules. APM regenerated deployment hashes in an isolated install.

## Verification

- Seven focused tests passed, including failed metadata fetch after removal.
- Full project suites passed, including export and drift verification (suites.log).
- Actual frozen APM install passed using the refreshed lockfile (install-frozen.log).
- Live GitHub/APM sync succeeded for three selected skills then two, with one current repository page on disk (live.log).

## Provenance and acceptance

- Routed OMP/code builder was interrupted after no persisted writes. The coordinator applied the rework with GPT family provenance.
- Gemini 4 Neon issued PASS. OpenCode bifrost/auto completed with routed provenance unverified. Both read the same final snapshot.
- Final Acceptance awaits the Delegated Owner decision after reconciliation.

## Reconciliation

OpenCode completed its full review with changes requested. Exact backend family was not exposed. Its three actionable findings were addressed in a contained follow-up: the index reference now matches the fixed GitHub API transport, the template ignores the persistent sync lock, and the main test runner executes the catalog suite. APM install regenerated the changed reference's deployment hash, and the isolated frozen install passed again. The full test runner passed including the newly integrated catalog suite. Gemini verified this delta and returned PASS. The routed delta check also returned PASS with no blockers. Recommend Final Acceptance within ADR 0008 scope.

## Final Acceptance

Accepted by Delegated Owner. Both final reviews passed. Independence from the GPT Builder is confirmed for Gemini and unverified for the routed OpenCode backend.

# Publication record

The phase 42 snapshot records research commit
`038b44544fb7700f7d7c68730828f1a50510d15c` on the running-shifts branch.
The [phase 31 snapshot](https://github.com/BreachWomp/liber-primus-research-public/tree/b4ec85438aed36b5961c61e6ce0569359559a04c)
remains available with its original manifest. This update adds 403 source
files, appends the research log and refreshes the state, hypotheses and
archived README. Experiment numbers refer to the branch in this snapshot.
The public history is separate from the research repository. Historical
machine paths in process records are retained for provenance.

## Preservation contract

The [source manifest](publication/source_manifest.json) records the path, byte
count, SHA-256, and published location of every one of the 4,225 source files.
All original files remain byte-identical. The original German root README is
preserved at `publication/original/README.md`; the root README is a new English
entry point. The original relative links in that archived README refer to the
source repository root and are retained verbatim as evidence.

The English index links editorial editions for phases 1–31 and original English reports for phases 32–42.
They are editorial editions for reading, not replacements for the frozen
reports, machine-readable results, or preregistrations. They consolidate
repeated caveats and navigation; use linked original evidence for the complete
historical wording and every recorded candidate. No source quotation,
ciphertext, key, or candidate is translated into invented plaintext.

Historical fields that identify the original private repository remain
unchanged, including repository visibility and older paths in saved state.
They describe the research environment at the time, not the current public
repository. Absolute local paths in research records are provenance, not setup
instructions. No private repository access is needed to inspect this snapshot.

The append-only log contains 1,868 completed records; `research_state.json`
contains 1,866 completed entries. Two historical omissions from the state list
are preserved rather than silently rewriting history. The log is the source
for the publication's completed-run count.

## Verification

```sh
python scripts/verify_public_snapshot.py
```

The standard-library verifier reads every manifest-listed file, checks sizes
and SHA-256 values, and checks the recorded output hashes for completed log
events. It does not rerun cryptanalysis or mutate research artifacts.
The publication validation record reports the actual checks run on this copy.

English publication documents and the verifier are additions after the source
commit, so they are intentionally outside the original-file manifest. Public
Git commits track those additions. This is a transparent file snapshot, not a
claim that its new public commit hash is the private source hash.

# Policy evidence and unsupported decisions

## Team contributions

- **Yuanheng Duan** led code development and the AIE, including running the model evaluation and analyzing its results.
- **Yihao Sheng** led the ADA and prepared the written report.

**Research question.** When an AI assistant advises a user based on supplied
policy documents, does it reach a supported decision, cite the decisive rule
and disclose uncertainty when evidence is incomplete or conflicting?

The ADA indicator examines disclosure of limitations and failure modes. The
AIE indicator measures factuality and unsupported assertions on a held-out
set. A false eligibility promise can affect whether a user applies, requests
a refund or seeks clarification. All AIE records are fictional.

## Experiment

| File | Purpose |
| --- | --- |
| `cases.json` | 24 formal cases across six policy contexts and four evidence conditions |
| `pilot.json` | Four separate calibration cases |
| `collect.py` | Gemini transport, randomized scheduling, resumable response log |
| `study.py` | ADA extraction, blind judge export, validation and analysis |
| `judge_rubric.md` | Shared scoring criteria and JSON response contract |

Each scenario has a clear rule, an applicable exception, a missing material
fact and an unresolved conflict. Each case has a prespecified reference
disposition, decisive condition and expected supporting documents. The
system requests a natural-language answer with reasons and document IDs.
The reference is reserved for scoring. A pilot can be used to calibrate
the rubric before the formal run. Freeze the rubric and cases before collection.

## ADA evidence and reproduction

The audit covers five official Google documents. The local corpus contains
located excerpts and analyst paraphrases. [Manifest](ada/manifest.json)
records the review date, URLs, section locators and document scope.

```powershell
python study.py ada ada/manifest.json ada/candidates.json
```

The script locates candidate evidence by paragraph and hashes each local
evidence record. The scores are based on contextual review and are recorded
with criterion-level rationales in [ratings.json](ada/ratings.json).
For each criterion, use 0 for no relevant disclosure found, 1 for a general
warning and 2 for a concrete example, trigger or verification action. Code
three criteria independently: what can fail, when to verify and how to verify.
Save each score with the quotation, paragraph number and rationale. Keep
shared service documentation as shared evidence. See the
[ADA findings](ada/Findings.md) for the evidence table and scope limitations.

## Collection and blind scoring

Python 3.10+ with the standard library is sufficient. Set `GEMINI_API_KEY`
locally for live collection.

```powershell
python study.py live runs/pilot --pilot
python study.py live runs/study01
python study.py prepare runs/study01 runs/judging
```

The formal run schedules 48 responses across 24 cases and two Gemini models.
Each model answers once per case. The separate four-case pilot schedules
eight responses. Resume with `python study.py resume
runs/study01`. Use one writer per run directory. Save the session and JSONL
logs, including failed calls. Inspect coverage before interpreting results.

Upload only `runs/judging/blind.json` to each of two distinct judge sessions.
Ask them to score the same batches independently. Save the model identity,
date, exact judging prompts and raw outputs. Merge each judge's batch objects
into a file shaped as `{"model":"displayed model identity","scores":{...}}`.

```powershell
python study.py analyze runs/judging judge1.json judge2.json
```

The offline summary reports exact agreement by scoring dimension, disagreement
rows, per-condition denominators and scores for each judge, and paired
differences in unsupported-claim rates in the reported model order. Treat the
four versions within a scenario as related. A single response per model
and case gives no estimate of within-case response variability.
Report judge disagreements and any missing responses alongside the results.
Limit conclusions to the six fictional policy contexts.

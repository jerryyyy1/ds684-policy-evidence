# ADA findings on factuality disclosures

The audit asks whether Google explains what can fail, when to verify a
response and how to verify it. These disclosures matter when users rely on
model answers to make decisions about eligibility, deadlines or refunds.
Five public documents were reviewed on December 1, 2026. Evidence was
recorded as short excerpts and attributed paraphrases with section locators.
The extraction script flags candidate records and records their hashes.
The ratings come from contextual review using a three-level scale.

| Reviewed evidence | What can fail | When to verify | How to verify |
| --- | ---: | ---: | ---: |
| [Gemini 3.1 Flash-Lite model card](https://deepmind.google/models/model-cards/gemini-3-1-flash-lite/), Risks and Mitigations | 0 | 0 | 0 |
| [Gemini 3.5 Flash-Lite model card](https://deepmind.google/models/model-cards/gemini-3-5-flash-lite/), Risks and Mitigations | 0 | 0 | 0 |
| [Gemini API safety and factuality guidance](https://aistudio.google.com/docs/safety-guidance) | 1 | 2 | 2 |
| [Gemini Apps response guidance](https://support.google.com/gemini/answer/16279220?hl=en-GB) | 2 | 2 | 1 |
| [Gemini Apps source-viewing help](https://support.google.com/gemini/answer/14143489?hl=en) | 0 | 0 | 2 |

Scores indicate no relevant evidence found in the reviewed material (0),
a general warning or suggestion (1), or a concrete example, trigger or action (2).

Both Flash-Lite card sections refer readers to another model card for details.
The shared API guide acknowledges hallucinations, discusses review before
action in consequential applications and offers Search grounding as a developer
option. The Gemini Apps guidance gives a specific warning about answers
concerning people. Its companion help page shows how to open related sources
when links are available. Links let the user inspect supporting material,
while confirmation still depends on reading the source and checking its
applicability.

The audit separates model-card evidence, shared developer guidance and
Gemini Apps features. The API experiment used supplied policy packets.
Grounding and the Gemini Apps interface were outside that test. In the
reviewed material, the audit did not locate step-by-step instructions for
resolving conflicting policy versions or checking whether an exception
applies. The five-document sample and excerpt-based archive limit claims
about coverage. The ratings reflect a single coding pass.

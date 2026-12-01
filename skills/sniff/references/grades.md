# Evidence grades

Every principle in the library carries one grade. The grade says how far the evidence can be trusted for a real
product, so it decides how sniff may use the principle. Grades are set by this rule, not by how familiar a
principle is.

| Grade | The evidence | How sniff may use it |
| --- | --- | --- |
| **A** | It holds **in the field** (real products, services or policies, usually randomised field trials or a field meta-analysis), it has been replicated independently, and no major failed replication stands against it. | Recommend it as a change, still with a way to test it. |
| **B** | It is replicated in **lab or online experiments** (at least two independent studies, or a meta-analysis), but field evidence is thin, mixed or missing. Established usability heuristics backed by usability studies sit here too. | Recommend it with "test it first". |
| **C** | It rests on **one study**, or a replication **failed or is disputed**, or a meta-analysis found an average effect **near zero**. | Suggest it **only as a test**, never as a rule, and say why it is weak. |

## Rules that settle edge cases

- **A field effect that is real but small is still A**, and the entry says it is small. Field effects are usually
  much smaller than published lab effects: across 126 trials run by two government nudge units the average effect
  was 1.4 percentage points, against 8.7 in academic papers (DellaVigna & Linos, *Econometrica*, 2022). So sniff
  says "may help, test it", never "increases conversion".
- **When strong and weak findings disagree, take the weaker grade** and name the disagreement in the entry.
- **A grade belongs to the claim, not the name.** "Loss framing makes messages more persuasive" and "people weigh
  losses more than gains" are different claims with different evidence; the entry states which claim it grades.
- **No source, no grade.** A principle with no checkable source is not in the library. It goes in its category's
  "Considered and cut" list with the reason.
- **Unsure between two grades: the lower one.**

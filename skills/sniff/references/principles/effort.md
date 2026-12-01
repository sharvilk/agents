# Effort & usability

How hard a screen makes it to do the thing: steps, fields, mental load, targets, errors, waiting and wording.

### Application friction and hands-on help

- **Mechanism:** Every extra form, field or confusing step is a place where a willing person gives up, and the loss is bigger when the task is unfamiliar or the payoff is later. Taking the work off the person (doing it with them, or for them) can matter more than telling them it is worth doing.
- **Use for:** forms, onboarding and signup, checkout, donation and giving, settings/permissions/consent.
- **Honest use:** Count the steps and fields between intent and done, and remove or pre-fill anything the product already knows. Where the task is complex, offer real help (a guided flow, a person, a chat) and not only more information.
- **Misuse:** Using the same knowledge in reverse: keeping the path to a refund, cancellation or opt-out long while the path to sign up is short.
- **Evidence:** A: for the narrow claim that streamlined, hands-on help completing a form raises completion, in two randomised field experiments. In the first, low-income families got immediate help filling in a financial-aid form; high school seniors whose parents were helped were 8 percentage points more likely to have finished two years of college (28% to 36%), while a group given aid information with no help saw no improvement. In the second, about 30,000 older adults likely to qualify for a food-benefit programme were split three ways; nine-month enrolment was 6% with no contact, 11% with information only and 18% with information plus help applying. Both interventions were personal assistance, so they do not show how much a smaller design change (fewer fields, pre-fill) would add on its own.
- **Sources:**
  - Bettinger, E. P., Long, B. T., Oreopoulos, P., & Sanbonmatsu, L. (2012). The Role of Application Assistance and Information in College Decisions: Results from the H&R Block FAFSA Experiment. *The Quarterly Journal of Economics*, 127(3), 1205-1242. DOI: 10.1093/qje/qjs017
  - Finkelstein, A., & Notowidigdo, M. J. (2019). Take-Up and Targeting: Experimental Evidence from SNAP. *The Quarterly Journal of Economics*, 134(3), 1505-1556. DOI: 10.1093/qje/qjz013

### Sludge

- **Mechanism:** Sludge is friction that serves the organisation and not the user: needless paperwork, waiting, confusing rules or hard-to-find controls. Unlike a nudge, it makes a choice costlier without adding anything the person wants.
- **Use for:** cancellation and retention, forms, settings/permissions/consent, checkout.
- **Honest use:** Audit your own flows by listing the steps, time and documents each task asks for, then ask what each one buys the user. Keep friction only where it protects them (a confirm on an irreversible action) and make leaving as easy as joining.
- **Misuse:** The named dark patterns: a cancellation that needs a phone call, buried or repeated "are you sure" screens, hidden opt-outs, pre-ticked extras, and wording that shames the exit.
- **Evidence:** C: the concept and the audit method are argued in two short, well-known papers and the idea is widely used, but neither is an effect estimate. The nearest direct test is one online experiment in which aggressive dark-pattern versions of a data-protection offer were accepted several times as often as a plain version, and people on the aggressive version reported more anger afterwards. The size of harm from a specific friction depends on the case; the friction entry above holds the field evidence that effort changes completion.
- **Sources:**
  - Thaler, R. H. (2018). Nudge, not sludge. *Science*, 361(6401), 431. DOI: 10.1126/science.aau9241
  - Sunstein, C. R. (2020). Sludge Audits. *Behavioural Public Policy*, 6(4), 654-673. DOI: 10.1017/bpp.2019.32
  - Luguri, J., & Strahilevitz, L. J. (2021). Shining a Light on Dark Patterns. *Journal of Legal Analysis*, 13(1), 43-109. DOI: 10.1093/jla/laaa006

### Cognitive load and chunking

- **Mechanism:** People hold only a handful of items in mind at once, so a screen that asks them to track many things, or explains in an order that forces juggling, slows them and raises errors. Grouping related items into a few meaningful chunks lets them cope with more.
- **Use for:** forms, onboarding and signup, pricing and plans, checkout, content and feeds.
- **Honest use:** Group fields by topic, show one decision at a time, keep the thing being decided and the information needed for it on the same screen, and cut text that does not help the current step.
- **Misuse:** Overloading on purpose so the person stops checking: dense terms next to a big friendly button, or so many plan details that comparison is impractical.
- **Evidence:** B: replicated in lab and classroom studies of learning and memory; there is little direct field evidence that reducing load changes conversion. The exact limit is debated (a classic estimate of about seven items has been revised down to about four chunks by later reviews), so treat the number as a guide and not a rule.
- **Sources:**
  - Sweller, J. (1988). Cognitive Load During Problem Solving: Effects on Learning. *Cognitive Science*, 12(2), 257-285. DOI: 10.1207/s15516709cog1202_4
  - Cowan, N. (2001). The magical number 4 in short-term memory: A reconsideration of mental storage capacity. *Behavioral and Brain Sciences*, 24(1), 87-114. DOI: 10.1017/s0140525x01003922
  - Gobet, F., Lane, P., Croker, S., Cheng, P., Jones, G., Oliver, I., & Pine, J. (2001). Chunking mechanisms in human learning. *Trends in Cognitive Sciences*, 5(6), 236-243. DOI: 10.1016/s1364-6613(00)01662-4

### Fitts's law

- **Mechanism:** The time to reach a target by pointing or tapping grows with how far away it is and shrinks as it gets bigger. Small, far or crowded controls are slower and easier to miss.
- **Use for:** checkout, forms, onboarding and signup, reminders/push/email, settings/permissions/consent.
- **Honest use:** Make the main action large and near where the thumb or cursor already is, give tap targets room, and keep destructive actions away from frequent ones.
- **Misuse:** Tiny, low-contrast "close" or "no thanks" targets, or an exit that moves, so accidental taps land on the sponsor's option.
- **Evidence:** B: the relationship has been reproduced in many lab studies of pointing for decades and a review covers its use in interface design; it describes speed and accuracy, not whether someone chooses to act, and field evidence on conversion is thin.
- **Sources:**
  - Fitts, P. M. (1954). The information capacity of the human motor system in controlling the amplitude of movement. *Journal of Experimental Psychology*, 47(6), 381-391. DOI: 10.1037/h0055392
  - MacKenzie, I. S. (1992). Fitts' Law as a Research and Design Tool in Human-Computer Interaction. *Human-Computer Interaction*, 7(1), 91-139. DOI: 10.1207/s15327051hci0701_3

### Hick-Hyman law

- **Mechanism:** In simple tasks, the time to pick the right response rises steadily with the number of equally likely options, roughly with each doubling adding a fixed delay. More choices cost thinking time even before any worry about regret.
- **Use for:** onboarding and signup, settings/permissions/consent, content and feeds, pricing and plans.
- **Honest use:** Shorten menus by grouping, ordering by likelihood and hiding rarely used items, so the common path has few decisions.
- **Misuse:** Rarely misused. A crowded list that buries the cheaper or opt-out choice is the nearest case.
- **Evidence:** B: found in classic lab reaction-time experiments and examined for interface use, but it was built on simple stimulus-response tasks. How far it carries to real menus, where people scan familiar or sorted lists, is less settled, and it is a different claim from the effect of option count on whether people choose at all.
- **Sources:**
  - Hick, W. E. (1952). On the Rate of Gain of Information. *Quarterly Journal of Experimental Psychology*, 4(1), 11-26. DOI: 10.1080/17470215208416600
  - Hyman, R. (1953). Stimulus information as a determinant of reaction time. *Journal of Experimental Psychology*, 45(3), 188-196. DOI: 10.1037/h0056940
  - Seow, S. (2005). Information Theoretic Models of HCI: A Comparison of the Hick-Hyman Law and Fitts' Law. *Human-Computer Interaction*, 20(3), 315-352. DOI: 10.1207/s15327051hci2003_3

### Recognition over recall

- **Mechanism:** It is easier to pick something you can see than to remember it and type it. Interfaces that show options, recent items and examples ask less of memory than ones that need the person to know the name or format.
- **Use for:** forms, settings/permissions/consent, onboarding and signup, checkout, content and feeds.
- **Honest use:** Offer pickers, suggestions, saved choices and visible examples of the expected format; show prior choices on a review screen instead of asking people to remember them.
- **Misuse:** Rarely misused.
- **Evidence:** B: an established usability heuristic derived from an analysis of several hundred real usability problems and carried through later practice. It is not individually tested as a driver of conversion, and recognition's advantage over recall is itself a long-standing finding in memory research.
- **Sources:**
  - Nielsen, J. (1994). Enhancing the explanatory power of usability heuristics. *Proceedings of the SIGCHI Conference on Human Factors in Computing Systems*, 152-158. DOI: 10.1145/191666.191729
  - Nielsen, J., & Molich, R. (1990). Heuristic evaluation of user interfaces. *Proceedings of the SIGCHI conference on Human factors in computing systems Empowering people - CHI '90*, 249-256. DOI: 10.1145/97243.97281

### Error prevention and undo

- **Mechanism:** People slip even when they know what to do. Designs that make errors hard to make, flag them early and allow reversal keep a mistake from becoming a lost purchase, a lost document or a lost customer.
- **Use for:** forms, checkout, settings/permissions/consent, donation and giving, cancellation and retention.
- **Honest use:** Validate as people type, say how to fix the problem in plain words, confirm only irreversible steps, and offer undo or a grace period for the rest.
- **Misuse:** Making reversal hard on purpose (no undo on a charge, a refund window that is hard to find) or using "are you sure?" prompts as obstacles to leaving and not as protection from slips.
- **Evidence:** B: an established usability heuristic from the same analysis of real usability problems as the others in this family, supported by decades of usability testing. Specific effects on completion depend on the flow and are not separately quantified in these sources.
- **Sources:**
  - Nielsen, J. (1994). Enhancing the explanatory power of usability heuristics. *Proceedings of the SIGCHI Conference on Human Factors in Computing Systems*, 152-158. DOI: 10.1145/191666.191729
  - Nielsen, J., & Molich, R. (1990). Heuristic evaluation of user interfaces. *Proceedings of the SIGCHI conference on Human factors in computing systems Empowering people - CHI '90*, 249-256. DOI: 10.1145/97243.97281

### Visibility of system status

- **Mechanism:** When people cannot tell whether something worked, is working or has failed, they retry, abandon or lose trust. Feedback within a moment, and a believable sense of progress during longer waits, keeps them in the flow.
- **Use for:** checkout, forms, onboarding and signup, donation and giving, reminders/push/email.
- **Honest use:** Acknowledge every tap at once, show real progress or what is happening during waits, and confirm clearly when a payment or save has gone through, with what happens next.
- **Misuse:** Fake progress: a bar or "scanning..." animation that does not reflect any work, or a countdown and "only 2 left" tied to nothing, used to create urgency or false effort.
- **Evidence:** B: a usability heuristic from the same family, plus lab studies on waiting. In one, how long web users would tolerate waiting was measured in an experiment; in another, the animation of a progress bar changed how long a wait felt, which is why it can be gamed. Neither shows that visible status raises conversion on its own.
- **Sources:**
  - Nielsen, J. (1994). Enhancing the explanatory power of usability heuristics. *Proceedings of the SIGCHI Conference on Human Factors in Computing Systems*, 152-158. DOI: 10.1145/191666.191729
  - Nah, F. F. (2004). A study on tolerable waiting time: how long are Web users willing to wait? *Behaviour & Information Technology*, 23(3), 153-163. DOI: 10.1080/01449290410001669914
  - Harrison, C., Yeo, Z., & Hudson, S. E. (2010). Faster progress bars. *Proceedings of the SIGCHI Conference on Human Factors in Computing Systems*, 1545-1548. DOI: 10.1145/1753326.1753556

### Plain language and processing fluency

- **Mechanism:** Text that is easy to read feels more trustworthy, more familiar and easier to act on, and needless long words make the writer look less capable. Simplifying wording and layout also reduces the confusion that stops people from acting.
- **Use for:** pricing and plans, forms, settings/permissions/consent, donation and giving, reminders/push/email, onboarding and signup.
- **Honest use:** Short sentences, everyday words, one idea per line, and the real cost and terms in the same plain voice as the benefits. Test with someone who has not seen the screen.
- **Misuse:** Plain, friendly wording on the benefit but dense legalese for the cost; or relying on the ease of familiar, repeated phrasing to make weak or false claims feel true.
- **Evidence:** B: the link between ease of processing and judgements of truth, liking and confidence is replicated across many lab studies and reviewed; unnecessarily complex words lowering the writer's rating is shown across several studies in a single paper. Field evidence is thin: in a randomised mailing to tax filers who had not claimed a benefit, simplifying the notice (alongside making the benefit more prominent) led to substantial extra claiming, but the two changes were bundled and other tested changes did not help. I found no field trial that isolates plain language alone.
- **Sources:**
  - Alter, A. L., & Oppenheimer, D. M. (2009). Uniting the Tribes of Fluency to Form a Metacognitive Nation. *Personality and Social Psychology Review*, 13(3), 219-235. DOI: 10.1177/1088868309341564
  - Oppenheimer, D. M. (2006). Consequences of erudite vernacular utilized irrespective of necessity: problems with using long words needlessly. *Applied Cognitive Psychology*, 20(2), 139-156. DOI: 10.1002/acp.1178
  - Bhargava, S., & Manoli, D. (2015). Psychological Frictions and the Incomplete Take-Up of Social Benefits: Evidence from an IRS Field Experiment. *American Economic Review*, 105(11), 3489-3529. DOI: 10.1257/aer.20121493

## Considered and cut

- **Progressive disclosure** (showing detail only when asked): no peer-reviewed experiment of it was found; the usual references are practitioner articles. Its mechanism is covered by cognitive load and chunking, so the idea stays in sniff's advice without being graded here as its own principle.
- **Miller's seven plus or minus two** as a separate entry: a duplicate of cognitive load and chunking, and the figure itself has been revised down by later work.
- **Hard-to-read instructions make a task seem harder** (Song & Schwarz, 2008): one lab study as far as I checked, and I did not verify its replication record, so it is not used.
- **Multi-step versus single-page forms and checkout:** results are mixed and depend on context; no source that settles it was found.
- **Response-time thresholds (0.1, 1 and 10 seconds):** widely quoted, but no checkable scholarly source was found; the waiting-time evidence is under visibility of system status.

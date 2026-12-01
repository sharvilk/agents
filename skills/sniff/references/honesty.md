# Honesty reference

Every tactic sniff suggests or finds must pass four checks. A tactic that fails is REJECTED, ADJUSTED to an honest
version, or FLAGGED. Legal notes below are orientation for a one-line flag, never legal advice.

## 1. The four checks

The checks apply Richard Thaler's three rules for nudging: it should be transparent and never misleading; it should be
as easy as possible to opt out, ideally one click; and there should be good reason to believe the behaviour improves
the welfare of the people nudged (wording checked at the source in section 6). Check 3 (showable) is the practical
test of the first rule. Check 4 (good for them) is the third rule.

| Check | Passes | Fails |
|---|---|---|
| 1. TRUE? | Every number, claim and status shown is real, current and representative: true of the whole audience, and a reference price people actually paid | A figure, deadline, count or quote that is invented, stale, true only by accident, or true only of a hand-picked slice; a "was" price nobody paid |
| 2. EASY TO REFUSE? | Extras start unticked; leaving takes no materially more effort than joining (one honest confirmation, or an honest alternative such as a pause or a real discount, is fine); "no" is worded neutrally | Pre-ticked paid extra; cancel hidden behind a call, a chat or a maze of screens; decline text that shames |
| 3. SHOWABLE? | You could say "we show this because..." on the page and the person would shrug or agree | The tactic only works if the person does not notice it |
| 4. GOOD FOR THEM? | The nudged action helps the person, and the person would likely thank you later | It lifts the metric while costing the person money, time, sleep or peace |

Examples:
- TRUE. Pass: "Offer ends 30 Nov" where the price really returns to normal on 1 Dec. Fail: a timer that resets on reload.
- EASY TO REFUSE. Pass: a trial that says the price and date, and cancels in two taps from settings. Fail: a trial
  that needs an email to support to stop.
- SHOWABLE. Pass: "Most people on your plan choose monthly" when the data says so. Fail: placing the cheapest plan
  in grey so it looks disabled.
- GOOD FOR THEM. Pass: a reminder to finish a half-completed donation the person started. Fail: a streak-loss alert
  at midnight designed to cause anxiety so they open the app.

A tactic can pass check 3 and still fail check 4. Run all four.

## 2. What sniff does with each outcome

| Outcome | When | What sniff writes |
|---|---|---|
| REJECT | Fails check 1 or 2 outright, or fails 3 or 4 with no honest form | Name the tactic and the check it failed ("rejected: fails TRUE, the count is invented"). |
| ADJUST | The goal is fine, the method is not | Give the honest version that does the same job. |
| FLAG | Unsure whether it passes | Say what would settle it: a data query, a policy owner's answer, the real end date, a legal read. |

Honest versions that do the same job:
- Fake countdown -> a real deadline with its real date, or no deadline.
- Fake low stock -> the true count, shown only when the true count is low; otherwise say nothing.
- Fake "12 people viewing" -> a real aggregate ("1,200 joined this week") with its time window, or drop it.
- Fabricated testimonial -> a real, consented quote with its source, or a plain description of what the product does.
- Confirmshaming ("No, I hate saving money") -> two equal buttons: "Add" and "Not now".
- Pre-ticked add-on -> unticked box with the price beside it.
- Hidden renewal -> price, period and next charge date next to the button, plus a reminder before it renews.
- Nagging prompt -> ask once at a useful moment, honour "not now" with a long quiet period, and offer "don't ask again".
- Hard-to-cancel flow -> one confirmation screen; a pause or a real discount may be offered once, with "Cancel" as
  plain and as prominent as "Stay". That honest save offer passes all four checks.

CREATE work: a rejected tactic never appears in the design, not even as an option or a placeholder. If the user insists
on one, sniff explains the risk in a sentence (which check, which harm, which legal exposure if any), offers the honest
version, and designs that. sniff does not build the rejected version, and does not hide that it declined.

REVIEW work: every tactic found ends up either as a fix or in the Rejected list, with its outcome. Do not soften a
REJECT into a FLAG to be polite.

## 3. Sensitive audiences

Sensitive status is a gate that makes the rules stricter. It must be earned, not assumed.

Basis: the UK Financial Conduct Authority's guidance on the fair treatment of vulnerable customers (FG21/1) treats
vulnerability as a spectrum of risk of harm, raised by characteristics in four areas: health, life events, resilience
(low capacity to cope with financial or emotional shocks) and capability (such as low literacy or numeracy). It also
says anyone can become vulnerable, and that firms should design products and communications with this in mind.
sniff borrows the framework, not the financial-services scope.

Rule. An audience is SENSITIVE when at least one of these is true, and sniff names which:
1. The design targets, or mostly reaches, people in a vulnerable state: money trouble, illness, grief, addiction
   recovery, children, or a crisis.
2. The design asks for money through an emotional or faith appeal, or for medical costs or care: a donation page
   that pleads, faith-based giving, a crowdfund for treatment. A neutral payment form is not sensitive by itself.

An audience is NOT sensitive just because the topic touches wellbeing. A general meditation, sleep, fitness or
journaling app is not sensitive. It becomes sensitive only if its flow targets a vulnerable state (for example,
"coping with a recent bereavement") or asks for money through an emotional appeal.

To decide, state the evidence in one line: who the screen is for, and which condition it meets. When the evidence is
missing: if children, donations, illness or a crisis are plausibly involved, treat the audience as sensitive for
now and say that you assumed it; otherwise treat it as not sensitive and say so. Only in this case, when the
evidence is missing, add a Flag: "need to know who this reaches". When the page or brief makes the audience clear,
add no such flag.

When SENSITIVE:
- Urgency, scarcity, guilt and fear framing are off, unless the claim is real and necessary (a genuine
  safety deadline, for example). Say why it is necessary.
- Defaults favour the cautious option: the smaller amount, the one-time gift, the free tier, the longer reminder gap.
- Recurring payments are never pre-selected. A recurring option may be offered, equal in weight to one-time.
- Decline wording is plain and kind. No streaks, no loss framing, no appeals that use someone's pain to close a sale.

## 4. Dark-pattern families to look for

Families follow Mathur et al. (2019), who grouped patterns into categories such as sneaking, urgency, misdirection,
social proof, scarcity, obstruction and forced action, and Gray et al. (2018), whose five strategies are nagging,
obstruction, sneaking, interface interference and forced action. sniff merges both.

| Family | What it looks like on a page or in a message | Fails |
|---|---|---|
| Sneaking: hidden costs | Fees, tax or shipping appear only at the last step | 1, 3 |
| Sneaking: sneak into basket | An insurance, donation or extra is added without the person choosing it | 2, 3 |
| Sneaking: hidden subscription | A one-off purchase or free trial quietly becomes a recurring charge | 1, 2, 3 |
| Urgency: fake countdown | A timer that restarts, or a "sale ends tonight" that never ends | 1 |
| Scarcity: fake low stock | "Only 2 left" with no stock data behind it | 1 |
| Scarcity: fake high demand | "14 people are looking at this" generated at random | 1 |
| Social proof: fake activity | Invented "Priya just bought this" toasts | 1 |
| Social proof: fake testimonials | Made-up names, stock photos, or paid reviews shown as organic | 1 |
| Misdirection: confirmshaming | Decline text that insults or guilts ("No thanks, I don't care about my family") | 2, 4 |
| Misdirection: visual interference | The wanted action is bright, the refusal is faint, tiny or styled as disabled | 2, 3 |
| Misdirection: trick questions | Double negatives, or a checkbox whose meaning is reversed | 1, 2, 3 |
| Obstruction: hard to cancel | Cancel needs a phone call, a chat, or a hunt through menus | 2, 4 |
| Obstruction: roach motel | Joining takes one click and leaving takes many | 2, 4 |
| Forced action: forced enrolment | An account, newsletter or marketing consent is required to finish something unrelated | 2, 4 |
| Forced action: forced continuity | A trial ends in a charge with no warning or reminder | 1, 2 |
| Nagging | Repeated prompts or notifications that ignore "not now" | 2, 4 |
| Interface interference: preselection | A paid extra, a recurring gift or a consent is ticked by default | 2 |
| Urgency: artificial recurring deadline | A "sale ends Sunday" that restarts every week, so the deadline is real but meaningless | 1, 3 |
| Pricing: fake reference price | "Was $199, now $99" when $199 was never really charged | 1 |
| Social proof: cherry-picked | "Most people choose Annual" true only of a chosen segment or period | 1, 3 |
| Choice: steering decoy | A plan added only to be worse, so a pricier plan looks like the obvious pick | 3 |
| Attention trap | Autoplay, endless scroll or unpredictable rewards built to keep people going past what they want | 4 |

## 5. Legal flags

The skill shows these as one line only: "may break consumer law in X; check with legal". Never cite article text to the
user as advice. Flag only rows whose status is in force; for a rule not yet in force, or vacated, write "upcoming, not
yet binding" or leave it out. If the Checked date below is more than six months old, say so in the flag. Status checked 25 Nov 2026 unless noted. "Not fetched" means the primary text was not read when this
file was written; the status rests on the source named.

| Where | What the rule bans or requires | Status and source | Checked |
|---|---|---|---|
| EU | Consumer Rights Directive Art. 22: express consent before any payment beyond the main price; consent inferred from default options the consumer must untick is invalid and the extra payment is refundable | In force since June 2014. https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32011L0083 (current consolidated text not confirmed) | 2026-11-25 |
| EU | Unfair Commercial Practices Directive 2005/29/EC: bans misleading and aggressive practices, including false limited-time claims | In force. Primary text not fetched. The Commission proposed on 11 Nov 2026 a Digital Fairness Act regulation to replace it, with a dark-pattern ban; it is only a proposal, with no adoption date. https://commission.europa.eu/law/law-topic/consumer-protection-law/review-eu-consumer-law_en (via search summary) | 2026-11-25 |
| EU | Digital Services Act Art. 25: online platforms must not design interfaces that deceive or manipulate users; does not apply to practices already covered by the UCPD or GDPR | In force. https://eur-lex.europa.eu/eli/reg/2022/2065/oj/eng | 2026-11-25 |
| US | ROSCA (15 U.S.C. 8401-8405): clear disclosure of terms before billing, express informed consent, and a simple cancel for online negative-option sales | In force; the FTC enforces it. Statute text not fetched. Example of enforcement: Amazon Prime settlement, 25 Sep 2025, $2.5bn total. https://www.zwillgen.com/ftc-state-ag/multi-billion-dollar-amazon-auto-renewal-settlement-importance-subscription-compliance/ | 2026-11-25 |
| US | FTC 2024 "click-to-cancel" amended Negative Option Rule | VACATED by the Eighth Circuit on 8 Jul 2025 on procedural grounds, before it took effect. Not in force. The FTC issued a new advance notice of proposed rulemaking, published 13 Mar 2026 (comments closed 13 Apr 2026). I found no later proposed rule. https://www.govinfo.gov/content/pkg/FR-2026-03-13/html/2026-04952.htm | 2026-11-25 |
| US | FTC staff report "Bringing Dark Patterns to Light" (Sep 2022): names tactics the FTC treats as deceptive under the FTC Act | A staff report, not a rule. https://www.ftc.gov/reports/bringing-dark-patterns-light | 2026-11-25 |
| US (California) | Automatic Renewal Law, Bus. & Prof. Code 17600 et seq., as amended by AB 2863: express consent, clear terms, easy cancel, annual reminders, free-to-pay trials covered | Amendments effective 1 Jul 2025. Statute text not fetched; from law-firm summaries. https://dwt.com/insights/2024/10/ab-2863-updates-california-automatic-renewal-law | 2026-11-25 |
| UK | DMCC Act 2024 subscription contract rules (cooling-off windows, reminders, easy exit) | NOT yet in force. The government's April 2026 response targets spring 2027, after earlier slips; secondary legislation still needed. https://www.lewissilkin.com/en/insights/2026/04/02/consumer-law-update-subscriptions-regime-delayed-again-to-spring-2027-102mops | 2026-11-25 |
| UK | DMCC Act 2024 consumer protection (fake urgency, drip pricing, pre-ticked extras) with CMA direct fining power | In force since April 2025. On 16 Oct 2026 the CMA fined Wayfair 4.8m GBP (fake "Daily Deals" and 24-hour "Flash Deals") and Appliances Direct 1.2m GBP (recurring pop-up codes, automatic opt-ins to paid extras). Source is law-firm commentary; the CMA's own decision notices were not read. https://www.lewissilkin.com/insights/2026/10/16/deal-or-no-deal-cma-fines-three-more-companies-using-its-new-consumer-powers-102o5m6 | 2026-11-25 |

Not verified when written: the exact in-force date of the UK consumer-protection provisions (April 2025); the exact
scope of the California subsections; whether any FTC proposed rule followed the 2026 notice.

## 6. Sources

Checked this session:
- Thaler's three rules for nudging, reprinted at The Living Library: https://thelivinglib.org/?p=16357 (wording
  confirmed: transparent and never misleading; as easy as possible to opt out, preferably one click; good reason to
  believe it improves welfare).
- FCA, Guidance for firms on the fair treatment of vulnerable customers, FG21/1, published 23 Feb 2021 (page updated
  22 Jul 2026): https://www.fca.org.uk/publications/finalised-guidance/guidance-firms-fair-treatment-vulnerable-customers
  Confirmed. The page calls health, life events, resilience and capability "characteristics" of vulnerability.
- Mathur, Acar, Friedman, Lucherini, Mayer, Chetty, Narayanan, "Dark Patterns at Scale: Findings from a Crawl of 11K
  Shopping Websites", Proc. ACM HCI (CSCW) 2019. DOI 10.1145/3359183, Crossref title and year 2019 confirmed.
  Preprint arXiv 1907.07032 confirmed on arXiv (title matches, submitted 16 Jul 2019). Crossref has no record for the
  arXiv DOI form; use the arXiv ID.
- Gray, Kou, Battles, Hoggatt, Toombs, "The Dark (Patterns) Side of UX Design", CHI 2018. DOI
  10.1145/3173574.3174108, Crossref title and year 2018 confirmed.
- Legal sources are the URLs in section 5.

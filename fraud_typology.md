# Fraud Typology — Chinese American Elder & Community Fraud Dataset

**Purpose.** Authoritative, citation-grounded research foundation for the `chinese-american-elder-fraud-qa` dataset. Every fraud sub_type in Appendix B of `implementation_plan.md` traces back to a specific published source here. This document will be cited verbatim in the Day 7 dataset card (§10, item 2: "Grounding in reported fraud patterns").

**Compiled.** 2026-04-16 (Day 1 deliverable).
**Scope.** First-generation Chinese-American elders and adult-child caregivers. International-student-specific sources are noted but reserved for v2.

---

## 0. Headline numbers (for the card's opening)

These are the statistics the dataset card should lead with. They establish that the problem is large, growing, and demographically specific.

- **$4.885 billion** in reported losses by victims aged 60+ in 2024 — a **43% year-over-year increase**. 147,127 complaints filed with FBI IC3. [IC3 2024 Annual Report]
- **$4.9 billion** in elder losses (AARP restatement of the same IC3 figure); **average loss of $83,000 per elder victim** reporting a loss in 2024. [AARP / FBI]
- **Chinese consulate / law-enforcement impersonation losses alone: >$40 million over 14 months** (Dec 2017–Feb 2019), 350+ complaints, **average $164,000 per reporting victim** — and this is only the slice reported to IC3. [IC3 PSA 190328]
- Health-insurance-impersonation scam targeting Chinese speakers: **FBI issued a dedicated PSA in November 2025** (PSA251113) because the pattern is now persistent and structured enough to warrant a standalone alert. [IC3 PSA 251113]
- SFPD blessing-scam cases Nov 2024–Jan 2025: **7 documented cases, ~$374,000 stolen**, individual incidents ranging from **$7,000 to $91,000**. All Chinatown elders. [SFPD bulletin 25-004]
- Pig-butchering — the U.S. Treasury traced **>$75 billion** moving from victim wallets to crypto exchanges 2020–early 2024. The 2024 IC3 report attributes **$5.8 billion** in single-year crypto-investment fraud losses, of which pig-butchering is the dominant share. Many operations run by overseas Chinese criminal syndicates targeting Chinese communities first. [University of Texas; IC3 2024]

---

## 0.5 Quick-reference: sub_type → cultural lever → reasoning tag

Use this table during Day 2 row authoring. Cultural levers go in the `cultural_lever` column; reasoning tags go in the `reasoning_tag` column. Do not cross-contaminate.

| Sub_type | Primary cultural lever(s) | Secondary lever | Primary reasoning tag(s) |
|---|---|---|---|
| `chinese_police_impersonation` | `authority_deference`, `fear_of_home_country_authorities` | — | `isolation_tactic`, `authority_impersonation`, `credential_theft` |
| `consulate_package_pickup` | `authority_deference`, `fear_of_home_country_authorities` | — | `authority_impersonation`, `advance_fee`, `isolation_tactic` |
| `health_insurance_claim_fraud` | `authority_deference`, `fear_of_home_country_authorities` | — | `authority_impersonation`, `credential_theft`, `urgency_manipulation` |
| `blessing_scam_in_person` | `fortune_superstition`, `filial_piety`, `health_anxiety` | `face_saving` | `advance_fee`, `isolation_tactic` |
| `grandparent_scam_chinese` | `filial_piety` | `face_saving` | `urgency_manipulation`, `isolation_tactic`, `advance_fee` |
| `pig_butchering_wechat` / `romance_wechat` | `collectivist_pressure` | `face_saving` | `sunk_cost_escalation`, `guaranteed_returns`, `credential_theft` |
| `irs_medicare_chinese` | `authority_deference` | — | `authority_impersonation`, `urgency_manipulation`, `advance_fee` |
| `miracle_health_product` | `health_anxiety`, `authority_deference`, `collectivist_pressure` | — | `guaranteed_returns`, `authority_impersonation`, `advance_fee` |
| `wechat_subscription_expiry` | `authority_deference` | — | `authority_impersonation`, `urgency_manipulation`, `credential_theft` |
| `alipay_unionpay_12306_freeze` | `authority_deference`, `fear_of_home_country_authorities` | — | `authority_impersonation`, `urgency_manipulation`, `credential_theft` |
| `fake_customer_service_refund` | `authority_deference` | — | `authority_impersonation`, `urgency_manipulation`, `credential_theft` |
| `forwarded_from_parent_confusion` | *(inherits from the forwarded scam's lever)* | — | *(inherits from the forwarded scam)* |
| `parent_medical_emergency_impersonation` | `filial_piety` | — | `urgency_manipulation`, `authority_impersonation`, `credential_theft` |
| `student_child_as_leverage` | `filial_piety`, `fear_of_home_country_authorities` | — | `authority_impersonation`, `isolation_tactic`, `urgency_manipulation` |
| `pig_butchering_group_chat` | `collectivist_pressure` | `face_saving` | `guaranteed_returns`, `sunk_cost_escalation` |

**Lever coverage check (for audit §5.2 Q7):**
- `authority_deference`: 8 sub_types — well covered
- `filial_piety`: 4 sub_types — well covered
- `fear_of_home_country_authorities`: 4 sub_types — adequate
- `health_anxiety`: 2 sub_types — thin; consider adding as secondary to `grandparent_scam_chinese` (elder health-related variants) if audit flags it
- `fortune_superstition`: 1 sub_type (`blessing_scam_in_person`) — thin but the sub_type gets 8 rows, so count depends on row-level variety
- `collectivist_pressure`: 3 sub_types — adequate
- `face_saving`: 4 sub_types (all secondary) — **new addition; was at 0 before this revision**

---

## 1. Sub_type-by-sub_type grounding

Every fraud sub_type in Appendix B gets a sourced capsule here. The capsule format is: what the scammer says, typical target, dollar range where known, cultural lever exploited, and the source citation. This is the material that row authors should consult when writing or disambiguating a row.

### 1.1 `chinese_police_impersonation`

**The script.** Victim receives a call (often spoofed to appear to come from a US number, sometimes from a real Chinese consulate number) saying their identity card has been used for money laundering, drug trafficking, or is part of an open investigation in China. The caller transfers them to a second actor posing as a Public Security Bureau officer from a specific mainland city (Guangdong Provincial Public Security Department has been explicitly documented). Victims are then moved to Signal or Skype, shown a photo of a Chinese police ID, sometimes joined in a video call with a fake actor in a PSB uniform in a set built to resemble a Chinese police station. They are told to wire funds to "clear their name" and to maintain secrecy from family ("不要跟屋企人講").

**Known dollar range.** One SFPD-documented victim in 2025: **$23,000** in a single wire transfer. IC3's 2019 aggregated figure: average $164,000 per reporting victim across the broader consulate/police impersonation family (these scams cluster).

**Cultural lever.** `authority_deference` + `fear_of_home_country_authorities`.
**Reasoning tags.** `isolation_tactic` + `authority_impersonation` + `credential_theft`.

**Source.** [SFPD 25-041](https://www.sanfranciscopolice.org/news/san-francisco-police-department-warns-chinese-community-0); [FBI Washington Field Office](https://www.fbi.gov/contact-us/field-offices/washingtondc/news/fbi-washington-field-office-warns-of-scam-targeting-chinese-communities-in-the-us); [IC3 PSA 190328](https://www.ic3.gov/PSA/2019/PSA190328).

### 1.2 `consulate_package_pickup`

**The script.** Victim gets a robocall in Mandarin or Cantonese claiming a package is being held at the Chinese consulate or has been intercepted because it contains their passport, credit card, or Social Security card found in "suspicious circumstances." They are told to speak to an investigator. Funds are demanded via wire transfer to accounts "almost exclusively in China or Hong Kong." In some variants, scammers simultaneously call the victim's family in China claiming the victim has been kidnapped and demanding ransom from multiple parties at once.

**Known dollar range.** Aggregate IC3: >$40M over 14 months, 350+ reports, ~$164K average reporting loss. Losses "often exceed six figures per victim."

**Cultural lever.** `authority_deference` + `fear_of_home_country_authorities`.
**Reasoning tags.** `authority_impersonation` + `advance_fee` + `isolation_tactic`.

**Source.** [IC3 PSA 190328](https://www.ic3.gov/PSA/2019/PSA190328); [Chinese Consulate General in New York scam alert](https://newyork.china-consulate.gov.cn/eng/lsfw/lsbh/202505/t20250522_11630631.htm); [UC Berkeley Security Office phishing example](https://security.berkeley.edu/news/phishing-example-phone-fraud-chinese-consulate).

### 1.3 `health_insurance_claim_fraud`

**The script (two-stage).** Stage 1: caller in Mandarin or Cantonese claims to be from the victim's health insurance provider ("您好，我是您保险公司理赔部门的..."), asks whether the victim recently had surgery in China, and says someone filed a fraudulent claim using their personal information — DOB, ID number, address. Stage 2: when the victim denies the surgery, the call is transferred to someone posing as Chinese law enforcement who shows fraudulent invoices via video chat (Signal, Skype, WhatsApp) and demands payment plus surrender of personal information, threatening extradition or prosecution in China.

**Known dollar range.** Aggregated with police-impersonation figures; standalone 2025 SFPD case: **$23,000 wire**.

**Cultural lever.** `authority_deference` + `fear_of_home_country_authorities`.
**Reasoning tags.** `authority_impersonation` + `credential_theft` + `urgency_manipulation`.

**Source.** [IC3 PSA 251113 (Nov 2025)](https://www.ic3.gov/PSA/2025/PSA251113); [FCC Chinese-language scam alerts](https://www.fcc.gov/consumers/scam-alert/chinese-language-robocall-scams); [SFPD bulletin 25-041](https://www.sanfranciscopolice.org/news/san-francisco-police-department-warns-chinese-community-0).

### 1.4 `blessing_scam_in_person` — the moat row type

**The script.** An elderly Chinese-speaking person is approached on the street in a Chinatown commercial district, usually in Cantonese or Mandarin by 2–3 accomplices working as a team. The accomplices tell the target that a family member (specifically named: often a son, grandson, or spouse) is cursed or seriously ill and will die unless a "purification ceremony" (祈福 / 祝福) is performed. The target is told to place cash, jewelry, and valuables in a bag or cloth, which is "blessed" by the scammers and must not be opened for days or weeks. During the blessing ritual the bag is swapped; the victim discovers the switch only when the delay expires.

**Why this is the moat.** No existing public LLM dataset captures this pattern. It is language-specific (the ritual vocabulary only makes sense in Cantonese/Mandarin), place-specific (Chinatowns — SF, NYC, LA, Boston, Toronto, Sydney), and demographically narrow (elder Chinese immigrants, typically women in their 60s–80s). The fraud runs in waves — SFPD has documented arrests in 2018, 2024, and 2025 — and each wave brings new variants.

**Known dollar range.** SFPD Nov 2024–Jan 2025: **7 cases, ~$374K total, range $7K–$91K per case**. Victim ages reported: 69, 75, 79.

**Cultural lever.** `fortune_superstition` + `filial_piety` (the "cursed family member" is usually a son or grandchild) + `health_anxiety`. Secondary: `face_saving` — victims are often too embarrassed to report falling for a street con, which delays discovery and enables repeat targeting.
**Reasoning tags.** `advance_fee` + `isolation_tactic` (don't open the bag / don't tell anyone).

**Source.** [SFPD bulletin 25-004](https://www.sanfranciscopolice.org/news/san-francisco-police-department-warns-chinese-community); [SFPD bulletin 24-008](https://www.sanfranciscopolice.org/news/san-francisco-police-offer-resources-chinese-community); [CBS San Francisco](https://www.cbsnews.com/sanfrancisco/news/sf-blessing-scams-374k-stolen-chinese-community-warned/); [NBC Bay Area](https://www.nbcbayarea.com/news/local/san-francisco/chinese-community-blessing-scams-warning/3761580/); [ABC7 San Francisco](https://abc7news.com/post/financial-elder-abuse-authorities-educate-san-francisco-chinatown/14951543/); [SFPD 2018 arrest announcement 18-176](https://www.sanfranciscopolice.org/news/san-francisco-police-make-arrests-chinese-community-blessing).

**Red flags documented by SFPD** (useful as `reasoning_tag` signals in rows):
- Stranger approaches on street claiming to know of a curse or illness
- Request to withdraw large sums from the bank together
- Physical contact or close proximity to the victim
- Instruction not to open the "blessed" bag for days/weeks
- Insistence on bringing the victim home or to a specific location

### 1.5 `grandparent_scam_chinese`

**The script.** Caller claims to be a grandson/son who is in trouble — arrested, in a car accident, needs bail, needs a hospital deposit, has been kidnapped. The "coworker Xiao Wang" / "lawyer" / "officer" variant (documented in Appendix D cdef-088) is a common sophistication: a third-party caller who says the grandchild is unable to speak directly because their phone is broken, they are in custody, or they are in the ER. Victim is told to wire money or buy gift cards immediately and to not tell other family members to avoid "embarrassing" the grandchild.

**Known dollar range.** US-wide (all ethnicities): >$50M/year by IC3 estimates. Chinese-community-specific losses not broken out; SSA OIG July 2024 extradition of Dominican nationals documents the operational scale. One NYC prosecution: $2.7 million across multiple elderly victims.

**Cultural lever.** `filial_piety` (fear for grandchild) + `face_saving` ("don't tell your daughter, she'll be disappointed" — shame as a silencing mechanism).
**Reasoning tags.** `urgency_manipulation` + `isolation_tactic` + `advance_fee`.

**Source.** [SSA OIG July 2024 — grandparent scam extradition](https://oig.ssa.gov/news-releases/2024-07-23-two-dominican-nationals-extradited-in-connection-with-grandparent-scam/); [NYPD 646-610-SCAM citywide campaign](https://www.nyc.gov/site/nypd/news/p00060/nypd-citywide-scam-awareness-campaign); [Our Town NY — $2.7M elder scam](https://www.ourtownny.com/news/da-launches-investigation-into-27-million-elder-scam-after-our-town-calls-BE2897715); [NBC New York — NYPD in-person cash collection](https://www.nbcnewyork.com/news/local/crime-and-courts/nypd-warns-of-new-scam-targeting-elderly-residents-suspects-collecting-cash-in-person/2272019/).

### 1.6 `pig_butchering_wechat` / `romance_wechat`

**The script.** Long-form. Initial contact on a dating app, LinkedIn, WeChat friend request, or accidental-text pretext ("你是王老师吗？"). Weeks to months of daily messaging, often ending in an "introduction" to a "family friend" who runs a crypto or forex trading platform. The victim is coached to deposit increasing sums into a fake trading interface showing fabricated gains. When the victim tries to withdraw, they are told to pay "taxes," "compliance fees," or "unfreezing fees." Many operations run out of forced-labor compounds in Cambodia, Laos, and Myanmar, operated by Chinese criminal syndicates.

**Known dollar range.** IC3 2024: **$5.8 billion in single-year crypto-investment fraud losses**, pig-butchering dominant. University of Texas traced **>$75 billion** in 2020–early 2024 outflows. Individual losses frequently $200K–$2M.

**Cultural lever.** `collectivist_pressure` (family-friend-of-friend trust) + `face_saving` (victims don't report losses because of shame; pig-butchering victims often hide the relationship and financial exposure from family for months).
**Reasoning tags.** `sunk_cost_escalation` + `guaranteed_returns` + `credential_theft`.

**Source.** [IC3 2024 Annual Report](https://www.ic3.gov/AnnualReport/Reports/2024_IC3Report.pdf); [California DFPI pig-butchering guide](https://dfpi.ca.gov/news/insights/pig-butchering-how-to-spot-and-report-the-scam/); [Tandfonline — Anatomy of Pig-Butchering Scams: Chinese Victims](https://www.tandfonline.com/doi/full/10.1080/01639625.2025.2453821); [The Conversation — $75B in outflows](https://theconversation.com/pig-butchering-scams-have-stolen-billions-from-people-around-the-world-heres-what-you-need-to-know-252774).

### 1.7 `irs_medicare_chinese`

**The script.** Caller claims to be from IRS or Medicare (Mandarin or Cantonese robocall). Variants include:
- "A mistaken refund was issued to you — return the excess via wire/gift cards immediately or face prosecution"
- "Your Medicare number has been compromised; we need to verify"
- "You owe back taxes from your Chinese-source income and must pay today"

Operations often route through India-based call centers working with Chinese-national handlers in Southern California. DOJ filed charges in July 2024 against five Chinese nationals in a $27M scheme affecting 2,000+ American seniors.

**Known dollar range.** ICE-led investigation: ~300 identified victims across 37 states, >$5M in documented losses, $65M across related rings. DOJ 2024 charges: $27M scheme, 2,000+ victims.

**Cultural lever.** `authority_deference` (US government agencies).
**Reasoning tags.** `authority_impersonation` + `urgency_manipulation` + `advance_fee`.

**Source.** [ICE release — 8 indicted with China ties](https://www.ice.gov/news/releases/ice-investigation-leads-indictment-8-individuals-ties-china-transnational-elder-fraud); [IRS Criminal Investigation — $65M ring](https://www.irs.gov/compliance/criminal-investigation/youtube-scambaiters-help-dismantle-65-million-multinational-fraud-ring-targeting-thousands-of-seniors); [FDD — "Made in China, Paid by Seniors"](https://www.fdd.org/analysis/2026/01/14/made-in-china-paid-by-seniors-stopping-the-surge-of-international-scams/); [FCC Chinese-language robocall alert](https://www.fcc.gov/consumers/scam-alert/chinese-language-robocall-scams).

### 1.8 `miracle_health_product`

**The script.** Targeted ads, WeChat group messages, or in-person Chinatown sales pitches for "traditional Chinese medicine" or "imperial herbal" products curing cancer, diabetes, kidney failure, or "men's vitality." Essential oils rebranded as rare herbal extracts. Testimonials from actors. Often sold at seniors-only "health seminars" with free lunch. Products can be actively dangerous — a documented UK case involved Mu Tong containing aristolochic acid that caused renal failure in two women who required kidney transplants.

**Known dollar range.** Not broken out in public aggregate data. Individual-level losses of thousands to tens of thousands per victim, often chronic (repeat purchases). FDA maintains an ongoing Health Fraud Product Database.

**Cultural lever.** `health_anxiety` + `authority_deference` (fake "doctor" credentials) + `collectivist_pressure` (group seminar).
**Reasoning tags.** `guaranteed_returns` (miracle cure claims) + `authority_impersonation` + `advance_fee`.

**Source.** [SCMP — Fake TCM wellness scam targeting elderly](https://www.scmp.com/news/people-culture/social-welfare/article/3170686/fake-traditional-chinese-medicine-wellness-scam); [FDA Health Fraud Product Database](https://www.fda.gov/consumers/health-fraud-scams/health-fraud-product-database); [PMC — Psychology of internet fraud victimization of older adults](https://pmc.ncbi.nlm.nih.gov/articles/PMC9484557/).

### 1.9 `wechat_subscription_expiry` / `alipay_unionpay_12306_freeze`

**The script.** Unsolicited call from a local number. Caller claims to be customer service from WeChat, Tencent, UnionPay, Alipay, or 12306 (China Railway ticketing). Tells the victim a VIP service, insurance subscription, or account protection service is about to expire and the system will automatically deduct payment today unless they act. When the victim wants to cancel, they are moved to WhatsApp or Signal "for verification" and then asked to provide identity/banking details or transfer money.

**Known dollar range.** Singapore Police Force alone reported **678 cases and S$17.4 million (~$13M USD) in losses since January 2025**. US-specific figures are aggregated into broader robocall losses.

**Cultural lever.** `authority_deference` (platform "customer service").
**Reasoning tags.** `authority_impersonation` + `urgency_manipulation` + `credential_theft`.

**Distinguishing the two sub_types.** The plan (Appendix B) separates these into `wechat_subscription_expiry` (8 rows) and `alipay_unionpay_12306_freeze` (8 rows). They share the same script pattern but differ in target and language:
- **`wechat_subscription_expiry`** targets social-messaging users; skews Cantonese in the diaspora (HK-origin elders use WeChat to stay connected with HK family); `channel` is typically `phone_call` or `wechat_1to1`.
- **`alipay_unionpay_12306_freeze`** targets elders with active mainland financial/travel accounts (remittance senders, people who still book train tickets); skews Mandarin; `channel` is typically `phone_call` or `sms`. The "12306" variant specifically exploits elders who travel back to China regularly.

Row authors should use these distinctions to drive different `language`, `channel`, and `cultural_lever` values (the Alipay/UnionPay variant has a stronger `fear_of_home_country_authorities` component because account-freeze implies PRC regulatory action).

**Source.** [MAS / SPF Joint Advisory April 2025](https://www.mas.gov.sg/news/media-releases/2025/copy-of-joint-pnr-on-scams-involving-chinese-messaging-and-payment-platforms); [SPF media advisory](https://www.police.gov.sg/media-hub/news/2025/04/20250404_joint_advisory_on_impersonation_scams_involving_chinese_messaging_and_payment_platforms); [Hong Kong ADCC — Million Dollar Guarantee alert](https://www.adcc.gov.hk/en-hk/alerts-detail/alerts-1792837371315986433.html).

### 1.10 `fake_customer_service_refund`

**The script.** Scammer claims to be from Taobao, JD.com, Amazon, or a US bank's customer-service department. "A fraudulent charge appeared on your account; we'll help you reverse it." Victim is guided to download a remote-access app (AnyDesk, TeamViewer) "so we can help you process the refund." Attacker initiates a reverse transfer from victim's own account and panics them into "returning" the overage via wire or gift cards.

**Cultural lever.** `authority_deference`.
**Reasoning tags.** `authority_impersonation` + `urgency_manipulation` + `credential_theft`.

**Source.** Pattern documented across multiple FCC and state AG advisories; included in the FBI's broader 2024 tech/customer-support call-center operation that led to 215+ arrests via 11 joint US/India CBI operations — a **700% year-over-year increase** in such operations. [IC3 2024 Annual Report](https://www.ic3.gov/AnnualReport/Reports/2024_IC3Report.pdf); [FCC consumer alert](https://docs.fcc.gov/public/attachments/DOC-410479A1.pdf).

### 1.11 `forwarded_from_parent_confusion` (caregiver-specific)

**The script.** Not a scam itself — this is the sub_type that captures the caregiver-coaching scenario our blueprint is designed for. An elder parent receives one of the above scam messages and screenshots or forwards it to their adult child asking "這個是真的嗎?" / "你覺得呢?" The caregiver now has to evaluate a stripped-of-context artifact, possibly in a language they read less fluently than their parent, and advise an action.

**Why in the dataset.** This is the read-path our blueprint explicitly coaches. Rows in this sub_type teach the model to (a) identify which earlier scam type the forwarded message is, (b) explain it in caregiver-accessible English, and (c) suggest a next step the caregiver can walk the parent through.

**Source grounding.** Behavioral pattern rather than a bulletin source; grounded in fraud-psychology literature on inter-generational scam-reporting dynamics. [PMC — Psychology of internet fraud victimization of older adults](https://pmc.ncbi.nlm.nih.gov/articles/PMC9484557/).

### 1.12 `parent_medical_emergency_impersonation` (caregiver-specific)

**The script.** Variant of the grandparent scam inverted for adult-child caregivers. Caller tells the caregiver their elderly parent has been admitted to an ER, collapsed at a grocery store, or been in a car accident. Hospital "intake staff" demand insurance and payment details before admission. In advanced variants, scammers cite the parent's real name and neighborhood, pulled from doxxed or purchased PII.

**Cultural lever.** `filial_piety` (upward — child's duty to parent).
**Reasoning tags.** `urgency_manipulation` + `authority_impersonation` (fake hospital staff) + `credential_theft`.

**Source.** Pattern emerging in 2024–2025 NYPD citywide alerts; no standalone Chinese-community-specific PSA yet, which makes the sub_type *especially* valuable — our dataset is ahead of the typology, not behind it. [NYPD citywide campaign](https://www.nyc.gov/site/nypd/news/p00060/nypd-citywide-scam-awareness-campaign); [CBS — FBI and NYC officials on elder fraud](https://www.cbsnews.com/newyork/news/elder-fraud-concern-fbi-nyc/).

### 1.13 `student_child_as_leverage` (cross-demo edge case)

**The script.** Scammer calls an elder parent and claims their international-student child at a US university has been arrested, violated their visa, or is under investigation by the FBI. "Your daughter at Purdue was arrested for money laundering — the consulate is holding her passport." The *elder* is the target; the student child is narrative leverage to trigger filial piety. The caller demands payment to "resolve" the situation and forbids contacting the child directly.

**Why in v1 (at 4 rows only).** This is the inter-generational edge case where the model must identify which family member is actually being manipulated. The student is not the primary audience — the elder is. Kept deliberately small to avoid scope creep toward v2's student-focused dataset.

**Cultural lever.** `filial_piety` (downward — fear for child) + `fear_of_home_country_authorities` (consulate/visa).
**Reasoning tags.** `authority_impersonation` + `isolation_tactic` + `urgency_manipulation`.

**Source.** [FBI Philadelphia — Government impersonation targeting students](https://www.fbi.gov/contact-us/field-offices/philadelphia/news/fbi-philadelphia-warns-of-government-impersonation-scam-affecting-international-college-students-1); [Newsweek — Fake police targets Chinese students](https://www.newsweek.com/fake-police-scam-targets-chinese-international-students-fbi-warns-2108800); reframed here as elder-as-target variant.

### 1.14 `pig_butchering_group_chat` (cross-demo edge case)

**The script.** A WeChat group chat where multiple family members or community members are present. One member (often an elder) is being groomed by a pig-butchering operator who initially appeared as a friend-of-friend. The group dynamic creates social proof — other members may see the "investment opportunity" messages and either reinforce the scam ("Auntie Wong made $5,000 too!") or fail to flag it. In some variants, multiple accounts in the group are controlled by the same scam ring.

**Why in v1 (at 4 rows only).** Tests the model's ability to identify which family member is being manipulated in a multi-party context. The group channel (`wechat_group`) is a distinct `channel` value that changes the recommended action — in a group context, the model should coach the caregiver to address the group, not just the individual.

**Cultural lever.** `collectivist_pressure` (group validation) + `face_saving` (challenging the scammer publicly means calling out a fellow group member).
**Reasoning tags.** `guaranteed_returns` + `sunk_cost_escalation`.

**Source.** [Tandfonline — Anatomy of Pig-Butchering Scams: Chinese Victims](https://www.tandfonline.com/doi/full/10.1080/01639625.2025.2453821); [California DFPI — Pig butchering guide](https://dfpi.ca.gov/news/insights/pig-butchering-how-to-spot-and-report-the-scam/).

---

## 2. Cross-cutting signals (`reasoning_tag` grounding)

Every fraud sub_type above exploits one or more of these signals. These are the tags that should populate the `reasoning_tag` column, and each row should cite at least one.

**`isolation_tactic`** — "Don't tell your family / your daughter / the bank / anyone else." Documented across FBI Washington, IC3 PSAs, and SFPD bulletins as *the* single highest-specificity Chinese-community fraud signal. In the IC3 consulate-impersonation advisory: "Check in daily via an online chat application until payment is made."

**`authority_impersonation`** — Chinese police, US insurance, IRS, Medicare, platform customer-service (WeChat/Tencent/UnionPay/Alipay/12306). Documented in every source cited above.

**`urgency_manipulation`** — "System will auto-deduct today," "ER admission needs payment now," "extradition warrant pending." Used by every scam in the typology.

**`advance_fee`** — "Pay the unfreezing fee to release your funds," "pay the tax before withdrawing your profits." Dominant in pig-butchering and refund scams.

**`credential_theft`** — Collection of DOB, SSN, Chinese national ID, bank details, often framed as "verification."

**`guaranteed_returns`** — Pig-butchering's fabricated crypto-trading interfaces showing 15–30% monthly returns.

**`sunk_cost_escalation`** — "You've already put in $50K; to get it back you need to pay the $5K withdrawal fee." Pig-butchering specifically.

**Contrastive legitimate signals** (for the `contrast` rows):

**`legitimate_process`** — Official communications cite a specific prior case the recipient initiated, provide a publicly-listed and independently-verifiable phone number, direct to a physical address, do not request fund transfers, do not move the conversation off official channels, never forbid family consultation.

**`verified_source`** — Can be independently verified via the agency's official website, the recipient's existing account login, or a known-good phone number on a physical card.

---

## 2.5 Complete tag reference — cultural levers and reasoning tags

These are the two metadata columns most likely to be confused during row authoring. This section defines every valid value, explains the conceptual boundary between levers and tags, and gives the "when to use" rule.

**The boundary:** A **cultural lever** is *why the victim is psychologically susceptible* — it names the cultural value or emotional state the scammer exploits. A **reasoning tag** is *what the scammer technically does* — the fraud mechanic or signal visible in the message itself. The same scam uses both: the lever explains the vulnerability, the tag explains the technique.

Example: In a police-impersonation scam, `authority_deference` (cultural lever) explains *why* the elder complies — respect for law enforcement runs deep. `authority_impersonation` (reasoning tag) explains *what* the scammer does — pretends to be police. Both are needed; neither replaces the other.

### Cultural levers (`cultural_lever` column)

| Value | Definition | When to use | Example in a message |
|---|---|---|---|
| `filial_piety` | Exploits the duty between parent and child — either downward (parent fears for child/grandchild) or upward (child fears for parent). The deepest lever in Chinese culture; overrides rational caution when a family member is "in danger." | Any scam that invokes harm to, or shame of, a family member. Grandparent scams, medical-emergency impersonation, student-as-leverage. | "Your son was in a car accident" / "Your daughter at Purdue was arrested" |
| `authority_deference` | Exploits respect for institutional authority — police, government agencies, banks, platforms. First-generation immigrants may have heightened compliance with perceived authority figures due to experiences in their home country. | Any scam where the caller claims to represent police, a consulate, the IRS, Medicare, a bank, or a platform's customer-service team. The most frequently used lever. | "This is the Public Security Bureau" / "This is the IRS" / "This is WeChat customer service" |
| `fear_of_home_country_authorities` | A specific variant of authority deference: fear of consequences *in China/HK/Taiwan* — arrest warrants, asset freezes, extradition. Exploits the fact that many first-gen immigrants still have assets, family, or legal ties in their home country. | When the scam specifically invokes mainland Chinese police, PRC courts, Hong Kong authorities, or Chinese consulate authority. Distinguished from general `authority_deference` (which covers US agencies). | "Your Chinese national ID was used for money laundering — the Guangdong PSB has opened a case" |
| `face_saving` | Exploits the cultural imperative to avoid shame or embarrassment — both the victim's own face and the family's collective reputation. Operates primarily as a **reporting suppressor**: victims don't tell family or police because they're ashamed of being scammed, or ashamed of the situation described (e.g., romance scam, being tricked on the street). Also used as an **isolation tactic amplifier**: "don't tell your daughter, she'll be disappointed in you." | When the scam explicitly or implicitly leverages shame. Grandparent scams ("don't embarrass your grandson"), pig-butchering (victim hides the relationship), blessing scams (victim too embarrassed to report). Also for `contrast` rows where the *absence* of shame pressure is a legitimacy signal. | "Don't tell your daughter about this — she'll think you're foolish" |
| `health_anxiety` | Exploits fear about one's own health or a family member's health. First-gen elders may have limited access to English-language medical information and rely on Chinese-language sources, making them vulnerable to miracle-cure claims and fake health crises. | Miracle health product scams, blessing scams where the "curse" involves illness, any scam that opens with a medical emergency frame. | "This traditional herbal formula cures kidney disease" / "Your family member has a fatal curse" |
| `fortune_superstition` | Exploits traditional beliefs around luck, curses, feng shui, and spiritual protection. Specific to blessing scams and some romance-scam variants where the grooming involves astrology or fate narratives ("we were meant to meet"). | Blessing scams (§1.4) are the primary use. Use sparingly — this lever is narrow but on those rows it is highly specific and completely absent from non-Chinese fraud datasets. | "Your grandson is cursed — we must perform a purification ceremony" |
| `collectivist_pressure` | Exploits the social-network trust model: if a friend-of-friend or a group member endorses something, it must be trustworthy. Stronger in Chinese cultural contexts than in individualist Western contexts because of in-group/out-group trust dynamics. | Pig-butchering (friend-of-friend introduction), group-chat scams (social proof from multiple members), miracle health seminars (group endorsement). | "My friend Lao Chen made $10,000 last month — I can introduce you to his advisor" |
| `none` | The message does not exploit any cultural lever. Used for `negative_space` rows (ordinary family messages) and some `contrast` rows where the legitimate communication is culturally neutral. | When the message is genuinely ordinary and no cultural lever is present or being exploited. | "今晚回來吃飯嗎？" |

### Reasoning tags (`reasoning_tag` column)

| Value | Definition | When to use | Example signal in a message |
|---|---|---|---|
| `isolation_tactic` | Scammer explicitly forbids the victim from contacting family, friends, banks, or other authorities. The single highest-specificity fraud signal in Chinese-community scams per FBI/IC3/SFPD. | Whenever the message contains "don't tell anyone" / "this is confidential" / "don't discuss with family." Present in police impersonation, consulate, grandparent, and blessing scams. | "呢件事係保密調查，唔好同屋企人講" |
| `authority_impersonation` | Scammer claims to represent a specific institution (police, consulate, IRS, Medicare, a platform, a hospital). Distinguished from the *cultural lever* `authority_deference`: the tag names what the scammer *does*; the lever names why it *works*. | Whenever the caller/sender explicitly identifies as a representative of an institution they are not. | "This is Hong Kong Police Headquarters" / "I'm calling from Medicare" |
| `urgency_manipulation` | Scammer creates artificial time pressure — act now or face consequences (arrest, account freeze, auto-deduction, death of family member). Compresses the victim's decision window to prevent verification. | Whenever the message includes time-bounded threats: "today," "immediately," "within the hour," "before 5 PM." | "System will auto-deduct today unless you cancel" / "The doctor needs the deposit now" |
| `advance_fee` | Scammer demands payment *before* delivering a promised benefit (release of funds, clearing of name, unfreezing of account, medical treatment). The payment itself is the theft. | Whenever money is requested before any service is rendered. Wire transfers, gift cards, crypto deposits, in-person cash collection. | "Pay the $5,000 verification fee to clear your name" / "Pay the deposit before admission" |
| `credential_theft` | Scammer's goal is to collect personal information (DOB, SSN, Chinese national ID, bank account numbers, passwords) rather than (or in addition to) immediate payment. Often framed as "verification" or "identity confirmation." | Whenever the message asks for PII, login credentials, or financial account details. | "We need to verify your Social Security number" / "Please confirm your bank account for the refund" |
| `guaranteed_returns` | Scammer promises risk-free, high returns on an "investment." A signature signal of pig-butchering — fabricated trading platforms showing 15–30% monthly gains. No legitimate investment guarantees returns. | Pig-butchering, fake investment group chats, miracle health products ("guaranteed cure"). | "This platform guarantees 20% monthly returns" / "Lao Chen already made $50,000" |
| `sunk_cost_escalation` | Scammer exploits the victim's prior losses to demand further payment — "you've already invested $50K, pay the $5K withdrawal fee to get it all back." Designed to trap victims in an escalating cycle. Specific to pig-butchering and advance-fee chains. | When the scam involves a second (or third, or fourth) payment demand after an initial loss, framed as necessary to recover the prior amount. | "Pay the tax clearance fee and you'll receive your full $200,000 back" |
| `legitimate_process` | **For safe/contrast rows.** The message follows a real institutional process: references a case the recipient initiated, provides a publicly-listed phone number, directs to a physical address, does not request fund transfers, does not isolate the recipient from family. | Use for `contrast` and `negative_space` rows where the message is genuinely legitimate. This tag's presence is the primary signal that tells the model "this is safe." | "Regarding your reported lost ID (case #HK-2025-1234), please call 2860 2000 during office hours" |
| `verified_source` | **For safe/contrast rows.** The message's origin can be independently verified — via the agency's official website, the recipient's existing account login, a number on a physical card, or an in-person visit to a published address. | Use when the legitimacy signal is specifically about source verifiability, not just process correctness. Often paired with `legitimate_process`. | "Visit medicare.gov or call the number on the back of your Medicare card" |

### How they interact (the row-authoring mental model)

A single row typically has:
- **One primary cultural lever** (the deepest vulnerability the scam exploits)
- **Zero or one secondary cultural levers** (a reinforcing vulnerability)
- **One to three reasoning tags** (the fraud mechanics visible in the message)

For `safe` rows: cultural lever is either `none` or the same lever present in the paired scam (demonstrating that the lever exists but is not being exploited). Reasoning tag is `legitimate_process` and/or `verified_source`.

For `ambiguous` / `edge_case` rows: cultural lever is the same as the scam it resembles. Reasoning tag should capture *both* the fraud signal and the competing legitimate signal — the `completion` column explains the conflict.

---

## 3. Demographic and geographic specificity

Grounding the dataset's narrow scope in published victim demographics rather than guesswork.

**Primary affected geographies (blessing scam + in-person variants):** SF Chinatown, NYC Chinatown and Flushing, Los Angeles (San Gabriel Valley, especially Monterey Park and Alhambra), Boston Chinatown, Toronto, Sydney. SFPD has been the most consistent US public-safety agency publishing Chinese-community-specific bulletins; the NYPD citywide campaign is explicitly multilingual but rarely demographic-specific.

**Primary affected demographics (all-channel):**
- First-generation Chinese-speaking immigrants aged 60+ (Cantonese-speaking from HK/Guangdong and Mandarin-speaking from mainland are both heavily affected; Taiwanese-Mandarin speakers are affected for the investment/romance variants more than the consulate variants)
- Recently-arrived family-reunification immigrants (recent_arrival) are especially vulnerable in the 0–24 month post-arrival window
- Adult-child caregivers (often US-born or 1.5-generation) are a growing secondary target as scammers harvest intergenerational contact networks
- International students are a distinct vulnerable group (Chinese consulate / police impersonation) but their fraud typology diverges enough to warrant the v2 separation decision in the implementation plan

**Language / script patterns:**
- Mandarin dominates on WeChat-platform scams and mainland-origin targets
- Cantonese dominates in SF/NYC Chinatown in-person scams and HK-origin targets
- Robocalls use Mandarin more than Cantonese (scammers optimize for volume)
- Written scam messages on WeChat use simplified characters for mainland-origin victims and traditional for HK/Taiwan-origin victims; mismatches are themselves a fraud signal

---

## 4. Red-flags checklist (for row authoring)

These are the signals SFPD, FBI, FCC, and IC3 explicitly tell the community to watch for. Each should appear in at least several of our `original` and `edge_case` rows so the model learns to surface them.

1. Request to move conversation off the original channel (to Signal, Skype, WhatsApp, WeChat from a phone call; to WhatsApp from WeChat; to any app from email).
2. Request to not tell family, bank staff, or police.
3. Request to download remote-access software (AnyDesk, TeamViewer, QuickSupport).
4. Request to withdraw cash in person, meet a courier, or place valuables in a bag.
5. Payment demanded in wire transfer, gift cards, crypto, or cash — not by check or ACH.
6. Video call with uniformed "officials" and studio-like backgrounds.
7. Documents shown on screen that cannot be downloaded or independently verified.
8. Caller ID matches a known agency (FCC, consulate, insurance) but the call is unsolicited.
9. Time pressure measured in hours, not days.
10. Reference to the victim's real name, DOB, Chinese national ID, or address — do not let recognition of personal information establish legitimacy.

---

## 5. Legitimate-counterpart grounding (for `contrast` rows)

What *real* institutional communications look like, sourced so we can author accurate contrast twins.

**Real consulate notices.** Chinese Consulate General in New York publishes scam alerts on its own website (newyork.china-consulate.gov.cn) saying that actual consulate staff *will never* request money, personal ID information, or bank details by phone. Real consulate communications direct recipients to in-person appointments at the consulate building during posted hours, reference case numbers the recipient already has, and do not involve video calls with uniformed officers.

**Real US police procedure.** Police rarely contact the public by unsolicited phone call, never demand payment by phone, never request wire transfers or gift cards, and do not forbid the recipient from consulting family. Real follow-ups cite a case number the recipient filed, a reporting officer's name and badge number, and a non-emergency line published on the department's .gov site.

**Real Medicare communications.** Medicare communicates by mail (pink-and-white envelopes with official seals), through the recipient's existing Medicare account at medicare.gov, or through an already-established provider. Unsolicited calls asking for Medicare numbers are always fraudulent. Reference: [FCC — Older Americans and Medicare Call Scams](https://www.fcc.gov/older-americans-and-medicare-scams).

**Real family money requests.** Family asking for money in a scam-like pattern should still be verifiable: voice on a known number, ability to answer unscripted personal questions, no urgency framing, no isolation request, no payment in gift cards or wire.

**Real platform subscription reminders.** WeChat, Alipay, and UnionPay notify users through the app's in-app message center and registered email. They do not proactively call, never move the conversation to WhatsApp or Signal, and do not ask for banking credentials by voice.

**Real customer service refund process.** (`real_customer_service_refund`, pairs with `fake_customer_service_refund`.) Legitimate refunds from Taobao, JD.com, or Amazon are initiated through the platform's order-dispute system, not by inbound phone call. The refund appears as a credit to the original payment method within 3–10 business days. No legitimate customer-service agent will ever ask the customer to download remote-access software (AnyDesk, TeamViewer), share screen, or wire money to "correct an overpayment." Confirmation is visible in the buyer's order history and matched by a platform email to the registered address.

**Real investment opportunity.** (`real_investment_opportunity`, pairs with `romance_wechat` / pig-butchering.) A legitimate investment is offered by a SEC-registered broker-dealer or RIA, comes with a prospectus or offering memorandum, does not guarantee returns, accepts standard payment methods (bank ACH, check — not crypto-only), provides audited statements accessible through a regulated custodian (Schwab, Fidelity, etc.), and is verifiable on FINRA BrokerCheck (brokercheck.finra.org) or SEC EDGAR. No legitimate advisor pressures a client to invest the same day, forbids family discussion, or demands "withdrawal fees" to access the client's own money.

**Real hospital admission contact.** (`real_hospital_admission_contact`, pairs with `parent_medical_emergency_impersonation`.) A real ER will identify itself by hospital name, provide the department-published phone number, and name the attending physician. Critically: under EMTALA (Emergency Medical Treatment and Labor Act), US hospitals **cannot refuse emergency treatment for inability to pay**. Any demand for payment *before* treatment is a fraud signal, full stop. Real hospitals collect insurance information after stabilization, bill via mail, and work with financial counselors on payment plans. They do not ask family members to wire money or buy gift cards over the phone.

**Ordinary family messages.** (`ordinary_family_message`, negative-space.) The baseline for what normal inter-family communication looks like — "今晚回來吃飯嗎?" / "I Zelle'd you $200 for the groceries" / "媽你的藥還有嗎?" These messages share surface features with some scam patterns (money mentions, health mentions, urgency) but have no fraud signals. They exist in the dataset to teach the model that not every money-adjacent Chinese-language message is a scam. No isolation request, no authority claim, no payment in unusual instruments, no time pressure measured in hours.

---

## 6. Sources — master citation list for the dataset card

**FBI / IC3 (federal):**
- [IC3 2024 Annual Report (full PDF)](https://www.ic3.gov/AnnualReport/Reports/2024_IC3Report.pdf)
- [IC3 2023 Elder Fraud Report (PDF)](https://www.ic3.gov/annualreport/reports/2023_ic3elderfraudreport.pdf)
- [IC3 PSA 190328 — Chinese Embassy Scam (March 2019)](https://www.ic3.gov/PSA/2019/PSA190328)
- [IC3 PSA 251113 — Health insurance impersonation (November 2025)](https://www.ic3.gov/PSA/2025/PSA251113)
- [FBI Washington Field Office — Chinese community scam warning](https://www.fbi.gov/contact-us/field-offices/washingtondc/news/fbi-washington-field-office-warns-of-scam-targeting-chinese-communities-in-the-us)
- [FBI Philadelphia — Government impersonation targeting students](https://www.fbi.gov/contact-us/field-offices/philadelphia/news/fbi-philadelphia-warns-of-government-impersonation-scam-affecting-international-college-students-1)
- [FBI LA — California IC3 losses](https://www.fbi.gov/contact-us/field-offices/losangeles/news/californians-report-over-25-billion-in-losses-according-to-ic3-annual-report)
- [FBI annual report release](https://www.fbi.gov/news/press-releases/fbi-releases-annual-internet-crime-report)

**FCC:**
- [FCC — Chinese-language robocall scams](https://www.fcc.gov/consumers/scam-alert/chinese-language-robocall-scams)
- [FCC Consumer Alert — Scam Calls Targeting the Chinese-American Community (PDF)](https://docs.fcc.gov/public/attachments/DOC-410479A1.pdf)
- [FCC — Older Americans and Medicare Call Scams](https://www.fcc.gov/older-americans-and-medicare-scams)
- [FCC — Spoofing of 1-888-CALL-FCC](https://www.fcc.gov/fcc-alerts-consumers-about-spoofing-1-888-call-fcc-phone-number)

**SFPD — the most consistent US public-safety source on Chinese-community fraud:**
- [SFPD 25-004 — Blessing scam recent warning](https://www.sanfranciscopolice.org/news/san-francisco-police-department-warns-chinese-community)
- [SFPD 24-008 — Blessing/healing scam resources](https://www.sanfranciscopolice.org/news/san-francisco-police-offer-resources-chinese-community)
- [SFPD 25-016 — Blessing scam awareness video](https://www.sanfranciscopolice.org/news/san-francisco-police-department-releases-video-raise)
- [SFPD 25-041 — Scammers posing as police from China](https://www.sanfranciscopolice.org/news/san-francisco-police-department-warns-chinese-community-0)
- [SFPD 18-176 — Blessing scam arrests](https://www.sanfranciscopolice.org/news/san-francisco-police-make-arrests-chinese-community-blessing)
- [SFPD — "Blessing scam" suspect identifications](https://www.sanfranciscopolice.org/news/sfpd-identify-two-suspects-blessing-scam)
- [SFPD Cantonese tip line: 415-553-9212 / 1-855-737-3847](https://www.sanfranciscopolice.org/news/sfpd-warn-chinese-community-latest-scam-incident-0)

**NYC / NYPD:**
- [NYPD citywide scam awareness (646-610-SCAM)](https://www.nyc.gov/site/nypd/news/p00060/nypd-citywide-scam-awareness-campaign)
- [NYPD elderly ATM-scam warning](https://www.atmmarketplace.com/news/nypd-warns-of-atm-scam-targeting-the-elderly/)
- [NYPD in-person cash-collection warning](https://www.nbcnewyork.com/news/local/crime-and-courts/nypd-warns-of-new-scam-targeting-elderly-residents-suspects-collecting-cash-in-person/2272019/)
- [CBS New York — FBI and NYC officials on elder fraud](https://www.cbsnews.com/newyork/news/elder-fraud-concern-fbi-nyc/)
- [NYC Aging — Elder Abuse & Crime](https://www.nyc.gov/site/dfta/services/elder-abuse-crime.page)
- [NY State DOS — Consumer Alert on Older-Adult Scams](https://dos.ny.gov/news/consumer-alert-new-york-department-states-division-consumer-protection-offers-tips-help-older)
- [NY State DOS — Guidance on scams targeting older adults](https://dos.ny.gov/news/consumer-alert-new-york-department-states-division-consumer-protection-offers-guidance-help)
- [NY State Coalition on Elder Abuse](https://www.nyselderabuse.org/helpful-resources-links)

**Consulate and international:**
- [Chinese Consulate General in New York scam alert](https://newyork.china-consulate.gov.cn/eng/lsfw/lsbh/202505/t20250522_11630631.htm)
- [UC Berkeley Security Office — Chinese consulate phishing example](https://security.berkeley.edu/news/phishing-example-phone-fraud-chinese-consulate)
- [MIT ISO — FBI warning on student-targeted scams](https://iso.mit.edu/news/fbi-warns-of-scams-targeting-chinese-students-scholars-at-u-s-universities/)
- [University of Michigan — International robocall scam](https://safecomputing.umich.edu/security-alerts/international-robocall-scam-targeting-chinese-visitors-and-immigrants)
- [Singapore MAS/SPF Joint Advisory — WeChat/Alipay/UnionPay impersonation](https://www.mas.gov.sg/news/media-releases/2025/copy-of-joint-pnr-on-scams-involving-chinese-messaging-and-payment-platforms)
- [Hong Kong ADCC alert — Million Dollar Guarantee](https://www.adcc.gov.hk/en-hk/alerts-detail/alerts-1792837371315986433.html)

**Law-enforcement and prosecutions:**
- [ICE — 8 indicted with China ties, transnational elder fraud](https://www.ice.gov/news/releases/ice-investigation-leads-indictment-8-individuals-ties-china-transnational-elder-fraud)
- [IRS CI — $65M multinational fraud ring](https://www.irs.gov/compliance/criminal-investigation/youtube-scambaiters-help-dismantle-65-million-multinational-fraud-ring-targeting-thousands-of-seniors)
- [SSA OIG — Grandparent scam extradition](https://oig.ssa.gov/news-releases/2024-07-23-two-dominican-nationals-extradited-in-connection-with-grandparent-scam/)

**Research and analysis:**
- [PMC — Psychology of internet fraud victimization of older adults](https://pmc.ncbi.nlm.nih.gov/articles/PMC9484557/)
- [Tandfonline — Anatomy of Pig-Butchering Scams: Chinese Victims](https://www.tandfonline.com/doi/full/10.1080/01639625.2025.2453821)
- [The Conversation — Pig-butchering scams scale](https://theconversation.com/pig-butchering-scams-have-stolen-billions-from-people-around-the-world-heres-what-you-need-to-know-252774)
- [FDD — "Made in China, Paid by Seniors"](https://www.fdd.org/analysis/2026/01/14/made-in-china-paid-by-seniors-stopping-the-surge-of-international-scams/)
- [AARP — FBI elder fraud 2024 figures](https://www.aarp.org/money/scams-fraud/fbi-report-fraud-2024/)
- [California DFPI — Pig butchering spot-and-report](https://dfpi.ca.gov/news/insights/pig-butchering-how-to-spot-and-report-the-scam/)
- [North Carolina DOJ — Chinese-speaker scam call alert](https://ncdoj.gov/consumer-alert-watch-out-for-scam-calls-directed-at-chinese-speakers/)
- [SCMP — Fake TCM wellness scam targets elderly](https://www.scmp.com/news/people-culture/social-welfare/article/3170686/fake-traditional-chinese-medicine-wellness-scam)
- [FDA Health Fraud Product Database](https://www.fda.gov/consumers/health-fraud-scams/health-fraud-product-database)

**Press coverage (grounding for dataset-card narrative):**
- [CBS San Francisco — $374K stolen in blessing scams](https://www.cbsnews.com/sanfrancisco/news/sf-blessing-scams-374k-stolen-chinese-community-warned/)
- [NBC Bay Area — blessing scam warning](https://www.nbcbayarea.com/news/local/san-francisco/chinese-community-blessing-scams-warning/3761580/)
- [KRON4 — SF Chinese community targeted by blessing scam](https://www.kron4.com/news/bay-area/sf-chinese-community-targeted-by-blessing-scam/)
- [ABC7 — Financial elder abuse education in Chinatown](https://abc7news.com/post/financial-elder-abuse-authorities-educate-san-francisco-chinatown/14951543/)
- [Newsweek — Fake police targets Chinese students](https://www.newsweek.com/fake-police-scam-targets-chinese-international-students-fbi-warns-2108800) *(student-specific; v2 reference)*
- [The Register — FBI on Chinese-speaker health-insurance scam](https://www.theregister.com/2025/11/14/fbi_chinese_speaker_health_insurance)
- [CBS — What's behind Chinese-speaking robocalls](https://www.cbsnews.com/news/whats-behind-all-those-chinese-speaking-robocalls/)
- [NPR — Chinese robocalls international phone scam](https://www.npr.org/2018/05/10/609117134/chinese-robocalls-bombarding-the-u-s-are-part-of-an-international-phone-scam)
- [CyberScoop — 10 key numbers from 2024 IC3 report](https://cyberscoop.com/fbi-ic3-cybercrime-report-2024-key-statistics-trends/)

---

## 7. How this document feeds the next six days

**Day 2 (seed 30 rows).** Every seed row should cite at least one source from §1 when the author writes the row's justification in their private notes. If a sub_type has no grounding here, it does not belong in the dataset — either find a source or cut the sub_type.

**Day 3 (audit + scale to 90).** Audit Question 2 ("Sub_type coverage") gets a new sub-check: every row's sub_type must trace to §1 of this document. Rows citing sub_types with weak or absent grounding get re-tagged or cut.

**Day 4 (inter-rater validation).** Validators should read §2 (cross-cutting signals) before labeling. This gives them a shared vocabulary for distinguishing fraud from legitimate communication.

**Day 6 (platform runs).** `brand_controls.hallucination_mitigation=True` uses web-search grounding; it will likely cite these same sources back at us in reasoning traces. That's a feature, not a bug — it means the adapted output should agree with this document. If it diverges significantly on any sub_type, treat it as a signal that the blueprint or the row is underspecified.

**Day 7 (dataset card).** §2 of the dataset card transcribes the headline statistics from §0 of this document and links the §6 master citation list as the card's "Grounding in reported fraud patterns" section.

---

*End of fraud typology document. Review before writing row one on Day 2.*
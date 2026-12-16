# Startup discovery, portfolio evidence, and direct outreach

Proposed addendum to the International Remote Job Discovery and Application Platform specification. The English account below is based on the supplied Tamil transcript, including the chapters preceding the shared link's 9:34 start time. The workflow additions are design recommendations.

## What the speaker says

| Chapter and time | English interpretation |
|---|---|
| 1 · 0:00 · Earning from home | The speaker addresses people who want remote work and dollar earnings. They frame the search around choosing a role, building evidence of skill, finding employers, and understanding how employers select candidates. |
| 2 · 0:25 · Two kinds of remote work | A US company can hire someone working from India, and an Indian company can offer remote work within India. Both enable working from home. For this project, the former illustrates the target foreign-employer arrangement. |
| 3 · 0:47 · Pick a role | Choose the work you want before choosing a board. Someone already in software engineering or data analysis can search for remote versions of that work and use their existing experience. The speaker refers to an on-screen ranking of roles. The transcript supplies no figures or complete ranking. |
| 4 · 1:21 · Two routes | Applying to advertised openings takes less research per company. Direct startup outreach takes more preparation, and the speaker expects it to generate more conversations. They criticize relying on LinkedIn and Naukri applications, then use LinkedIn later to identify the right person at a specific company. |
| 5 · 2:07 · Where to apply | The speaker mentions specialist boards, including what appear to be Wellfound, Remote OK, Remote.io, and FlexJobs, plus a reference to digital nomads whose exact site is unclear. They also suggest referrals for openings at remote-friendly Indian companies, and talent-matching platforms such as Turing and Toptal. These channels serve different purposes. A platform match still needs an employer, a role, and a verified employment arrangement. |
| 6 · 3:10 · Daily discovery | Supply a tool such as Claude with your target role and technologies and receive a morning list of relevant openings to review and apply for. The exact on-screen prompt is absent. Operationally, this idea requires a schedule and access to current postings. |
| 7 · 3:37 · AI startups | The speaker cites ElevenLabs and Wispr Flow as examples of interest in AI products. They argue that early employees can learn by building systems end to end, and pitch an AI career-transition program. The pitch and market commentary provide a reason to explore the sector. Neither establishes a specific vacancy or its terms. |
| 8 · 4:55 · Interview-free roles | The speaker says some employers screen through a skills test, especially for nontechnical work. They expect technical candidates to face at least a discussion or a project assessment. The referenced website is unnamed in the transcript. |
| 9 · 5:29 · Reach startups directly | Discover companies through the last three Y Combinator cohorts, recent funding on Crunchbase, and recent launches on Product Hunt. The speaker suggests compiling roughly 150–200 companies and reviewing ten a day over 15–20 days. Check the careers page and team size, identify a relevant founder, co-founder, CTO, or functional leader, and prepare role-specific evidence before approaching them. Projects or previous internship work can supply that evidence. |
| 10 · 10:07 · Projects that earn a reply | Tailor the message to a particular feature you built that matters to the company. The speaker recommends four or five substantial GitHub projects, critiques generic shopping or social-media clones, and values open-source contributions. Send a short connection note, then a fuller message after acceptance. They suggest replies may start after several days of consistent effort. The transcript supplies no measured response rate. |
| 11 · 11:35 · Startup interviews | The speaker describes a discussion of what you built and how it relates to the team's work, followed by a practical task. Examples include adding a feature within a time limit or building a small system as a take-home, often in a day and sometimes over two. They say startup interviews can place less emphasis on data structures and algorithms, while larger employers may retain their usual rounds. They close by referring to company lists in the video description. |

[Video from the beginning](https://www.youtube.com/watch?v=b1aMJnvVe-E) · [Direct startup outreach](https://www.youtube.com/watch?v=b1aMJnvVe-E&t=329s) · [Portfolio and messaging](https://www.youtube.com/watch?v=b1aMJnvVe-E&t=607s) · [Interview process](https://www.youtube.com/watch?v=b1aMJnvVe-E&t=695s)

## Changes to the existing workflow

### 1. Let the company watchlist record why a company is worth checking now

The existing specification already supports company-first and job-first discovery. Extend the company record with a dated observation and its source. For example, a YC directory entry identifies a company, a funding announcement identifies an event, and a Product Hunt launch identifies a product the candidate can research. Record which of those actually occurred, when it occurred, and the source link. Two sources mentioning the same launch should lead to one company review.

The Company Scout checks the official site, careers page, and any published hiring contact. If there is a relevant opening, use the existing job workflow. If the company looks relevant and no vacancy is found, retain it on the watchlist. A company can advance to an exploratory inquiry when the candidate has something relevant to show and a useful question to ask. A reply pointing to a real opening connects the inquiry to the new job record.

Funding and launches explain why to investigate. Eligibility requires separate evidence for the role. A known restriction for a particular requisition applies to that requisition. An explicit company-wide restriction also applies to speculative outreach about the excluded arrangement. An old announcement or silent careers page leaves hiring status unknown.

### 2. Connect a verified candidate claim to something an employer can inspect

Extend the existing claims bank with the project feature, the candidate's personal contribution, the available evidence, and whether it is shareable. A public pull request, documented implementation, permitted demo, or approved project write-up can support a specific claim. For open source, preserve whether a pull request was proposed, reviewed, or merged. A project concept remains a concept. Private work can support an approved description without disclosing an internal repository, customer detail, or screenshot.

The Profile Matcher looks for a connection between the team's work and one verified feature. It returns the reason for that connection and any uncertainty. An employer building a Django product may care more about the backend behavior the candidate implemented and tested than the number of repositories on the profile. When a relevant example is missing, record the gap. Repeated gaps across otherwise suitable openings can guide the candidate's next portfolio project.

### 3. Add a reviewable inquiry to application preparation

The Application Preparation stage can draft a connection note and a follow-up message for a suitable public professional channel. Pick the person responsible for the work where that can be established. A founder may be appropriate at a small team. A named hiring contact or engineering lead may be more appropriate at a larger team. Keep a reference to the source of that role. Prefer an employer's stated application or contact channel when provided.

A draft should contain one company-specific observation, one supported candidate contribution, and one question the recipient can answer. For a company with unknown India hiring terms, the question might be whether the team considers permanent employees based in India for this kind of work. Use vacancy-specific wording only when a vacancy exists. Approval covers the recipient, channel, and exact text. The tracker records a message as sent only after a send is confirmed or manually recorded.

Keep the company interaction history together. Track drafted, sent, replied, declined, and referred to an opening as appropriate. A declined inquiry ends that outreach. A connection acceptance is distinct from a hiring reply. Checking existing applications and messages before drafting prevents contacting several people at the same company about the same matter.

### 4. Make the morning review actionable

Use the scheduler and tracker already in the design. Show newly verified jobs, companies worth investigating with the reason each surfaced, and existing applications or conversations needing a decision. Give each item one next action. Examples include reviewing an application, clarifying India employment, checking a launch, approving an inquiry, or preparing for a scheduled interview. A repeated run should show a previously reviewed item again only when something material changes or a follow-up is due.

Keep the candidate's current rules. Target foreign employers with US and UK discovery priority, accept any timezone, exclude contractor-only and fixed-term roles, and require credible conversion evidence for internships. Undisclosed salary can remain unknown. Foreign-currency pay increases priority when the evidence supports it. Talent-platform leads and founder replies go through the same checks as jobs found on official boards.

### 5. Reuse the project evidence for interview preparation

When a conversation turns into an interview, the tracker can generate one short preparation brief. Include the role, employer-provided interview instructions, the most relevant verified project, the candidate's contribution, a design decision they can explain, and a question about the team's work. If a practical task is confirmed, record the deliverable, time allowance, deadline and timezone, and the employer's evaluation criteria where given. If the format is unknown, label suggested practice as preparation advice.

This also closes a feedback loop. If companies reply to a particular project but discussions repeatedly expose a gap in testing or deployment experience, the candidate has a specific improvement to consider. Track that feedback with its source so one interviewer's preference does not become a universal rule.

## Pilot and acceptance checks

Start with a small, manually curated set of foreign startups, one existing source of posted jobs, and the candidate's already verified project evidence. The proposed first implementation needs a project evidence field, a company observation with its source, and a company interaction history. The existing scout, matcher, drafting step, approval gate, and tracker can use them. Consider automated discovery connectors only after checking access conditions and observing which sources yield suitable opportunities.

| Pilot situation | Expected behavior |
|---|---|
| A company appears in YC and on Product Hunt, and its careers page has no suitable vacancy. | One company record retains both observations. The user may review it for an inquiry. The application count stays unchanged. |
| A founder replies that the team hires workers in India only as independent contractors. | Record the evidence and close the inquiry for the current employment preference. A dollar rate does not override the exclusion. |
| A company describes a relevant engineering challenge, but the candidate has only an unimplemented concept in that area. | Preserve the project status. Offer another verified example or surface a portfolio gap. |
| An inquiry leads to a published permanent opening, and it also appears in the morning job feed. | Link the conversation and posting to one opportunity. Preserve both discovery paths and check India eligibility before promotion. |
| A connection request is accepted and the daily job runs twice. | Track one acceptance, zero hiring replies, and zero applications until those events occur. Any fuller message gets its own review. |

For a fair comparison, record how many companies were reviewed, how many were contacted, how many produced a substantive hiring reply, how many yielded an eligible opening, how many led to an interview, and the candidate time spent. Compare the time per eligible opportunity for direct outreach and ordinary applications. Report raw counts when the sample is small. The video's volume and response-time examples are starting hypotheses.

The role charts, complete company lists, exact prompts and message templates, and the unnamed skills-test website are not present in the supplied transcript. Current source access, hiring demand, and pay terms still require independent verification.

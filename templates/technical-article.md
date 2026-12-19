# Wednesday Technical Article — Editorial Template (LOCKED v1.0)

Approved by Pavan T on December 19, 2026. Use for every Wednesday technical article on pavanturlapati.com and its accompanying LinkedIn post. The structure, independent review and release gate are required. Adapt headings, depth, and examples to the subject; do not mechanically repeat language from a previous article. Changes to this standard require Pavan's approval.

## Article skeleton

Use the website's article frontmatter (title, descriptive summary, date, tags and `draft: true` during preparation; retain any publication metadata required by the site).

### Title and teaser
- A compelling, human opening: an idea, question, scenario or unexpected result. Start with why the reader should care, not assumed history of a prior article.
- Introduce the ambition, scope and actual result in plain language; clearly distinguish vision, prototype, and demonstrated capability.
- Invite the reader to continue. Link to a working demonstration or relevant evidence early if available, accurately labeled (published, live, prototype, etc.).

### 1. Problem statement
- Explain the problem, why it matters, who experiences it, context for first-time readers and constraints.
- State the objectives, including cost constraints when relevant. Define important terms.

### 2. Approach
- Explain the underlying decisions, principles and rationale before diving into tools.
- Clarify the roles of AI, conventional engineering and human judgment as applicable.

### 3. Solution and architecture
- Explain the actual solution end to end. Include a legible, accurate architecture diagram for system/pipeline articles, showing the inputs, major components, data/control flow, validation and outputs (and intended vs. operational stages when relevant).
- Describe component responsibilities, key integration decisions and relevant quality gates. For non-system topics, use a relevant logical model, workflow or diagram if it helps; explicitly explain if architecture is not applicable.
- Include concrete evidence, examples or working output; do not expose credentials, private assets or data. Distinguish verified outcomes from planned functionality.

### 4. Alternatives and trade-offs
- Compare plausible alternatives and explain why the chosen approach fits the goal. Prefer a concise table when meaningful.
- Do not imply that alternatives were tested unless they were. If there are no meaningful alternatives, briefly explain why rather than inventing them.

### 5. Advantages and limitations
- State practical benefits and realistic limitations, risks, manual review needs and cost assumptions.
- Quantify only when supported; distinguish measured results, estimates and aspirations. Avoid promotional overclaiming.

### 6. Technology stack (or methods/tools)
- Summarize each important technology or method and its role. Define less familiar terms.
- For conceptual topics, summarize the relevant techniques and tools instead of manufacturing a stack.

### 7. Summary and working result
- Recap what was achieved, the engineering lesson, what's still open and possible next steps.
- Link to verified output, source material or supporting evidence where available; do not claim a demo exists when it doesn't.

### 8. Feedback and connection
- End in Pavan's personal, conversational tone. Invite constructive feedback, suggestions, alternate approaches and questions; invite readers to reach out or connect.
- Credit/sign “— Pavan T”.
- Keep the conclusion short and sincere rather than formulaic.

## Independent review and release gate (required)

1. Prepare the complete draft and corresponding LinkedIn teaser using the skeleton. Keep the article in draft until its authorized publication date.
2. Assign a separate review agent to read the actual draft as a first-time reader with no prior context. Where possible, verify technical facts against the implementation and evidence; check official sources when necessary. The agent should review independently, not edit or publish the draft.
3. Ask the reviewer for a pass / needs revision / not applicable finding for **each** of the eight sections plus the title and teaser, with specific proposed fixes. Assess accessibility, clarity, factual accuracy, evidence/provenance, diagram correctness, alternatives and trade-offs, cost honesty, limitations, privacy, tone, feedback invitation, and whether LinkedIn copy matches the article. A numerical rating out of ten is optional and does not override material issues.
4. Fix substantive issues, check the revised draft (including links and any diagram) and have the reviewer re-check corrected items when needed. Resolve or clearly flag unverified claims; don't silently fabricate evidence. Seek Pavan's decision if a change materially alters the agreed message, scope or an approval. Do not publish while material review issues remain unresolved.
5. Validate draft status, date, canonical URL, title, teaser and any scheduled release script's assumptions. Record the reviewed article/teaser content hash and, where supported, have the release script reject unreviewed edits; dry-run before release. Respect existing publication approval and schedule; confirm actual website visibility and a LinkedIn post receipt separately after release, not merely that a job ran. Avoid duplicate posts. A scheduled post is not a published post.
6. Record review outcome, resolved changes, remaining caveats and readiness in the editorial status. Dot tracks readiness and verified publishing status, not editorial approval or posting.

## LinkedIn teaser

A brief standalone hook consistent with the article, followed by the problem or working result, a reason to read and an invitation for feedback/connection. Link to the scheduled article's canonical URL, with relevant hashtags if useful. Avoid unexplained prior-story references and unsupported claims. Follow the article's release authorization and the Wednesday schedule.

## First application

The initial reference article is [It Is YOU, Yet It Is Not YOU: My First Step Toward a Digital Twin](../src/content/articles/automating-the-weekly-video-mashup.md), scheduled December 23, 2026. Use it as a structural example, not a mandatory wording template. The established editorial objective is $0 additional spend unless Pavan approves otherwise.

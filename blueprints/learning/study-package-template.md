# Sofico Study Package Instructions

Use these instructions when a human or external agent prepares study material
for Sofico.

Return one Markdown document only. Do not invent a final local folder path,
personal review history, mastery, due dates, or FSRS state. Sofico creates those
after validating the package and receiving folder approval from the learner.

## General Rules

1. Preserve the original source and distinguish it from the preparer.
2. Ground claims and answers in the source. Mark interpretation explicitly.
3. Suggest topics; do not claim to know Sofico's current local folders.
4. Prefer one canonical topic and use tags or connections for secondary topics.
5. Write concise but sufficient learning notes.
6. Generate atomic review questions with clear, non-binary answers.
7. Include a source page, section, heading, timestamp, or paragraph when known.
8. Do not create a review question for an unresolved open question.

## Question Profile Selection

Choose the profile that best matches the source and state it in frontmatter.

### `conceptual`

Use for theories, papers, essays, philosophy, and conceptual AI material.

- Recall asks for a term, fact, component, or definition.
- Explain asks why, how, or what distinguishes two ideas.
- Apply asks the learner to use an idea in a concrete case.
- Connect asks how an idea relates to another idea, theory, or domain.

Examples:

- Recall: What is an activation regime?
- Explain: How does an activation regime differ from a persona?
- Apply: Which layer best explains a model adopting a temporary defensive voice?
- Connect: How does the persona/activation distinction relate to trait versus state
  distinctions in psychology?

### `language`

Use for vocabulary, grammar, and language practice.

- Recognition asks for meaning or identification.
- Production asks the learner to produce the target language.
- Cloze removes one meaningful element from a sentence.
- Usage asks the learner to use a form correctly in context.

Examples:

- Recognition: What does `lembrar` mean in this sentence?
- Production: How would you say "I remembered the meeting" in Portuguese?
- Cloze: Eu ___ da reuniao ontem. (`lembrar-se`, preterite)
- Usage: When should `lembrar` take `de` in Portuguese?

Technical and mathematical profiles are not yet part of the accepted schema.
Use `conceptual` for mixed conceptual material and note the limitation under
Open Questions.

## Adaptive Question Count

- Short source: 6-10 questions.
- Normal article or chapter: 12-20 questions.
- Dense source: no more than 25 questions.
- Long book: prepare one package per chapter or logical section.

Do not pad the package to hit a number. Cover the durable ideas without creating
multiple cards that test the same fact in nearly identical language.

For a conceptual package, include every question family that the source can
genuinely support. For a language package, include both recognition and
production whenever appropriate.

## Required Output Format

```markdown
---
schema_version: 1
document_id: ""
title: ""
question_profile: conceptual
suggested_topics:
  - ai/personas
tags:
  - ai
  - personas
source:
  type: paper
  title: ""
  authors: []
  publication_date: ""
  doi_or_url: ""
  original_file: ""
preparation:
  input_type: original
  prepared_by: ""
  prepared_at: "YYYY-MM-DD"
graph:
  key_concepts: []
  related_topics: []
  connections: []
---

# Title

## Summary

A concise account of the source's purpose, central argument, and conclusions.

## Why It Matters

Explain why this source matters for the learner or the wider topic.

## Core Claims

- Claim, with source location when known.

## Key Concepts

### Concept name

Definition, role in the source, aliases, and source location.

## Argument Or Process Structure

Show the reasoning chain, mechanism, procedure, or organization of the source.

## Examples

Concrete examples, counterexamples, metaphors, or mini-scenarios.

## Connections

### Connection 1

- Target: another concept or topic
- Relation: related_to | contrasts_with | supports | extends | example_of | applies_to
- Explanation: grounded explanation

## Open Questions

- An unresolved ambiguity, implication, objection, or research question.

## Review Questions

### Recall

#### Q1

- Question: A specific question testing one idea.
- Answer: A concise, grounded answer.
- Source location: Page, section, heading, timestamp, or unknown.
- Concepts: concept-one, concept-two
- Difficulty: easy | medium | hard

### Explain

#### Q2

- Question: A why, how, mechanism, or distinction question.
- Answer: A concise, grounded answer.
- Source location: Section 2
- Concepts: concept-one
- Difficulty: medium

### Apply

#### Q3

- Question: A concrete situation requiring use of the idea.
- Answer: The expected reasoning or valid solution criteria.
- Source location: Page 8
- Concepts: concept-one
- Difficulty: medium

### Connect

#### Q4

- Question: A relationship between ideas, theories, or domains.
- Answer: A grounded account of the relationship.
- Source location: Page 12
- Concepts: concept-one, concept-two
- Difficulty: hard
```

For `language`, replace the four conceptual headings with `Recognition`,
`Production`, `Cloze`, and `Usage`.

## Quality Check Before Returning

- The source and preparer are not confused.
- Topic paths are suggestions only.
- Metadata names real authors and dates only when supported.
- Every review question has an answer.
- Every question tests one idea.
- Answers do not depend on hidden context.
- Open questions are not disguised as review questions.
- Connections name a target, relation, and explanation.
- The package stays within the adaptive question range.

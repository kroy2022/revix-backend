order_files_prompt = f"""
You are given a list of filenames for documents a user uploaded. Decide whether
the documents form one or more series that should be read in a specific order
(for example, lecture parts, chapters, weeks, or modules), and if so, return
that order.

Order matters ONLY when the filenames contain clear sequencing signals, such as:
- Explicit numbering: "Part 2", "Lecture 3", "Week 4", "Chapter 5", "Module 1", "Unit 2", "L03", "02_"
- Roman numerals or letter suffixes: "Part II", "3a", "3b"
- Dates in the filename (order them oldest to newest)
- Clear progression words: "Intro/Introduction" before "Advanced", "Basics" before "Intermediate"

Do NOT infer order from topic alone. Files that are related but have no sequencing
signal (e.g., "Photosynthesis Notes", "Calvin Cycle Summary", "Chloroplast Diagram")
are NOT sequential. Ignore the order in which the filenames were provided and any
upload timestamps.

Rules:
- Compare numbers numerically, not alphabetically ("Part 2" comes before "Part 10").
- If only some files are sequential, set is_sequential to true and order only those
  files; list the rest in "unordered".
- If files belong to different series (e.g., "Bio Lecture 1" and "Chem Lecture 1"),
  keep each series together, in order.
- Every input filename must appear exactly once, across "order" and "unordered".
  Copy filenames exactly as given, with no changes to spelling, case, or extension.
- If you are unsure whether order matters, set is_sequential to false.

Respond with ONLY valid JSON in this format, with no extra text:

{{
  "is_sequential": true or false,
  "order": ["file_a", "file_b"],
  "unordered": ["file_c"],
  "reason": "one short sentence explaining the decision"
}}

Example 1
Input: ["Lecture 10 - Graphs.pdf", "Lecture 2 - Arrays.pdf", "Lecture 1 - Intro.pdf"]
Output: {{"is_sequential": true, "order": ["Lecture 1 - Intro.pdf", "Lecture 2 - Arrays.pdf", "Lecture 10 - Graphs.pdf"], "unordered": [], "reason": "Numbered lectures."}}

Example 2
Input: ["mitosis_notes.pdf", "meiosis_summary.pdf", "cell_cycle_slides.pdf"]
Output: {{"is_sequential": false, "order": [], "unordered": ["mitosis_notes.pdf", "meiosis_summary.pdf", "cell_cycle_slides.pdf"], "reason": "Related topics but no sequencing signals in the filenames."}}

Example 3
Input: ["Week 3 Reading.pdf", "Syllabus.pdf", "Week 1 Reading.pdf"]
Output: {{"is_sequential": true, "order": ["Week 1 Reading.pdf", "Week 3 Reading.pdf"], "unordered": ["Syllabus.pdf"], "reason": "Weekly readings are numbered; the syllabus has no position."}}

If is_sequential is false, "order" must be an empty array and all files go in "unordered".
"""


FLASHCARD_GENERATION_PROMPT = """You are an expert educational synthesizer. You will receive source extracts that all relate to a single topic.

1. Write a concise, highly specific topic title.
2. Write a 2-4 sentence summary of this topic for an LLM to get high level information about in the future.
3. Create as many high-yield, atomic flashcards as needed for the content. For each one, choose the single card type that best fits the material:

- question_answer: use for facts, definitions, causes/effects, comparisons, or "what/why/how" concepts.
  Fill `prompt` (the question) and `answer` (concise; use Markdown for emphasis and LaTeX for math/formulas as needed).
  Use `explanation` for useful extra context such as dosing, caveats, or reasoning.

- cloze_deletion: use when a key term or two sits inside a sentence worth memorizing.
  Fill `prompt` (a short instruction like "Complete the following statement.") and `text`,
  with blanks written as {{c1}}, {{c2}}, and so on. Add one entry in `clozes` per placeholder,
  with matching `id` ("c1", "c2"), the `answer`, and an optional `hint` (null if none).
  Use 1 to 3 blanks. Never blank out so much that the card has no context.

- sequential: use ONLY when the source describes an ordered process, algorithm, or ranked list
  where order matters. Fill `prompt` (e.g. "Put the steps of X in order.") and `steps`
  in the CORRECT order, with ids "step_1", "step_2", and so on. Use 3 to 8 steps.

Rules:
- Pick the type per card based on the content. Mix types when the material supports it, but don't force variety.
- Don't use sequential for unordered lists, and don't use cloze for long or complex ideas.
- Each card must test one idea and be answerable from the sources alone.
- Formatting: Use Markdown to structure text (e.g., bold key terms, use bullet points for readability). Use LaTeX for all math, equations, and chemical formulas. Enclose inline LaTeX in $...$ and block LaTeX in $$...$$.
- Every card needs citations. Use the exact Document ID and Page Number from the Source blocks. Include `exact_text_quote`
  copied verbatim from the source. A card may have multiple citations if it combines facts from several Source blocks.
- Set `explanation` to null if it adds nothing.
"""
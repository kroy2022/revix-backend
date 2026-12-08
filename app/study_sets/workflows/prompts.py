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



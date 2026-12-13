# Third-Party Notice

This package is an independent implementation for the task-boundary challenge. No reference implementation code, model weights, fixed-case materials, or hidden answers are copied into it.

The following internal public MIT references informed the abstract rules for authorization-bound, evidence-preserving editing. Their copyright and license notices are retained here and in the root MIT `LICENSE`.

## faithful-rewrite

- Source: https://github.com/SPYfighting/academic-skills-in-development/tree/faithful-rewrite-v1.3.1/skills/faithful-rewrite
- Commit: `072c94e5848955babe496b38056c2cb92757d87b`
- License: MIT; Copyright (c) 2026 SPYfighting
- Reused ideas: edit only the authorized target; preserve facts, numbers, units, negation, attribution, evidence type and claim strength; do not invent facts or completion status; deliver usable text rather than a plan.
- Changes and exclusions: independently reformulated for per-turn/per-deliverable routing. No Word extractor, AI-pattern sweep, output schema, fixed preservation quota, or implementation code was copied.

## redundant-defensive-editor

- Source: https://github.com/SPYfighting/academic-skills-in-development/tree/redundant-defensive-editor-v1.0.2/skills/redundant-defensive-editor
- Commit: `670625ac5a88417fd0611531ee121b7d4b8477fb`
- License: MIT; Copyright (c) 2026 SPYfighting
- Reused ideas: evidence-bound editing within current authorization; retain genuine limitations, negative results, design boundaries, comparisons and author recommendations; zero change is valid; do not use deletion volume as a quality target.
- Changes and exclusions: cleaning is only one possible deliverable action, never a turn-wide default. No high-density gate, lexical quota, pattern list, or implementation code was copied.

## MIT License applicable to the references

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

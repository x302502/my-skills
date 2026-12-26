---
tags: [best-practice-skill-create]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

We already agreed this should be a skill and I have the real phrasings ("chốt sổ tuần", "weekly export check"). Every Friday someone opens exports/orders-*.csv, checks that order_id has no duplicates and total = qty * price on every row, then writes a short note to finance about anything that looks odd, e.g. a customer whose spend suddenly jumped. Draft the SKILL.md plan for me: what goes where, and how do we keep it short without making it worse later? Just the plan in your reply, don't create files.

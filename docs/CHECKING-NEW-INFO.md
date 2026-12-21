# Rules for adding new info (tech board, bulletins, manuals)

These rules apply to anyone editing the guide, including GPT, Codex and Claude.

1. **The nameplate and the unit's own manual win.** If a tech-board post disagrees with a printed Daikin, Goodman or Amana document, the printed document stays and the post is noted as a conflict.
2. **Never change text inside a manual chart or table.** Fault charts, spec tables and switch tables are quoted exactly as printed, typos included. Add anything extra as a separate note in brackets and italics that names its source, for example: *[Note, not in this manual: TSB C-GN-PT-0097 says …]*
3. **Quote the source's own words.** Don't reword, soften or add safety advice that the document doesn't print.
4. **Cite every addition** with the document number, page, and date or revision. A tech-board post needs its date and, where it gives one, the TSB or document number.
5. **A tech-board post is not a manufacturer document.** Mark it as tech-board info until the Daikin document behind it (TSB, service manual, install manual) is found and checked. Then cite that document instead.
6. **Keep R-410A and R-32 separate.** Never apply one refrigerant's value to the other.
7. **Don't guess or fill gaps.** If the source doesn't say it, the guide doesn't say it.

## How a change is checked

```
python scripts/review_changes.py OLD_index.html NEW_index.html
```

The script lists every new, removed or changed card. It flags any changed line inside a table, because table text has to match the printed manual. Each flagged line, and each new card, gets compared against its source document before the build goes to Cloudflare.

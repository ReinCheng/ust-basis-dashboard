# UST Cash-Futures Basis Dashboard

Design and implementation plan for a dashboard that ranks, for every Treasury
futures contract, the best cash-futures basis trade available now, with locked
P&L, expected P&L and loss under stress.

Plan version 2, dated 9 December 2026.

## Files

| File | What it is |
| --- | --- |
| `UST_Basis_Dashboard_Design_and_Implementation_Plan.pdf` | The plan, 34 pages, with rendered formulas and the three diagrams. Read this one. |
| `UST_Basis_Dashboard_Design_and_Implementation_Plan.md` | The same plan as Markdown, formulas in LaTeX source. Hand this one to the model that writes the code. The three diagrams are text placeholders that point to the PDF. |
| `basis_test_values.py` | Reproduces the plan's test values: CME's seven published conversion factors, test cases A to C, and case A as a $100 million position. |

## Run the test values

Python 3, standard library only.

```bash
python3 basis_test_values.py
```

Every CME line ends in `OK`. The printed values for cases A to C match the
tables in the plan's calculation specification, and the position figures match
"Case A as a position" to the dollar.

## Read before use

- Prices in the test cases are hypothetical. Dates, day counts and conversion
  factors are exact.
- The reference parameters for a mid-sized bank desk (haircut, funding spread,
  balance-sheet charge, limits) are planning assumptions, not sourced figures.
  Replace them with the desk's own numbers.
- The match against Bloomberg for IRR and net basis has to be checked inside
  the firm; it could not be checked here.
- The open questions are listed at the end of the plan.

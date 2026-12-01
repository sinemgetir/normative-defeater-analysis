# SLEEC defeater analysis

Code and results for the defeater analysis in *Engineering Normative
Correctness for AI-enabled Systems* (submitted to IEEE Computer).

The analysis counts **order-dependent defeater pairs** in published SLEEC
rule sets: two defeaters (`unless` clauses) of the same rule such that

1. both can apply in the same state (checked with the Z3 SMT solver): some
   assignment of values to the measures satisfies the rule's trigger and
   both defeater conditions, respects the declared relations between
   measures, and makes no later defeater apply; and
2. they prescribe different outcomes: different responses, or one response
   and one cancellation of the obligation.

In such a state, clause order alone decides the outcome.

## Requirements

Python 3.10 or later, Git, and

```
pip install -r requirements.txt
```

## Reproducing the results

```
./run_all.sh
```

The script clones the [LEGOS-SLEEC](https://github.com/NickF0211/LEGOS-SLEEC)
repository at commit `8e8c602b387e43f6611d69d45e0fcbd6013b2623` (the version
analysed), runs the validation tests, analyses the corrected and initial
versions of the nine case-study rule sets, classifies the measures, and
writes everything to `results/`. The rule sets and the grammar
(`sleec-gramar.tx`) are used from that repository and are not redistributed
here.

## Expected results (corrected rule sets)

| Quantity | Count |
|---|---|
| Rules | 280 |
| Rules with two or more defeaters | 25 |
| Defeater pairs in these rules | 78 |
| Pairs that can apply in the same state | 75 |
| ... with the same outcome | 43 |
| ... with different outcomes (order-dependent) | 32 |
| Rules with an order-dependent pair | 13 |
| Order-dependent pairs whose prevailing condition is estimated | 21-28 |

The initial (pre-correction) rule sets contain the same 32 order-dependent
pairs in 13 rules.

## Files

| File | What it does |
|---|---|
| `defeater_pairs.py` | Parses the rules (textX), forms every pair of defeaters within a rule, checks with Z3 whether both can apply in the same state, compares outcomes, and classifies the overlap as nested or crossing. One output row per file; `--verbose` lists every order-dependent pair. |
| `classify_pairs.py` | Labels each measure as observed (O), estimated (E) or ambiguous (A), and counts the order-dependent pairs whose prevailing (later) condition is estimated. The labels are in the `LABEL` dictionary at the top of the file. |
| `tests/` | Five rules with known answers (see below). |
| `rulesets/jss_rad_table7.sleec` | The RAD rules of Table 7 in Getir Yaman et al., *J. Syst. Softw.* 220 (2025) 112229, transcribed from the paper. |
| `results/` | Output of `run_all.sh`, as used in the article. |

Output columns of `defeater_pairs.py`: file, rules, defeaters, rules with two
or more defeaters, pairs, overlapping pairs with the same outcome,
order-dependent pairs, rules with an order-dependent pair, crossing pairs,
rules with a crossing pair.

### Validation tests

| Test | Rule | Expected |
|---|---|---|
| `t1_care` | care-robot fall rule (article, Listing 1) | 1 order-dependent pair |
| `t2_exclusive` | mutually exclusive scale values | 0 |
| `t3_same` | both defeaters cancel the obligation | 1 overlap with the same outcome, 0 order-dependent |
| `t4_relation` | overlap excluded by a declared relation | 0 |
| `t5_shadow` | a third defeater covers the overlap of the first two | (d1, d2) not counted; 2 nested pairs |

## Assumptions and limitations

- Measures are independent unless the rule set declares a relation, so a
  state found by the solver may be impossible in practice; the counts are
  upper bounds.
- Responses are compared as text.
- Numeric measures are modelled as integers.
- The observed/estimated labels are the authors' judgment from the measure
  names; the range 21-28 reflects counting the four ambiguous measures as
  observed or as estimated.
- Only defeaters within one rule are compared.
- An order-dependent pair is not an error: it marks a state whose outcome is
  fixed by clause order, without a recorded stakeholder decision.

## License
MIT (see `LICENSE`). The SLEEC rule sets are not redistributed here; they
remain subject to the terms of the
[LEGOS-SLEEC repository](https://github.com/NickF0211/LEGOS-SLEEC).

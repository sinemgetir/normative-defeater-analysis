#!/usr/bin/env bash
# Reproduce all results reported in the paper.
# Fetches the LEGOS-SLEEC rule sets at the commit used for the analysis.
set -euo pipefail
LEGOS_COMMIT=8e8c602b387e43f6611d69d45e0fcbd6013b2623
HERE="$(cd "$(dirname "$0")" && pwd)"
L="$HERE/LEGOS-SLEEC"
OUT="$HERE/results"
if [ ! -d "$L" ]; then
  git clone https://github.com/NickF0211/LEGOS-SLEEC "$L"
fi
git -C "$L" checkout -q "$LEGOS_COMMIT"
G="$L/sleec-gramar.tx"
CASES="ALMI/ALMI ASPEN/aspen Autocar/Autocar BSN/BSN CSI/CSI DAISY/Daisy gdpr/DPA dressingAssist/DRESSASSIST safescade/safescade"
CORRECTED=(); INITIAL=()
for c in $CASES; do
  d="${c%/*}"; b="${c#*/}"
  f="$L/$d/$b-corrected.sleec"; [ -f "$f" ] || f="$L/$d/$b-Corrected.sleec"
  CORRECTED+=("$f"); INITIAL+=("$L/$d/$b.sleec")
done
mkdir -p "$OUT"
echo "== Validation tests"
python3 "$HERE/defeater_pairs.py" "$G" "$HERE"/tests/*.sleec | tee "$OUT/tests.tsv"
echo "== Corrected rule sets (Steps 1-4)"
python3 "$HERE/defeater_pairs.py" "$G" "${CORRECTED[@]}" > "$OUT/corrected.tsv"
python3 "$HERE/defeater_pairs.py" "$G" "${CORRECTED[@]}" --verbose > "$OUT/corrected_verbose.txt"
cat "$OUT/corrected.tsv"
echo "== Initial rule sets (same pairs expected)"
python3 "$HERE/defeater_pairs.py" "$G" "${INITIAL[@]}" | tee "$OUT/initial.tsv"
echo "== Step 5: observed/estimated labels"
python3 "$HERE/classify_pairs.py" "$OUT/corrected_verbose.txt" | tee "$OUT/classified_pairs.txt"
echo "== JSS RAD rules (Table 7)"
python3 "$HERE/defeater_pairs.py" "$G" "$HERE/rulesets/jss_rad_table7.sleec" --verbose | tee "$OUT/jss_table7_result.txt"

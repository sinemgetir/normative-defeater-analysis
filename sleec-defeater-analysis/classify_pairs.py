"""
Classify the order-dependent defeater pairs by epistemic status of
their conditions.

Labels (judgment, to be confirmed by the case-study authors):
  O = observed or recorded (configuration, map, record, explicit input)
  E = estimated (perception, inference, assessment, interpretation)
  A = ambiguous (depends on how the system obtains it)

A pair is "epistemically decided" if the condition of the LATER defeater
(the one that wins when both apply) contains an estimated measure:
an estimate then decides which norm prevails.

Usage: python3 -I classify_pairs.py corrected_verbose.txt
"""
import re
import sys

LABEL = {
    # estimated: perception, inference, assessment
    "userCompetenceIndicator": "E", "medicalEmergency": "E",
    "withholdingActivityPhysicalHarm": "E", "riskLevel": "E",
    "humanInRoute": "E", "humanTooClose": "E",
    "wildlifeInteractswithDrone": "E", "wildlifeDisturbed": "E",
    "userUnderDressed": "E", "userDistressed": "E",
    "environmentClear": "E", "ambulanceNextToCar": "E",
    "withinLane": "E", "medicationAdverseEffects": "E",
    "medicationRisk": "E",
    # estimated: interpretation of the user's communication
    "consentIndicatorisWithdrawn": "E", "consentIndicatorisRevoked": "E",
    "userDirectsOtherwise": "E", "userAdvices": "E",
    # observed or recorded
    "consentIndicatorRequired": "O", "multipleLanes": "O",
    "laneExists": "O", "routeAvailable": "O", "userNameUnknown": "O",
    "languagePreferenceAvailable": "O", "userRequestedLaneChange": "O",
    # ambiguous
    "consentGranted": "A", "userRequiresAdaptiveClothing": "A",
    "bumpHuman": "A", "clothingItemNotFound": "A",
}


def measures(s):
    return re.findall(r"\{([A-Za-z_0-9]+)\}", s)


def has_est(ms, ambiguous_as):
    return any(LABEL[m] == "E" or (LABEL[m] == "A" and ambiguous_as == "E")
               for m in ms)


def main(path):
    lines = [l.strip() for l in open(path)]
    pairs, rule, case = [], None, None
    i = 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("== "):
            case = l[3:].strip().split("/")[-1]
        elif l.endswith(":") and not l.startswith("earlier") and not l.startswith("later"):
            rule = l[:-1]
        elif l.startswith("earlier:"):
            earlier = l[len("earlier:"):].strip()
            later = lines[i + 1][len("later  :"):].strip()
            pairs.append((case, rule, earlier, later))
            i += 1
        i += 1

    unknown = {m for _, _, e, l in pairs for m in measures(e) + measures(l)
               if m not in LABEL}
    if unknown:
        print("UNLABELLED:", sorted(unknown))
        return

    print("pairs:", len(pairs))
    for amb in ("O", "E"):
        later_est = [p for p in pairs if has_est(measures(p[3]), amb)]
        any_est = [p for p in pairs
                   if has_est(measures(p[2]) + measures(p[3]), amb)]
        rules_later = {(p[0], p[1]) for p in later_est}
        print("ambiguous treated as {}: later condition estimated in {}/{} pairs "
              "({} rules); some condition estimated in {}/{} pairs".format(
                  amb, len(later_est), len(pairs), len(rules_later),
                  len(any_est), len(pairs)))
    print()
    print("pair-by-pair (later condition labels):")
    for c, r, e, l in pairs:
        lab = lambda s: ",".join(m + "=" + LABEL[m] for m in measures(s))
        print("{:12s} {:8s} | earlier: {} | later: {}".format(c, r, lab(e), lab(l)))


if __name__ == "__main__":
    main(sys.argv[1])

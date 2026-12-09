import re
import logging

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from models import Result, C, A, W, N
from tools import Tools, REF
from rules import business_deadline, positive_days


logger = logging.getLogger(__name__)


REASONS = {
    "4": "Review and correct the inconsistent modifier.",
    "11": "Have coding verify the diagnosis and procedure pointers, then resubmit.",
    "16": "Correct missing or invalid billing information using the remittance remark.",
    "18": "Duplicate claim: work the original line if necessary; do not resubmit.",
    "22": "Bill the primary payer and attach its remittance to the corrected claim.",
    "29": "Timely filing denial is provider liability; request a write-off.",
    "45": "Contractual adjustment; no additional billing is indicated.",
    "50": "Appeal with clinical records and the ordering provider rationale.",
    "97": "Service is included in another adjudicated procedure; do not rebill.",
    "197": "Appeal with a retro-authorization request and supporting clinical records.",
    "204": "Non-covered service without a signed waiver; request a write-off.",
    "252": "Attach the requested documentation and resubmit."
}


class Agent:

    def __init__(self, tools, advisor=None):

        self.tools = tools
        self.advisor = advisor

    def triage(self, line_id):

        row = self.tools.claim(line_id)

        def result(action, reason, citations,
                   deadline=None, status="READY"):

            return Result(
                line_id=line_id,
                action=action,
                deadline=deadline,
                status=status,
                reason=reason,
                citations=citations
            )

        def review(reason, citations):

            return result(
                None,
                reason,
                citations,
                status="NEEDS_REVIEW"
            )

        # 1. Validate claim status

        if row["status"] == "CLOSED":

            return result(
                N,
                "Already worked; do not reopen automatically.",
                ["data/README.md"]
            )

        if row["status"] != "OPEN":

            return review(
                "Unrecognized queue status; verify with a senior biller.",
                ["data/README.md"]
            )

        # 2. Validate amount, dates and payer

        try:

            amount = Decimal(
                row["billed_amount"]
                .replace("$", "")
                .replace(",", "")
            )

            if not amount.is_finite():
                raise ValueError("Invalid amount")

            if amount < 0:

                return result(
                    N,
                    "Credit adjustment; no denial work is needed.",
                    ["data/README.md"]
                )

            dos = date.fromisoformat(row["dos"])
            denied = date.fromisoformat(row["denial_date"])

            if not dos <= denied <= self.tools.as_of:
                raise ValueError("Invalid chronology")

            payer = self.tools.payer(row["payer_name"])

            policy_path, policy = self.tools.policy(
                payer["payer_id"], dos
            )

        except (KeyError, ValueError, InvalidOperation, OSError):

            return review(
                "Missing or invalid claim or payer information; verify source data.",
                ["data/README.md"]
            )

        # 3. Retrieve denial guidance

        code = row["carc"]

        if code not in self.tools.codes:

            return review(
                f"CARC {code} is not in the approved reference; ask a senior biller.",
                [REF + "#working-a-denied-line"]
            )

        citations = [
            REF + "#carc-" + code,
            policy_path
        ]

        modifiers = set(row["modifiers"].split(";"))

        # 4. Apply payer-specific overrides

        if code == "236":

            if payer["payer_id"] == "PYR-103" and "59" in modifiers:

                action = C

                reason = (
                    "Replace modifier 59 with the applicable X modifier "
                    "after verifying distinct service documentation; resubmit."
                )

            elif modifiers & {"59", "XE", "XS", "XP", "XU"}:

                action = A

                reason = (
                    "Verify distinct service documentation "
                    "and appeal with the records."
                )

            else:

                action = C

                reason = (
                    "Verify distinct services, then add a payer-accepted "
                    "NCCI modifier and resubmit."
                )

        elif code == "197" and policy_path.endswith("_v2.md"):

            action = W

            reason = (
                "Bluebonnet version 2 does not accept retro-authorization; "
                "request a provider write-off."
            )

        else:

            match = re.search(
                r"Usual next step:\*\* (CORRECT_AND_RESUBMIT|APPEAL|WRITE_OFF_REQUEST|NO_ACTION)",
                self.tools.codes[code]
            )

            if not match or code not in REASONS:

                return review(
                    "No supported action in the approved reference.",
                    citations
                )

            action = match[1]
            reason = REASONS[code]

        # 5. Optional LLM advisor

        if self.advisor is not None:

            guidance = self.tools.codes[code]

            section = {"197": "3", "236": "5"}.get(code)

            if section:

                match = re.search(
                    r"^## " + section + r"\. .*?$(.*?)(?=^## |\Z)",
                    policy,
                    re.M | re.S
                )

                if match:

                    guidance += "\nPayer-specific policy:\n" + match[1]

            proposed = self.advisor.recommend(
                code,
                payer["payer_id"],
                modifiers,
                guidance
            )

            if proposed == action:

                action = proposed

            elif proposed is not None:

                logger.warning(
                    "Advisory action disagrees with policy; using policy rules"
                )

        # 6. Use RARC to provide actionable reasons

        if code == "16":

            hints = {
                "M76": "Verify the missing or invalid diagnosis.",
                "M127": "Attach the missing medical record.",
                "N290": "Verify the rendering provider identifier.",
                "MA130": "Supply complete and correct claim information."
            }

            hint = hints.get(row.get("rarc", ""))

            if hint:

                reason = hint + " Resubmit the corrected claim."

                citations.append(
                    REF + "#remittance-advice-remark-codes"
                )

        # 7. Calculate action deadline

        deadline = None

        try:

            if action == C:

                days = positive_days(payer["timely_filing_days"])

                deadline = dos + timedelta(days=days)

            elif action == A:

                days = positive_days(payer["appeal_window_days"])

                if payer["window_type"] == "business":

                    holidays = {
                        date.fromisoformat(d)
                        for d in re.findall(
                            r"^\| (\d{4}-\d{2}-\d{2}) \|",
                            policy,
                            re.M
                        )
                    }

                    if not holidays:

                        return review(
                            "Missing business-day holiday calendar.",
                            citations
                        )

                    deadline = business_deadline(
                        denied, days, holidays
                    )

                elif payer["window_type"] == "calendar":

                    deadline = denied + timedelta(days=days)

                else:

                    return review(
                        "Unrecognized appeal window type.",
                        citations
                    )

        except (ValueError, KeyError, TypeError, OverflowError):

            return review(
                "Invalid payer filing or appeal window; verify policy configuration.",
                citations
            )

        # 8. Check deadline expiry

        if deadline is not None:

            citations += [
                REF + "#working-a-denied-line",
                "data/payers.csv"
            ]

            if deadline < self.tools.as_of:

                action_name = (
                    "appeal" if action == A else "corrected claim"
                )

                reason = (
                    f"The {action_name} window expired on "
                    f"{deadline.isoformat()}; request a write-off."
                )

                action = W
                deadline = None

        # 9. Enforce human approval

        status = "READY"

        if action == W:

            citations.append("data/README.md#write-off-approval")

            if amount > Decimal("500.00"):

                status = "PENDING_APPROVAL"

                reason += " Obtain revenue-cycle manager approval."

        # 10. Return validated response

        return result(
            action,
            reason,
            citations,
            deadline,
            status
        )

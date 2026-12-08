"""Quickstart example for cbpr-gate."""

from cbpr_gate import match_payee_name, validate_iban, validate_uetr


def main() -> None:
    iban = validate_iban("DE89370400440532013000")
    uetr = validate_uetr("97ed4827-7b6f-4491-a06f-b548d5a7512d")
    vop = match_payee_name("Acme Precision GmbH", "ACME PRECISION GMBH")
    print(f"IBAN: {iban.valid} | UETR: {uetr} | VoP: {vop.outcome.value}")


if __name__ == "__main__":
    main()

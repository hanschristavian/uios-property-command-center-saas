# Auth MFA Recovery Operations Drill

Date: 2026-05-31

Status: Local drill implemented. External/client-specific approval is still required before paid branch pilot.

## Purpose

This drill proves that the SaaS repo has local MFA routes, schema, tests, docs, and safety checks needed for a controlled rollout. It does not prove a client has approved MFA policy, SSO waiver, or support recovery ownership.

## Command

```bash
make mfa-recovery-drill
```

Equivalent:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/mfa_recovery_drill.py
```

Strict policy mode:

```bash
MFA_ROLLOUT_APPROVED=1 \
MFA_RECOVERY_OWNER="Named owner" \
SSO_DECISION="deferred for first branch pilot" \
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/mfa_recovery_drill.py --require-policy
```

## Expected Local Verdict

Without policy environment variables, the expected verdict is:

```text
MFA_RECOVERY_DRILL_LOCAL_PASS_POLICY_BLOCKED
```

That is not a code failure. It means local MFA foundation is present but paid-pilot rollout evidence is not supplied.

## Checks

The drill checks:

- MFA docs exist;
- MFA API routes are registered;
- forbidden send routes do not exist;
- MFA model markers exist;
- MFA Alembic migration exists;
- focused MFA tests pass;
- no obvious real secrets are present;
- apps/packages do not depend on old UIOS runtime;
- policy evidence variables are present only in strict policy mode.

## Report Artifacts

- `results/auth/mfa_recovery_drill/latest.json`
- `results/auth/mfa_recovery_drill/latest.md`
- timestamped JSON/Markdown copies in the same folder.

## Manual Recovery Rehearsal

Before paid pilot, rehearse with a non-customer demo account:

1. Login with password.
2. Enable MFA from `/account/security`.
3. Save recovery codes outside the repo.
4. Logout.
5. Login again and confirm password alone creates MFA challenge with no session.
6. Verify login with TOTP.
7. Logout.
8. Login again and verify with one recovery code.
9. Confirm that recovery code cannot be reused.
10. Disable MFA only after identity/support reason is recorded.

## Stop Conditions

Do not launch paid pilot if:

- MFA route or model checks fail;
- focused MFA tests fail;
- no-send route scan fails;
- old UIOS runtime dependency appears;
- support cannot name an MFA recovery owner;
- SSO decision is missing;
- external security review is missing or failed.

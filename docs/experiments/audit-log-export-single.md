# Product Roast Arena: Scheduled audit-log export

**Decision:** Ready for engineering?  
**Verdict:** Rework

## The Referee

**Biggest tension.** Moving from pasted credentials to role assumption (SEC-1) removes the main security risk and also eases setup, but it needs a connection test and validation flow (UX-1) that the spec does not yet include. Likewise, richer failure handling (ENG-1) needs admin-facing status and alerting (ENG-2, UX-2), which widens the scope.

**Top fixes**

1. Replace pasted static credentials with cross-account role assumption using an external ID, or at minimum specify encrypted write-only storage and least-privilege scoping, and add a test-connection step (SEC-1, UX-1).
2. Define the export watermark and failure semantics: the failed window is included in the next run, retries are capped with backoff, and permanent errors are surfaced, with an export history and failure alerts for admins (ENG-1, ENG-2, UX-2).
3. Specify which admin role can configure exports, audit-log all changes to the export destination and credentials, and state the privacy and data-residency obligations for personal data in exports (SEC-2, SEC-3).

**Next move.** Hold a short design review with security to decide on role assumption versus stored credentials, then revise the spec with the failure and status model.

**Unanswered question.** How will credentials be stored and scoped, and can the design use cross-account role assumption instead of pasted keys?

**Raised by more than one critic**

- Failures in the export would go unnoticed because there is no status view, history or alerting, so admins and operators would find out only when data is missing. (ENG-2, UX-2, ENG-1)
- Credential handling is risky and hard to use: pasted static keys are a security exposure and cannot be validated before a run fails. (SEC-1, UX-1)

**Rules applied**

- A critic found a Critical issue, so Proceed is not allowed.

## The critics

### The Skeptical Buyer · Business & Customer · Minor

Plausible enterprise feature, but the spec offers no evidence of demand and no cost model.

- **BUS-1** · Demand · Missing information: The spec gives no customer requests, deal blockers or SIEM-integration use cases to show who wants this. Audit-log export is a common enterprise requirement, so demand is plausible, but it is unproven here. It is also unclear which plan tier gets it.
- **BUS-2** · Cost · Missing information: Hourly exports of every event with no filtering could be large for high-volume tenants. The spec does not say who pays for the compute and egress, or whether there are volume limits or plan gating.

**Must answer:** Which customers or deals are asking for this, and which plan tier will it be gated to?

### The 3 AM Engineer · Engineering · Major

The failure model is too thin: a failed export has no defined recovery, and events can be lost or duplicated.

- **ENG-1** · Failure handling · Explicit issue: Retrying only at the next scheduled time is ambiguous. It does not say whether the next export covers the gap, so events could be dropped. It also has no backoff or retry cap. Permanent failures such as a revoked credential or a deleted bucket would fail silently every cycle.
  - Evidence: "If an export fails, it is retried at the next scheduled time."
- **ENG-2** · Monitoring · Missing information: No alerting or admin-visible failure status is specified, and no export history exists. Nobody would know exports stopped until an auditor asks for the missing data.
- **ENG-3** · Performance · Potential risk: "Every audit event since the previous export" is unbounded. A large backlog after an outage, or a high-volume tenant, could produce huge files and long-running jobs. There is no file splitting, size limit or checkpointing. Exactly-once or at-least-once semantics and the watermark mechanism are undefined.

**Must answer:** What is the cursor/watermark mechanism, and does a failed export's window get included in the next run without loss or duplication?

### The Impatient User · UX & End User · Major

Setup is a manual gauntlet, and failures would be invisible to the admin.

- **UX-1** · Setup · Explicit issue: Admins must paste credentials by hand, and the first export cannot run until three fields are configured. There is no way to test the connection, validate the bucket or preview a sample file. Mistakes would surface only after a scheduled run fails.
  - Evidence: "Exports are written using credentials the admin pastes into the settings page."
- **UX-2** · Workflow fit · Missing information: No run-now option, failure notification or status view is described. An admin with a compliance deadline cannot tell whether the export worked or trigger one manually.
- **UX-3** · Clarity · Missing information: The spec does not say what timezone applies to the schedule, what time hourly or daily runs fire, or what the files will be named. That makes it hard to build downstream ingestion on top of them.

**Must answer:** How will an admin know that their configuration works before relying on it, and how will they learn when it breaks?

### The Gatekeeper · Security & Compliance · Critical

Long-lived pasted credentials plus bulk personal data leaving the platform, with no controls specified.

- **SEC-1** · Data exposure · Explicit issue: Pasted static AWS credentials are a high-risk pattern. The spec does not say how they are stored (encryption, secrets manager), whether they are masked or write-only after entry, or that they are scoped to least privilege. A leak would grant write access to a customer bucket. Role assumption with an external ID is the safer standard.
  - Evidence: "Exports are written using credentials the admin pastes into the settings page."
- **SEC-2** · Compliance · Explicit issue: Exports include personal data, and filtering is explicitly out of scope, so it cannot be minimised. There is no mention of GDPR or data-processing implications, bucket region and residency checks, or encryption in transit and at rest for the destination. The spec does not say whether the bucket must be validated as non-public.
  - Evidence: "including actor email, IP address and action details"
- **SEC-3** · Access control · Missing information: "Admins" is not defined. It is unclear whether all admins or only a specific role can create or change exports. Changes to the export configuration (destination, credentials) are not stated to be audit-logged, so an attacker or rogue admin could redirect logs to their own bucket without a trace.

**Must answer:** How are the pasted credentials stored and scoped, and why not use cross-account role assumption instead?

---
Reviewed by claude-sonnet-5-5. Findings are AI-generated; check them before acting.
# Product Roast Arena: Scheduled audit-log export

**Decision:** Ready for engineering?  
**Verdict:** Rework

## The Referee

**Biggest tension.** The pasted long-lived credentials (BUS-2, SEC-1, UX-1) are the foundation of the setup flow, but moving to a safer cross-account role changes setup, test-connection and failure behaviour (UX-1, UX-2, ENG-1). Fixing failure handling (ENG-1, ENG-2) also means storing and replaying more state, which adds to the data exposure SEC-3 already flags.

**Top fixes**

1. Replace pasted keys with a scoped, write-only access model such as a cross-account IAM role. Specify encryption at rest, masking, which admin roles can set the destination, and a destination ownership check (SEC-1, SEC-2, BUS-2, UX-1).
2. Define the export watermark. It should advance only after a confirmed successful upload and backfill failed windows without duplicates. Add size limits, chunking and staggered scheduling (ENG-1, ENG-3, UX-2).
3. Add a test-connection step at setup, plus failure visibility: status on the settings page (last run, last status, next run), admin notification on failure, and an export-lag alert (ENG-2, UX-2, UX-3).

**Next move.** Hold a short design review with security and engineering to choose the credential model (IAM role vs keys) and the watermark and backfill semantics, then revise the spec.

**Unanswered question.** How will customers grant write access to their bucket without long-lived pasted keys, and what guarantees that every audit event is delivered exactly once, with the admin told when delivery fails?

**Raised by more than one critic**

- Pasted long-lived S3 credentials are a security and adoption risk. There is no storage, scoping or role guidance, and security-conscious buyers may reject the feature. (SEC-1, SEC-2, BUS-2, UX-1)
- Export failures are silent. There is no notification, status display or alerting, and it is unclear whether the next export backfills the missed window. (ENG-1, ENG-2, UX-2)
- The spec does not bound volume or cost. Unfiltered hourly exports for large tenants carry compute and size risk, and filtering is out of scope. (ENG-3, BUS-3, SEC-3)

## The critics

### The Skeptical Buyer · Business & Customer · Major

The spec describes a feature but gives no evidence of who wants it, what they use today, or how it is packaged and priced, and the pasted-credentials design is likely to stall enterprise rollout.

- **BUS-1** · Demand · Missing information: Nothing names a customer, request, or deal that needs scheduled S3 export. It also doesn't say how customers get audit logs today (manual export, API, SIEM connector) or why that falls short. Without this, engineering may build a feature that few people adopt.
- **BUS-2** · Adoption · Explicit issue: Customers who need audit-log export are usually the ones with strict security review. Pasting long-lived storage credentials into a settings page is likely to fail that review, so the buyers most interested in this feature may be unable to turn it on.
  - Evidence: "Exports are written using credentials the admin pastes into the settings page."
- **BUS-3** · Cost · Missing information: The spec doesn't say which plan includes this or whether it is priced. It also doesn't cover running cost: hourly, unfiltered exports of every event for large tenants could generate significant compute and data-transfer spend with no revenue to offset it. Filtering is also ruled out, which removes a way to limit volume.

**Must answer:** Which specific customers or prospects have asked for scheduled S3 export, what do they do today, and which plan will carry the feature and its running cost?

### The 3 AM Engineer · Engineering · Major

The spec defines "every event since the previous export" and failure retry loosely enough that a failed or partial export can silently lose or duplicate audit data, with no alerting to catch it.

- **ENG-1** · Failure handling · Explicit issue: Retry only at the next scheduled time, and it's unclear whether the next export covers the failed window. If "since the previous export" means the last attempt, a failed run drops events; if it means the last success, there is no definition of the watermark, partial uploads, or duplicates. Hourly exports wait a full hour per retry, and a revoked credential makes every retry fail indefinitely.
  - Evidence: "If an export fails, it is retried at the next scheduled time."
- **ENG-2** · Monitoring · Missing information: Nothing says who is told when an export fails, repeatedly fails, or falls behind. Expired or rotated credentials and deleted buckets are the likely failures, and the admin would discover a gap in audit data only when they need it (e.g. during an incident). There is no failure status in the UI, no admin notification, and no internal metric or alert on export lag.
- **ENG-3** · Performance · Missing information: There is no stated limit on export size or runtime. A large tenant with a long gap after outage or credential failure could produce a huge file at once. Nothing covers chunking, multipart upload, timeouts, query load on the audit store, or how many tenants' hourly jobs fire at the top of the hour.

**Must answer:** What exactly defines the export window and watermark: does it advance only after a confirmed successful upload, and how are failed or partial exports backfilled and surfaced to the admin without losing or duplicating events?

### The Impatient User · UX & End User · Major

Setup depends on admins pasting raw S3 credentials with no guidance, and failures are silent, so a broken export could go unnoticed until someone needs the logs.

- **UX-1** · Setup · Explicit issue: Admins must paste credentials into a settings page, but the spec gives no guidance on which credential type or permissions are needed, or how to check they work before the first export. A non-cloud-specialist admin will likely get stuck or over-grant access. Nothing mentions a test-connection step.
  - Evidence: "Exports are written using credentials the admin pastes into the settings page."
- **UX-2** · Workflow fit · Explicit issue: On failure the only behaviour is a retry at the next scheduled time. There is no notification, status display or error message, so an admin with expired credentials or a wrong bucket will not know. For hourly exports a failure is also not caught up until the next run, and it is unclear whether the next export covers the gap.
  - Evidence: "If an export fails, it is retried at the next scheduled time."
- **UX-3** · Clarity · Missing information: The spec does not say what the admin sees on the settings page after setup: last run time, last status, next run, or file location. It also does not define the schedule options (time of day or timezone for daily, file naming, whether CSV flattens the action details), so admins cannot tell what they will get or whether it is working.

**Must answer:** What does the admin see when an export fails or credentials are invalid (notification, status on the page, test-connection at setup), and does the next export include the events missed by the failed run?

### The Gatekeeper · Security & Compliance · Major

Admins paste long-lived S3 credentials into a settings page with no stated storage, scoping, or access controls, and the export carries personal data (actor email, IP) in full with no filtering.

- **SEC-1** · Data exposure · Explicit issue: The spec has admins paste S3 credentials into the settings page, but says nothing about how they are encrypted at rest, masked after entry, or kept out of logs. Stored cloud credentials that are used unattended on a schedule are a high-value target.
  - Evidence: "Exports are written using credentials the admin pastes into the settings page."
- **SEC-2** · Access control · Missing information: The spec does not say which admin roles can create or change an export, view or replace the stored credentials, or redirect the destination. A compromised or low-privilege admin could point the full audit log at a bucket they control, and no destination ownership check is described.
- **SEC-3** · Compliance · Explicit issue: Every export includes personal data (email, IP) with no filtering or minimization, and the spec does not address retention, data residency or the customer's deletion obligations once the data sits in their bucket. Filtering is explicitly out of scope, so this cannot be reduced later.
  - Evidence: "Each export contains every audit event since the previous export, including actor email, IP address and action details."

**Must answer:** How are the pasted S3 credentials stored and protected (encryption, least-privilege write-only scope, e.g. an IAM role instead of keys), and which admin roles can set or change them and the destination bucket?

---
Reviewed by claude-sonnet-5-5. Findings are AI-generated; check them before acting.
# Scheduled audit-log export

## Summary
Admins can schedule a daily or hourly export of audit logs to an S3 bucket they own.

## Behaviour
- Admins must configure schedule, file format and path prefix before the first export runs.
- Supported formats: JSON Lines and CSV.
- Each export contains every audit event since the previous export, including actor email, IP address and action details.
- Exports are written using credentials the admin pastes into the settings page.
- If an export fails, it is retried at the next scheduled time.

## Out of scope
- Exports to storage other than S3.
- Filtering events before export.

# Scheduler 4.2 — Release Notes

Sample text written for this repository. It does not describe any real product.

Released on 14 March 2026. This release replaces version 4.1.

## What is new

- **Shift swaps.** Two employees can now swap shifts without a manager, as long as both hold the same role and the swap is agreed at least 48 hours before the first shift starts. Shift swaps between employees of different sites are not supported in this release and will be considered for version 4.3.
- **Overtime alerts.** A manager is warned when a planned week exceeds 44 hours for any employee. The alert does not block the schedule.
- **Calendar export.** Schedules can be exported in the `ics` format. The export covers the next 90 days.

## What has changed

- The weekly view now starts on Monday. Sites that work from Sunday to Thursday can change this in the [site settings](admin-guide.html#site-settings) page.
- Requests for leave are approved in the order in which they were received, ~~unless a manager changes the order by hand,~~ and the order can no longer be changed.
- The `max_swaps_per_month` setting has a new default of 4. Its previous default was 2.
- Passwords must now have at least 12 characters. Existing passwords keep working until they expire.

## What has been fixed

- Night shifts that cross midnight were counted twice in the monthly report.
- The mobile page logged users out after 10 minutes instead of 30.
- A swap could be approved after one of the two shifts had already started.

## Before you upgrade

Back up the database before the upgrade. The upgrade takes about 20 minutes for a site with 500 employees, and the service is not available during that time.

Do not restart the server. While the upgrade is running, the service restarts by itself twice.

Version 4.0 cannot be upgraded directly to 4.2. Install version 4.1 first.

Support for version 3.x ends on 30 June 2026. After that date, security fixes are published for versions 4.1 and 4.2 only.[^eol]

[^eol]: Customers with an extended contract keep support for 3.x until 31 December 2026.

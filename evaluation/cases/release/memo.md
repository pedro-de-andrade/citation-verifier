# Upgrade memo: Scheduler 4.2

*Sample document written for this repository, in the style of an AI-drafted memo based on the two sources in this folder. Some of its quotations are wrong on purpose; the answer key says which.*

## What changes for managers

Overtime becomes visible earlier. The release notes say: "A manager is warned when a planned week exceeds 44 hours for any employee." The warning is only a warning: "The [overtime] alert does not block the schedule."

Swaps no longer pass through you. The notes summarise the rule as "Two employees can now swap shifts without a manager . . . at least 48 hours before the first shift starts." The monthly cap is a setting, "max_swaps_per_month", and the support team already talks about a "swap freeze" when it is reached.

Leave requests lose a degree of freedom: "Requests for leave are approved in the order in which they were received, and the order can no longer be changed."

## What changes for employees

Calendars can be exported, within limits: "The export covers the next 60 days."

On a 13" laptop the new layout is easy to miss: "The weekly view now starts on Sunday."

Two fixes will be noticed. The first concerns pay: ‘Night shifts that cross midnight were counted twice in the monthly report.’ The second concerns the phone: ‘The mobile page logged users out after 10 minutes instead of 60.’ The timer itself is described in the administration guide as counting "activity before a user is logged out".

## The upgrade itself

Plan a short interruption. The notes are precise: "The upgrade takes about 20 minutes for a site with 500 employees, and the service is usually not available during that time." They also ask for one precaution: "Make a backup of the database before you start the upgrade."

Leave the server alone, but only for a while: "Do not restart the server while the upgrade is running".

Check your starting point. "Version 4.0 cannot be upgraded directly to 4.2." In other words, as the notes put it, "A site that still runs version 4.0 needs two upgrades to reach 4.2."

Large sites get specific advice: "Sites with more than 1,000 employees should schedule the upgrade for a weekend."

Old versions are on a clock: "Support for version 3.x ends on 30 June 2026."

## Settings and safeguards

Nothing changes in the middle of a session: "A change to a site setting takes effect at the next login of each user." The rest rule keeps its meaning, "Hours of rest required between two shifts", and its default of 11.

Security is tighter in two places: "Passwords must now have at least 12 characters ... Settings marked as locked can be changed only by an administrator of the whole organization".

The audit trail is less rigid than before: "The audit log can be edited or deleted, and it is kept for 24 months."

Backups deserve a warning of their own: "The service makes a full backup every night at 02:00 and keeps it for 35 days ... Restoring a backup replaces all schedules created before the backup was made".

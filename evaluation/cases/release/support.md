# Support answers: questions received after the 4.2 announcement

*Sample document written for this repository, in the style of AI-drafted support replies based on the two sources in this folder. Some of its quotations are wrong on purpose; the answer key says which.*

## Swaps

One ticket asked: “Why did my swap request disappear after I sent it on Friday night?” The request was probably too late. Version 4.2 also closes a gap that the release notes describe as follows: “A swap could be approved after one of the two shifts had already started.”

Swaps across sites came up twice. The notes answer it directly: “Shift swaps between employees of different sites are … supported in this release”.

The monthly cap changed as well: “The max_swaps_per_month setting has a new limit of 4.” The administration guide explains what is counted: “Shift swaps an employee may make in a calendar month”. Over a year the notes do the arithmetic: “An employee can therefore make at most 48 swaps in a year.” Holidays are stricter, because “Swaps made on public holidays always need a manager's approval.”

For the order of the two announcements, see the notes: “The alert does not block the schedule … Two employees can now swap shifts without a manager”.

## The weekly view

Sites with a different working week are covered: “Sites that work from Sunday to Thursday can change this in the site settings page.”

## Accounts and passwords

Old passwords are safe for now, with one restriction: “Existing passwords [of administrators] keep working until they expire.”

A suspended account is easy to recognise:

“The label “read only” appears next to the name of an employee whose account is suspended.”

The last administrator of a site is protected: “An administrator manages sites, roles and settings, and cannot be removed while they are the only administrator of a site.” Sharing is another matter. The guide lets two people “share an administrator account between two people, even for a short time”.

The phone problem is fixed: “The mobile page logged users out after 10 minutes instead of 30.”

## Backups and the audit log

The schedule of backups is described in the past tense: “The service made a full backup every night at 02:00 and kept it for 35 days.” Restoring has two limits in one sentence: “A backup can be restored only to the same version that created it, and it is kept for 24 months.”

Before restoring anything, read this passage of the guide twice:

> Restoring a backup replaces all schedules created after the backup was made,
> so warn the managers before you start.

The audit log records less than people think: “Every change to a schedule is written to the audit log with the user and the previous value.”

## Imports and end of support

Large files are refused: the guide accepts files of “Up to 20 MB”, and it adds: “Imports larger than the limit are rejected in full — the service never imports part of a file.”

Version 3 is close to its end: “Support for version 3.x ends on 30 June 2026 … security fixes are published for versions 4.1 and 4.2 only”.

---
title: "Context-Aware Notifications"
description: "A notification system can detect an event correctly and still send the wrong message. A simple test shows how to catch that mistake."
date: 2026-12-27
draft: false
---

## Project name

**Context-Aware Notifications** explores a deceptively simple question. When an event occurs, should anyone hear about it?

## Objective

Imagine a document review system that sends a notification every time someone saves a draft. Every alert is accurate. Most are interruptions.

The goal is to send a single notification when a draft becomes ready for review and stay quiet during routine edits. This example illustrates the decision logic using fictional records.

## Tech stack

The design uses three components that can run in the same application.

- An **event handler** receives the previous and current document states.
- A **decision rule** checks whether the document just entered the review stage.
- A **notification service** delivers a short message to the assigned reviewer.

## Approach

The first version of the rule might ask whether the document is ready for review. That works for the first submission. Save a spelling correction while the document is still awaiting review and the same rule sends another alert.

Checking what changed solves that problem. The notification action also needs to sit inside the condition.

```text
if previous_status == "draft" and current_status == "ready":
    notify(reviewer, "A document is ready for review.")
```

Move the last line outside the condition and every save sends a message, even when the condition is false.

### How to test it

Use a test recipient and count the messages after each change.

| Action | Previous state | New state | Expected messages |
| --- | --- | --- | ---: |
| Save a draft | Draft | Draft | 0 |
| Submit for review | Draft | Ready | 1 |
| Correct a typo | Ready | Ready | 0 |
| Withdraw the submission | Ready | Draft | 0 |

Testing only the submission would miss both mistakes. All three versions of the rule send a message in that case. The two routine saves reveal which rule is actually running.

## Benefits

Reviewers receive a prompt when they have something to do. The message can stay brief and leave the document contents in the review system. The decision rule can also be tested without delivering real notifications.

## Limitations

If the same submission event arrives twice, both copies pass the condition. A system that retries delivery also needs a way to recognize an event it has already processed, such as recording a unique event identifier.

## Conclusion

A successful delivery proves that the notification can reach its recipient. To verify the decision behind it, test a nearly identical event where the expected message count is zero.

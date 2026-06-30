# Sample prompts

## Successful booking: parallel or sequential + HITL + persistence

> Book Orchid for alice@company.com on July 10, 2026 from 10:00 AM to 11:30 AM
> India time. The meeting is called Architecture Review and has 8 attendees.

The reservation should complete without reopening the same confirmation box.

To show both demo apps successfully, use a different room/time combination for the second
run. If you approve the exact same booking in the first app, the second app correctly sees
that reservation as an availability conflict.

## Permission denied

> Reserve Boardroom for bob@company.com tomorrow from 2 PM to 3 PM for a six-person
> sales review. The meeting title is Sales Review.

## Availability conflict

Run the successful prompt twice for the same room and overlapping time, changing only
the title on the second request.

## Database retrieval during booking

> Book Lotus for alice@company.com next Friday from 9:15 AM until 10:50 AM for five
> attendees. Call it Sprint Planning.

This triggers database reads for employee access, room capacity, and reservation conflicts.

## Computation

> Book Orchid for carol@company.com on July 11, 2026 from 3:10 PM until 4:45 PM India
> time. The meeting is called Partner Planning and has 9 attendees.

The duration agent computes the meeting length before persistence.

## Missing information / conversational clarification

> I need Orchid tomorrow afternoon for a planning meeting.

The specialist agents should ask for missing values such as employee email, exact times,
meeting title, or attendee count in natural language; no command syntax is required.

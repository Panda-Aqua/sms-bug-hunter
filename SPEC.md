# SMS gateway spec

This is what the gateway should do. Claude tests against this page.

## Sending
- Numbers must be US numbers in the form `+1` plus 10 digits, where the first of the 10 is 2-9. Anything else is rejected with `invalid_number`.
- An empty or whitespace-only message is rejected with `empty_body`.
- A message over 1600 characters is rejected with `body_too_long`.
- Every accepted message is delivered exactly once, so it appears once in the customer's history.

## Segments
- Text made only of GSM-7 characters uses `GSM-7`: 160 slots in a single segment, or 153 per segment when split.
- These GSM-7 characters use two slots: `^ { } \ [ ~ ] | €`
- Any other character, such as an emoji, switches the whole message to `UCS-2`: 70 slots in a single segment, or 67 per segment when split. Most emoji use two slots.
- A two-slot character is never split across segments.

## Keywords from customers
- `STOP`, `UNSUBSCRIBE`, `CANCEL`, `END` and `QUIT` opt the customer out and send a confirmation.
- After opting out, messages to that customer are rejected with `opted_out`. Other customers are not affected.
- `START` opts the customer back in and sends a confirmation.
- `HELP` sends a help message and changes nothing else.
- Keywords work in any mix of upper and lower case, with or without spaces around them.
- A keyword inside a longer sentence does nothing.

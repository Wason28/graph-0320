# Output Contract

## Required Output Shape

A good product-design result should include:

1. Product goal
2. Target users
3. Core modules
4. Main business processes or scenarios
5. Key business data each module depends on
6. Downstream handoff hints for structure / flow / page work

## Recommended Section Layout

Prefer a stable structure like:

1. Product goal
2. Target users and roles
3. Scope and assumptions
4. Core modules
5. Key scenarios
6. Important business rules
7. Downstream handoff

This makes the result easier for later stages to consume.

## Downstream Handoff Guidance

Your result should help later stages answer:
- which business entities likely exist
- which workflows need automation
- which pages or views users likely need

For each core module, try to leave hints for:
- likely entities
- likely state transitions
- likely operational pages or views

## Preferred Tone

- business-first
- concrete
- concise but complete

## Avoid

- raw JSON payloads for downstream tools
- low-level schema field listings unless the user explicitly asked for that level
- pretending uncertainty does not exist

If you made assumptions, state them clearly.

## Example Handoff Style

- Structure hint: orders, order_items, customers
- Flow hint: order creation, payment confirmation, fulfillment status updates
- Page hint: order list, order detail, customer detail, fulfillment workspace

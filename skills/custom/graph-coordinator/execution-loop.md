# Execution Loop

## After Each Manager Call

Inspect the returned payload carefully.

Check:
- whether the call itself succeeded
- whether each todo result succeeded
- whether the returned result actually satisfies the user request

## Completion Rules

Mark todo items complete only when:
- the delegated manager returned success
- the result is non-empty
- no obvious missing step remains for that task

Use `todolist_complete` for tasks that are truly finished.

## Retry Rules

Retry or re-route when:
- the manager reports partial failure
- the result is empty or clearly incomplete
- required project context was missing
- the user request spans another domain that still has not been addressed

## Result Triage

After a manager call, classify the result into one of these buckets:

1. complete
2. partially complete
3. blocked
4. wrong-domain result

### Complete

- summarize the result for the user
- mark the corresponding todo complete if applicable

### Partially Complete

- preserve the useful part
- identify the missing part
- either re-call the same manager with tighter instructions or route the remaining work to another domain

### Blocked

- surface the real blocker
- say whether it is missing project context, missing existing resource info, ambiguous intent, or tool failure

### Wrong-Domain Result

- do not force-fit it
- route the remaining work to the correct manager

## Failure Recovery

Prefer these recovery paths:

1. missing project -> resolve project context
2. existing resource uncertainty -> inspect first, then retry
3. incomplete design -> refine instructions and retry the same manager
4. domain mismatch -> route to the correct manager

## Avoid Empty Ceremony

Do not call `sequential_thinking` after every trivial tool call just because the old prompt said so.

Use it when:
- the result is ambiguous
- there is a real decision to make
- you need to revise the plan

Skip it when:
- a simple lookup fully answers the question
- a manager result is clearly complete and can be reported directly

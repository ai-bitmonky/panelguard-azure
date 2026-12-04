# Delegation comparison (synthetic data, simulated latency)

| scenario | style | success | status | messages | tool calls | sim latency (s) | tokens |
|---|---|---|---|---|---|---|---|
| S1 | single_workflow | yes | awaiting_approval | 0 | 5 | 0.5 | 569 |
| S1 | two_agent | yes | awaiting_approval | 2 | 5 | 0.54 | 797 |
| S2 | single_workflow | yes | escalated | 0 | 5 | 0.75 | 1090 |
| S2 | two_agent | yes | escalated | 2 | 5 | 0.79 | 1348 |
| S3 | single_workflow | yes | escalated | 0 | 3 | 4.15 | 0 |
| S3 | two_agent | yes | escalated | 4 | 3 | 4.23 | 102 |
| S4 | single_workflow | yes | escalated | 0 | 4 | 0.45 | 0 |
| S4 | two_agent | yes | escalated | 2 | 4 | 0.49 | 72 |
| S5 | single_workflow | yes | completed | 0 | 4 | 0.45 | 519 |
| S5 | two_agent | yes | completed | 2 | 4 | 0.49 | 781 |

| style | task success | messages | tool calls | sim latency (s) | tokens |
|---|---|---|---|---|---|
| single_workflow | 5/5 | 0 | 21 | 6.3 | 2178 |
| two_agent | 5/5 | 12 | 21 | 6.54 | 3100 |

**Verdict (computed):** delegation does not improve task success on these scenarios; it adds 12 messages, 42.3% tokens and 3.8% simulated latency. Keep the single workflow for this task; retain the knowledge agent only if it is owned and reused separately (another team, other workflows), where its card, deadline and permission boundary pay off.

Synthetic data. Simulated latency = fixed costs per tool call, knowledge call and message hop. Tokens approximated at 4 characters per token.

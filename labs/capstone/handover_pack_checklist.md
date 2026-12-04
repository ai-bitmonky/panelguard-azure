# Participant hand-over pack — checklist

One folder per team (`teams/<team>/handover/`) plus each participant's individual workspace. The trainer checks team artefacts
and individual explanations.

## 1. Architecture diagrams, decision records, governance matrix, failure-response design
- [ ] Inspection architecture diagram (final) and hybrid diagram — Day 1
- [ ] ADRs (at least: task type, edge vs cloud, three-lane policy, one revised after a scenario change)
- [ ] Governance matrix with enforcement points and owners — Day 1 M3
- [ ] Failure table + release/rollback owners — Day 1 M4

## 2. Versioned source, dependencies, configuration, approved reference data manifest
- [ ] Source snippets/modules with their tests (Day 1 starters, Day 2-5 lab code)
- [ ] Dependency list with versions (`requirements/*.txt` used)
- [ ] Configuration separated from secrets (no keys anywhere; environment variables listed)
- [ ] Approved reference data manifest (dataset name + version + split policy)

## 3. RAG evaluation questions, CV split manifest, model artefacts, before/after results
- [ ] RAG dev and held-out question sets used, with the results table
- [ ] CV split manifest (frozen, group split) and audit report
- [ ] Model artefacts: ONNX file sha256, `ModelRecord`, evaluation report
- [ ] Before/after results with n, class counts and intervals (`improvement_dashboard_template.md`)

## 4. MCP contracts, Skill package, agent workflow, reliability/security test cases
- [ ] MCP tool list with input/output schemas and required permissions
- [ ] Skill package (if retained) with its regression tests
- [ ] Workflow graph with the approval pause and budgets
- [ ] Reliability and security tests (timeouts, injected note, denied actions, approval mismatch)

## 5. Trace examples, monitoring design, review workflow, transfer plan
- [ ] Trace examples: one correct answer, one retrieval miss, one tool failure, one denied action
- [ ] Monitoring design (metrics, alerts, owners; drift and audit sampling)
- [ ] Review workflow (who reviews what, how labels flow to the next dataset version)
- [ ] 30/60/90-day transfer plan with named owners

## Individual
- [ ] Each participant has run the non-agentic code in their own workspace (tests green)
- [ ] Each participant has answered one individual explanation question

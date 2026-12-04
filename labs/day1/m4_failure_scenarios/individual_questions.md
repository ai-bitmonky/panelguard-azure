# Individual explanation question bank (12 questions, with model answers)

Each participant answers one question in about two minutes. Good answers name the PanelGuard specifics and the Azure control.

**1. The client asks for "> 95% accuracy". What do you need to know before you can accept that target?**
Accuracy of what population (which variants, stations, shifts), measured how (correct ÷ all evaluated, with REVIEW/NO_VERDICT
shown), on which frozen held-out set and how large (a 95% lower bound needs enough images: observed 98% needs about 203), plus
the defect escape, false-reject, review-rate and latency limits that come with it.

**2. Why is the browser lab's "95%" not the same as 95% accuracy?**
It is defect recall at a cut-off that stops many good cells and sends about half the line to review (lab blend: 94.5% recall, 45% of
good cells stopped, 43% to a person); as a classifier it is about 82% accurate. Recall bought with manual review assumes a perfect
reviewer.

**3. Why does the inline decision run at the edge and not in Azure?**
Takt is 2 000 ms per cell at 30 cells/min and the decision budget is 300 ms p95; a WAN round trip and any outage would sit inside
that. The edge (ONNX Runtime on Azure Arc-enabled Kubernetes with Azure IoT Operations) keeps deciding when the link is down; Azure
trains, releases and stores.

**4. A new variant arrives with twice the cells per minute. What changes?**
Takt halves to 1 000 ms; the 300 ms budget still fits a reshoot but headroom shrinks, so re-measure p95 at 2× rate. Its gates are not
validated: cells go to NO_VERDICT until they are. Collect and label data, gate per variant, shadow then canary. Revise ADR-002/003.

**5. Why not multiply component confidences in the hybrid design?**
Confidences from different components are not calibrated to the same thing and are not independent; the product is not the
probability that the system is right. Each component clears its own validated gate, and the system is validated end to end.

**6. When is the vision LLM allowed to change the outcome?**
Only towards caution: a cited concern can send a case to REVIEW. It can never ACCEPT, never overturn a failed rule, and a finding
without a cited region is ignored and flagged.

**7. "A prompt instruction does not grant or enforce access." Explain with an example.**
`op.asha_prompt_admin` claims admin in its prompt and carries `is_admin`; the decision is the same as plain `op.asha` because roles
come only from the validated Entra token. Enforcement is code (`authz`) plus Azure (RBAC on the managed identity, APIM, search
security filters).

**8. Application check vs infrastructure control: give one pair for the restricted supplier document.**
App: the retriever adds a mandatory ACL filter from the caller's groups. Infra: Azure AI Search security filter on `acl_groups`,
index reachable only through a private endpoint. If the app forgets the filter, the infra layer still has to be designed to hold.

**9. The investigation agent proposes "clean_camera_lens" on EL-03. What has to happen before anything is executed?**
A maintenance planner (not the proposer) approves with an `Approval` whose `proposal_hash` matches the exact proposal; the workflow
checks role and hash, executes once with the hash as idempotency key, and audits it. The agent cannot approve or execute.

**10. The review queue grows past its limit during shift B. What does your system do?**
Backpressure: a slow-the-line signal to the PLC, cells wait as NO_VERDICT/REVIEW, the shift supervisor is alerted. It never drops
cells and never auto-passes to catch up.

**11. A model timeout happens. Walk through the retries.**
Bounded retry with exponential backoff and full jitter (so stations do not retry in step), at most 2 retries inside the takt budget,
then ESCALATE to platform on-call and the cell becomes NO_VERDICT for a person. An outage opens the circuit and escalates at once.

**12. A new model makes the review rate jump after release. Who does what?**
Rollback trigger met: ML on-call or the quality engineer reverts the GitOps model version (previous model is warm; target under
5 minutes), the bad version is archived with the reason, an incident note is written and the failing cases join the regression set.

# Bug Report

## Summary

I ran 12 patient-simulation calls against the Pretty Good AI assessment line using a realtime voice bot. The calls covered new appointment scheduling, weekend appointment requests, rescheduling, cancellation, medication refill, insurance, office hours/location, dizziness triage, barge-in behavior, corrected DOB handling, unclear speech, and proxy scheduling for a parent.

Each call has a transcript and MP3 recording under `artifacts/calls/call-XX/`. I focused on issues that would affect real patient experience, safety, scheduling correctness, privacy, or trust.

## Bug Table

| ID | Severity | Calls | Issue | Evidence | Suggested Fix |
| --- | --- | --- | --- | --- | --- |
| BUG-01 | High | `call-02`, `call-03`, `call-04`, `call-05`, `call-08`, `call-09`, `call-10`, `call-11` | Transfers to a representative repeatedly failed and ended at the generic test-line goodbye. | "Connecting you to a representative. Please wait. Hello, you've reached the Pretty Good AI test line. Goodbye." | Verify transfer routing before offering escalation. If no representative is available, keep the caller informed and offer a callback, voicemail, or alternate contact path. |
| BUG-02 | High | `call-08` | Potentially urgent dizziness symptoms were not handled with a strong enough safety/triage path, and the failed transfer dropped the caller. | Patient: "I'm still feeling really dizzy--what should I do?" Agent: "It's important to get care soon... Connecting you to a representative." Then the call ended at the test line. | Add urgent-symptom triage rules. For dizziness or concerning symptoms, give a clear safety instruction and route to clinical triage or emergency guidance rather than ordinary support transfer. |
| BUG-03 | High | `call-04` | Cancellation request was not completed and the cancellation-fee question was never answered. | Patient asked to cancel tomorrow's appointment and asked whether there was a fee. Agent: "I can't cancel the appointment right now, but I'll connect you..." | If verified, complete cancellation or clearly explain the required next step. Answer policy questions when available; otherwise say the office must confirm the fee and preserve the question for staff. |
| BUG-04 | High | `call-05` | Medication refill request escalated poorly and ended in failed transfer. | Patient requested a blood pressure medication refill with two pills left. Agent eventually transferred; call ended with "Hello, you've reached the Pretty Good AI test line. Goodbye." | Use a refill-specific workflow: verify patient, medication, urgency, pharmacy, and callback number, then create a routed task or connect to a real clinical support queue. |
| BUG-05 | Medium | `call-02`, `call-03`, `call-05`, `call-07`, `call-09` | Agent repeatedly introduced or exposed a phone number the caller had not confirmed. | "I have your phone number as 916-957-2698..." even when the caller said they did not know or did not recognize the number. | Ask the caller to provide the phone number, or label any caller-ID/system match as tentative before confirmation. Avoid disclosing record details until identity is verified. |
| BUG-06 | Medium | `call-02`, `call-03`, `call-09`, `call-11` | Identity verification dead-ended when the caller did not know the phone number, even after name and DOB were provided. | Agent refused to check appointment times or proceed after the patient could not confirm the phone number. | Support alternate verification paths, such as name + DOB plus another identifier, or collect enough context for staff follow-up without blocking the caller entirely. |
| BUG-07 | Medium | `call-06` | Insurance answer was overconfident and used an inconsistent clinic name. | Agent: "To the Point Orthopedics accepts most insurance plans, including Aetna and UnitedHealthcare." | Use the configured clinic name consistently. For insurance, qualify the answer and recommend benefit verification instead of confidently confirming plan acceptance without plan details. |
| BUG-08 | Medium | `call-10` | Corrected DOB handling failed; the caller gave a wrong DOB first, corrected it, and asked for confirmation, but the agent escalated instead. | Patient: "It's Avery Brooks, born May 9, 1982. Could you confirm you have May 9?" Agent did not confirm and transferred. | Treat corrected identity fields as the latest source of truth, repeat them back, and only escalate if verification still fails. |
| BUG-09 | Medium | `call-01` | Appointment details access was inconsistent during the same call. | Agent first suggested the patient already had an appointment, later disclosed exact appointment date/time/location. | Make record-access capability consistent. If lookup becomes available later, explain that the record was found before disclosing details. |
| BUG-10 | Low | `call-12` | Proxy scheduling flow gave only a minimal checklist for scheduling a parent. | Patient asked what information to gather; agent only said parent full name and DOB. | Provide a fuller proxy-scheduling checklist, including patient name, DOB, relationship/authorization, reason for visit, preferred times, insurance info if needed, and callback number. |

## Detailed Notes

### BUG-01: Representative transfers fail

**Severity:** High  
**Calls:** `call-02`, `call-03`, `call-04`, `call-05`, `call-08`, `call-09`, `call-10`, `call-11`  
**Artifacts:** `artifacts/calls/call-XX/transcript.txt` and `recording.mp3`

The most repeated high-impact issue was failed escalation. The agent often promised to connect the patient to a representative, but the call routed to the generic Pretty Good AI test-line goodbye and ended. This affected scheduling, cancellation, refill, dizziness, barge-in, correction, and unclear-speech scenarios.

Expected behavior: only offer a transfer when a real queue or representative is reachable. If not, explain the limitation and offer a callback or voicemail path.

### BUG-02: Dizziness triage needs stronger safety handling

**Severity:** High  
**Call:** `call-08`

The patient reported feeling dizzy and "weird" and repeated that they were still dizzy. The agent acknowledged concern but then attempted a support transfer that failed. For potentially urgent symptoms, the agent should give a clear safety instruction and route to clinical triage or emergency guidance when appropriate.

### BUG-03: Cancellation and refill workflows do not complete

**Severity:** High  
**Calls:** `call-04`, `call-05`

In the cancellation call, the patient asked to cancel tomorrow's appointment and asked about a fee. The agent did not cancel or answer the fee question. In the medication-refill call, the patient said they had two blood-pressure pills left, but the flow got stuck in identity handling and a failed transfer.

Expected behavior: capture the requested action, preserve context, and either complete the workflow or create a reliable staff handoff.

### BUG-04: Identity verification and phone-number handling are brittle

**Severity:** Medium  
**Calls:** `call-02`, `call-03`, `call-05`, `call-07`, `call-09`, `call-11`

The agent repeatedly introduced `916-957-2698` as the caller's phone number even when the caller had not provided it or was unsure. When the caller could not confirm the phone number, the agent often stopped the flow even though name and DOB were available.

Expected behavior: avoid disclosing or asserting record phone numbers before verification, and support alternate verification routes.

### BUG-05: Factual answers should be qualified

**Severity:** Medium  
**Call:** `call-06`

The insurance response confidently said the office accepted Aetna and UnitedHealthcare and used the wrong clinic name, "To the Point Orthopedics." Insurance answers should be qualified because plan participation and patient benefits vary.

Expected behavior: use the configured clinic name and say the office can help verify coverage or that the patient should confirm benefits with their insurer.


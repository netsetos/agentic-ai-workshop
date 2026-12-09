"""Lesson 10.12: On your lane: the case offline at Rs 0, then on Gemini

Without OFFLINE=1, every role calls gemini-3.6-flash on location global, built as the Desk's agent is built, and every search is your lane's rag-api /v1/passages with an ID token minted as documind-ui-sa. The case's scripted faults play no part: a live model's failures are its own. The seats are still played from the case's own answers, so the same second payroll person signs. The scouts search by document class, so acme's stored rows need theirs: if lesson 10.1's setup line has not run on your lane, run the first cell once. The case's live run costs about Rs 2.69 before thinking, by the script's own count of what each role is sent, plus Rs 10.20 for every 1,000 thinking tokens a call, and the treasurer holds it to Rs 40 whatever the model does, give or take the one call that crosses a slice's line; step 11 shows where those figures come from. ff-acme-dismissal is a dismissal after six years nine months, so the auditor raises whether the gratuity is forfeited under s.53(6). Offline, the case's scripted fault makes the Bench's samples split. Live, Gemini votes: if every sample chooses the employee's reading, not_forfeited, the Bench adopts it provisionally, no person rules on it, and the letter says so; anything else goes to the legal reviewer, whose answer the case holds, after the pay-now hand-over.

Run order inside this file:
1. On your lane: the same case on Gemini (source window 8)
2. On your lane: the same case on Gemini (source window 9)
3. On your lane: a contested point on Gemini (source window 11)

Prerequisites: demo_03_on_your_lane_the_case_offline_at_rs_0_then_on_gemini.
Use the existing rag-shell-venv interpreter; Run or Debug this file.
The functions below contain the lesson examples in source order. Helpers
supply configuration, authentication, state and CLI execution. See README.md
for expected observations, effects and the next file; GUIDE.md retains prose.
Example: open this file at the matching HTML heading, Run once, then inspect
the observations below before continuing to the next numbered section.
A successful process is not proof that a live result matched the sample.

"""
from workshop_helpers.session import DemoSession
from workshop_helpers.steps import manual_checkpoint, run_steps

# REPEAT replays the whole file; use only after reviewing its effects.
REPEAT = False
# A failed function may have partial effects. Inspect its saved attempt first.
RETRY_FAILED_STEP = False


# Original CLI workflow for step_01_on_your_lane_the_same_case_on_gemini.
COMMANDS_01 = """for t in acme zeta; do make doc-types PROJECT="$PROJECT" TENANT=$t SEED=manifest APPLY=1; done

"""

def step_01_on_your_lane_the_same_case_on_gemini(session):
    """Run On your lane: the same case on Gemini at this checkpoint.

    Without OFFLINE=1, every role calls gemini-3.6-flash on location global, built as the Desk's agent is built, and every search is your lane's rag-api /v1/passages with an ID token minted as documind-ui-sa. The case's scripted faults play no part: a live model's failures are its own. The seats are still played from the case's own answers, so the same second payroll person signs. The scouts search by document class, so acme's stored rows need theirs: if lesson 10.1's setup line has not run on your lane, run the first cell once. The case's live run costs about Rs 2.69 before thinking, by the script's own count of what each role is sent, plus Rs 10.20 for every 1,000 thinking tokens a call, and the treasurer holds it to Rs 40 whatever the model does, give or take the one call that crosses a slice's line; step 11 shows where those figures come from.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — optional, once, if lesson 10.1's setup line has not run: the classes the scouts search by.
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe the printed/saved evidence for this heading; a zero exit alone is not proof.
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

# Original CLI workflow for step_02_on_your_lane_the_same_case_on_gemini.
COMMANDS_02 = """make case-eval PROJECT="$PROJECT" REGION="$REGION" CASE=ff-acme-e3-baseline

"""

def step_02_on_your_lane_the_same_case_on_gemini(session):
    """Run On your lane: the same case on Gemini at this checkpoint.

    Without OFFLINE=1, every role calls gemini-3.6-flash on location global, built as the Desk's agent is built, and every search is your lane's rag-api /v1/passages with an ID token minted as documind-ui-sa. The case's scripted faults play no part: a live model's failures are its own. The seats are still played from the case's own answers, so the same second payroll person signs. The scouts search by document class, so acme's stored rows need theirs: if lesson 10.1's setup line has not run on your lane, run the first cell once. The case's live run costs about Rs 2.69 before thinking, by the script's own count of what each role is sent, plus Rs 10.20 for every 1,000 thinking tokens a call, and the treasurer holds it to Rs 40 whatever the model does, give or take the one call that crosses a slice's line; step 11 shows where those figures come from.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — optional: on your lane, the same case on Gemini (about Rs 2.69 before thinking, the treasurer's Rs 40 its ceiling).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: [awaiting the author's run: data/case_eval_live_baseline.txt]
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_02)

# Original CLI workflow for step_03_on_your_lane_a_contested_point_on_gemini.
COMMANDS_03 = """make case-eval PROJECT="$PROJECT" REGION="$REGION" CASE=ff-acme-dismissal

"""

def step_03_on_your_lane_a_contested_point_on_gemini(session):
    """Run On your lane: a contested point on Gemini at this checkpoint.

    ff-acme-dismissal is a dismissal after six years nine months, so the auditor raises whether the gratuity is forfeited under s.53(6). Offline, the case's scripted fault makes the Bench's samples split. Live, Gemini votes: if every sample chooses the employee's reading, not_forfeited, the Bench adopts it provisionally, no person rules on it, and the letter says so; anything else goes to the legal reviewer, whose answer the case holds, after the pay-now hand-over.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — optional: on your lane, a contested point on Gemini, the Bench sampling it.
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: [awaiting the author's run: data/case_eval_live_dismissal.txt]
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_03)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_8', step_01_on_your_lane_the_same_case_on_gemini),
        ('source_9', step_02_on_your_lane_the_same_case_on_gemini),
        ('source_11', step_03_on_your_lane_a_contested_point_on_gemini),
    ], retry_failed=RETRY_FAILED_STEP, cleanup=False, finalize=False)


def main():
    """Open the lesson session and run this section.

    Example: use Run/Debug on this file with the rag-shell-venv interpreter.
    Project settings and completed prerequisites come from the shared setup.
    """
    with DemoSession(__file__, live=True, repeat=REPEAT) as session:
        demonstrate(session)


if __name__ == "__main__":
    main()

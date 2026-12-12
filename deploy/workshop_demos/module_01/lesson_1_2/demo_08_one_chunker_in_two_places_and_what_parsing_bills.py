"""Lesson 1.2: One chunker in two places, and what parsing bills

The kit carries one file that reads the same answer and keeps the rest, commands/layout_reader.py. It is a bench: no service, image or make target calls it, and the chunks on your lane are still made by the code above. Its pieces() walks the same blocks and writes down what each one is. Three things differ from walk(). A table is one piece, whole, with its header row. Every piece names the heading it sits under, which path tracks as the walk goes down and up. A page header or footer is left out. Run it on the sample the kit ships, at Rs 0. The sample is written by hand in the shape of a Layout Parser answer, from the kit's synthetic annual report; it is not a recording of Document AI. Three things differ from walk(). A table is one piece, whole, with its header row. Every piece names the heading it sits under, which path tracks as the walk goes down and up. A page header or footer is left out. Run it on the sample the kit ships, at Rs 0. The sample is written by hand in the shape of a Layout Parser answer, from the kit's synthetic annual report; it is not a recording of Document AI. Read the two readings of page 1 against each other. In the worker's, the revenue table is 24 lines, one cell each, and nothing says that 508 is India's figure for FY2026. In the bench's it is one Markdown table of 5 rows under its header, the title is no longer repeated by the page header, and the last block says which heading each piece belongs to. Page 2 has a list instead of a table:

Run order inside this file:
1. On the bench: what the Layout Parser said, and the worker does not keep (source window 34)
2. On the bench: what the Layout Parser said, and the worker does not keep (source window 36)

Prerequisites: demo_07_compare_the_boundaries_two_parsers_one_document.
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


# Original CLI workflow for step_01_on_the_bench_what_the_layout_parser_said_a.
COMMANDS_01 = """python commands/layout_reader.py

"""

def step_01_on_the_bench_what_the_layout_parser_said_a(session):
    """Run On the bench: what the Layout Parser said, and the worker does not keep at this checkpoint.

    The kit carries one file that reads the same answer and keeps the rest, commands/layout_reader.py. It is a bench: no service, image or make target calls it, and the chunks on your lane are still made by the code above. Its pieces() walks the same blocks and writes down what each one is. Three things differ from walk(). A table is one piece, whole, with its header row. Every piece names the heading it sits under, which path tracks as the walk goes down and up. A page header or footer is left out. Run it on the sample the kit ships, at Rs 0. The sample is written by hand in the shape of a Layout Parser answer, from the kit's synthetic annual report; it is not a recording of Document AI.

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (Rs 0: no credential, no call).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: source: layout_parser_sample.json (a sample written by hand in the answer's shape; Rs 0)
    pages 2
    blocks the parser named: footer 2, header 2, heading-1 1, heading-2 3, list 1, paragraph 30, table 1
    kept by this reading: headings 4, tables 1 (on page 1); page headers and footers left out 4

    ===== page 1, as the worker reads it (services/ingest/parser.py) =====
    ACME Manufacturing — Annual Report FY2026
    ACME Manufacturing — Annual Report FY2026
    Synthetic financials. Invented figures.
    AR-02 — Revenue by region
    Region
    FY2025 (Rs cr)
    FY2026 (Rs cr)
    Growth
    India
    412
    508
    23.3%
    APAC ex-India
    188
    236
    25.5%
    EMEA
    96
    91
    -5.2%
    Americas
    143
    170
    18.9%
    Total
    839
    1,005
    19.8%
    [Figure 3, p.12] Revenue by region
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_01)

# Original CLI workflow for step_02_on_the_bench_what_the_layout_parser_said_a.
COMMANDS_02 = """python commands/layout_reader.py --page 2 | sed -n '/structure kept/,$p'

"""

def step_02_on_the_bench_what_the_layout_parser_said_a(session):
    """Run On the bench: what the Layout Parser said, and the worker does not keep at this checkpoint.

    Three things differ from walk(). A table is one piece, whole, with its header row. Every piece names the heading it sits under, which path tracks as the walk goes down and up. A page header or footer is left out. Run it on the sample the kit ships, at Rs 0. The sample is written by hand in the shape of a Layout Parser answer, from the kit's synthetic annual report; it is not a recording of Document AI. Read the two readings of page 1 against each other. In the worker's, the revenue table is 24 lines, one cell each, and nothing says that 508 is India's figure for FY2026. In the bench's it is one Markdown table of 5 rows under its header, the title is no longer repeated by the page header, and the last block says which heading each piece belongs to. Page 2 has a list instead of a table:

    Args: session is the active lesson run, with validated settings and saved prerequisites.
    Operations: bash — run in the operator shell, in $DEMO_ROOT (Rs 0).
    Returns: None; observations are printed or saved by the lesson code.
    Failures propagate to the session; inspect its failed attempt before continuing.

    Example: Run this file after its README prerequisites, or set a breakpoint in this function.
    Observe: ===== page 2, with the structure kept (this bench) =====
    ## AR-05 — Headcount

    Headcount closed at 4,180, up from 3,742. Attrition was 11.4%, down from 14.9% in FY2025.

    ## AR-09 — Capital expenditure

    Capex was Rs 78 crore, of which:

    - Rs 31 crore was the Hyderabad plant expansion
    - Rs 12 crore was cloud and data platform

    ===== page 2: the heading each piece sits under =====
      1  AR-05 — Headcount
      2  AR-09 — Capital expenditure
    """
    # Preserve the kit CLI's arguments, conditions and observation order.
    session.shell(COMMANDS_02)

def demonstrate(session):
    """Run this section in source order, saving each function's outcome.

    Example: main() opens the configured session and calls demonstrate(session).
    A failed step stops this sequence; inspect its evidence before an explicit retry.
    """
    run_steps(session, [
        ('source_34', step_01_on_the_bench_what_the_layout_parser_said_a),
        ('source_36', step_02_on_the_bench_what_the_layout_parser_said_a),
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
